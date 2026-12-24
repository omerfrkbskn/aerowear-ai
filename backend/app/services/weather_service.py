import asyncio
from datetime import datetime
import logging
from typing import Any, Dict, List, Optional
import httpx
import pytz
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User, WeatherRecord
from app.schemas import CitySearchResult, HourlyForecastItem, WeatherSummaryOut

logger = logging.getLogger(__name__)
settings = get_settings()

WMO_WEATHER_LABELS = {
    0: "Açık ve Güneşli",
    1: "Çoğunlukla Açık",
    2: "Parçalı Bulutlu",
    3: "Kapalı",
    45: "Sisli",
    48: "Kırağılı Sis",
    51: "Hafif Çisenti",
    53: "Orta Çisenti",
    55: "Yoğun Çisenti",
    61: "Hafif Yağmurlu",
    63: "Yağmurlu",
    65: "Şiddetli Yağmurlu",
    71: "Hafif Kar Yağışlı",
    73: "Kar Yağışlı",
    75: "Yoğun Kar Yağışlı",
    80: "Hafif Sağanak",
    81: "Sağanak Yağışlı",
    82: "Şiddetli Sağanak",
    95: "Gök Gürültülü Fırtına",
}


class WeatherService:
    """Open-Meteo API ile günlük ve saatlik hava durumu verilerini yöneten servis."""

    def __init__(self):
        self.forecast_url = settings.OPEN_METEO_FORECAST_URL
        self.geocoding_url = settings.OPEN_METEO_GEOCODING_URL

    @staticmethod
    def get_condition_label(code: int) -> str:
        return WMO_WEATHER_LABELS.get(code, "Değişken Bulutlu")

    async def search_city(self, query: str) -> List[CitySearchResult]:
        if not query or len(query.strip()) < 2:
            return []
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    self.geocoding_url,
                    params={"name": query.strip(), "count": 6, "language": "tr", "format": "json"},
                )
                resp.raise_for_status()
                data = resp.json()
                results = []
                for item in data.get("results", []):
                    results.append(
                        CitySearchResult(
                            name=item.get("name", ""),
                            country=item.get("country", ""),
                            admin1=item.get("admin1", ""),
                            latitude=float(item.get("latitude", 41.0082)),
                            longitude=float(item.get("longitude", 28.9784)),
                            timezone=item.get("timezone", "Europe/Istanbul"),
                        )
                    )
                return results
        except Exception as exc:
            logger.warning("Şehir arama hatası: %s", exc)
            return []

    async def resolve_location(self, city: str, district: Optional[str] = None) -> CitySearchResult:
        """Önce '{district}, {city}, Turkey' sorgusuyla ilçe koordinatını bulur, yoksa il merkezine düşer."""
        queries = []
        if district and district.strip() and district.strip().lower() != city.strip().lower():
            queries.append(f"{district.strip()}, {city.strip()}, Turkey")
            queries.append(f"{district.strip()}, {city.strip()}")
        queries.append(f"{city.strip()}, Turkey")
        queries.append(city.strip())

        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                for q in queries:
                    resp = await client.get(
                        self.geocoding_url,
                        params={"name": q, "count": 5, "language": "tr", "format": "json"},
                    )
                    if resp.status_code != 200:
                        continue
                    results = resp.json().get("results") or []
                    if results:
                        # Türkiye sonuçlarını önceliklendir
                        tr_match = next(
                            (r for r in results if str(r.get("country_code", "")).upper() == "TR"),
                            results[0],
                        )
                        return CitySearchResult(
                            name=tr_match.get("name", district or city),
                            country=tr_match.get("country", "Türkiye"),
                            admin1=tr_match.get("admin1", city),
                            latitude=float(tr_match.get("latitude", 41.0082)),
                            longitude=float(tr_match.get("longitude", 28.9784)),
                            timezone=tr_match.get("timezone", "Europe/Istanbul"),
                        )
        except Exception as exc:
            logger.warning("Konum çözümleme hatası (%s, %s): %s", district, city, exc)

        return CitySearchResult(
            name=district or city,
            country="Türkiye",
            admin1=city,
            latitude=41.0082,
            longitude=28.9784,
            timezone="Europe/Istanbul",
        )

    async def _fetch_open_meteo_with_retry(
        self, latitude: float, longitude: float, timezone_str: str, retries: int = 3
    ) -> Dict[str, Any]:
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "timezone": timezone_str or "auto",
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
            "hourly": "temperature_2m,apparent_temperature,precipitation_probability,precipitation,weather_code,wind_speed_10m,relative_humidity_2m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,weather_code",
            "forecast_days": 2,
        }
        last_exc: Optional[Exception] = None
        for attempt in range(retries):
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get(self.forecast_url, params=params)
                    resp.raise_for_status()
                    return resp.json()
            except Exception as exc:
                last_exc = exc
                logger.warning("Open-Meteo deneme %s/%s başarısız: %s", attempt + 1, retries, exc)
                if attempt < retries - 1:
                    await asyncio.sleep(0.6 * (attempt + 1))
        raise RuntimeError(f"Hava durumu servisine ulaşılamadı: {last_exc}")

    @staticmethod
    def _build_day_advice(
        morning_temp: float,
        noon_temp: float,
        evening_temp: float,
        precip_prob: float,
        wind_speed: float,
    ) -> str:
        parts: List[str] = []
        diff = noon_temp - morning_temp
        if diff >= 5.0:
            parts.append(
                f"Sabah {morning_temp:.0f}°C olan hava öğlen {noon_temp:.0f}°C'ye kadar yükselecek; katmanlı giyinip öğlen dış katmanını çıkarabilirsin."
            )
        if noon_temp - evening_temp >= 4.0:
            parts.append(
                f"Akşam saatlerinde sıcaklık {evening_temp:.0f}°C'ye düşeceği için ceket veya hırkanı yanında bulundurman iyi olur."
            )
        if precip_prob >= 50:
            parts.append(f"Gün içinde %{precip_prob:.0f} yağış ihtimali var; suya dayanıklı ayakkabı ve dış giyim önerilir.")
        if wind_speed > 35:
            parts.append(
                f"Rüzgâr {wind_speed:.0f} km/sa (Bofor 5-6) seviyesinde; şemsiye ters dönme ve güvenlik riski taşıdığı için önerilmez, rüzgâr kesici bir dış katman kullanın."
            )
        elif wind_speed >= 22:
            parts.append(f"Rüzgâr {wind_speed:.0f} km/sa seviyesinde; rüzgâr kesen bir dış katman konforunu artıracaktır.")
        if not parts:
            parts.append("Gün boyunca sıcaklık dengeli seyredecek; tek katman veya hafif bir dış katman yeterli olacaktır.")
        return " ".join(parts)

    def _parse_open_meteo_payload(self, data: Dict[str, Any], city: str, tz_str: str) -> WeatherSummaryOut:
        try:
            tz = pytz.timezone(tz_str)
        except Exception:
            tz = pytz.timezone("Europe/Istanbul")

        today_str = datetime.now(tz).strftime("%Y-%m-%d")
        current = data.get("current", {})
        daily = data.get("daily", {})
        hourly_raw = data.get("hourly", {})

        times = hourly_raw.get("time", [])
        temps = hourly_raw.get("temperature_2m", [])
        feels = hourly_raw.get("apparent_temperature", [])
        probs = hourly_raw.get("precipitation_probability", [])
        precips = hourly_raw.get("precipitation", [])
        codes = hourly_raw.get("weather_code", [])
        winds = hourly_raw.get("wind_speed_10m", [])
        hums = hourly_raw.get("relative_humidity_2m", [])

        hourly_items: List[HourlyForecastItem] = []
        morning_temp = float(current.get("temperature_2m", 15.0))
        noon_temp = morning_temp
        evening_temp = morning_temp

        for idx, t_str in enumerate(times):
            if not str(t_str).startswith(today_str):
                continue
            hour_part = str(t_str).split("T")[1][:5] if "T" in str(t_str) else "00:00"
            t_val = float(temps[idx]) if idx < len(temps) else morning_temp
            f_val = float(feels[idx]) if idx < len(feels) else t_val
            p_prob = float(probs[idx]) if idx < len(probs) else 0.0
            p_val = float(precips[idx]) if idx < len(precips) else 0.0
            w_code = int(codes[idx]) if idx < len(codes) else 0
            w_spd = float(winds[idx]) if idx < len(winds) else 0.0
            h_val = float(hums[idx]) if idx < len(hums) else 50.0

            if hour_part == "08:00":
                morning_temp = t_val
            elif hour_part == "13:00":
                noon_temp = t_val
            elif hour_part == "20:00":
                evening_temp = t_val

            hourly_items.append(
                HourlyForecastItem(
                    time=str(t_str),
                    hour=hour_part,
                    temperature=t_val,
                    feels_like=f_val,
                    precipitation_probability=p_prob,
                    precipitation=p_val,
                    wind_speed=w_spd,
                    humidity=h_val,
                    weather_code=w_code,
                    condition_label=self.get_condition_label(w_code),
                )
            )

        temp_min = float((daily.get("temperature_2m_min") or [morning_temp])[0])
        temp_max = float((daily.get("temperature_2m_max") or [noon_temp])[0])
        daily_precip_prob = float((daily.get("precipitation_probability_max") or [0.0])[0])
        sunrise = str((daily.get("sunrise") or [""])[0])
        sunset = str((daily.get("sunset") or [""])[0])

        cur_temp = float(current.get("temperature_2m", noon_temp))
        cur_feels = float(current.get("apparent_temperature", cur_temp))
        cur_hum = float(current.get("relative_humidity_2m", 55.0))
        cur_wind = float(current.get("wind_speed_10m", 10.0))
        cur_precip = float(current.get("precipitation", 0.0))
        cur_code = int(current.get("weather_code", 0))

        # Gün içi max yağış ihtimali ve anlık yağış birleşimi
        effective_precip_prob = max(
            daily_precip_prob,
            max((h.precipitation_probability for h in hourly_items), default=0.0),
        )
        max_wind = max(cur_wind, max((h.wind_speed for h in hourly_items), default=cur_wind))

        day_advice = self._build_day_advice(
            morning_temp, noon_temp, evening_temp, effective_precip_prob, max_wind
        )

        return WeatherSummaryOut(
            city=city,
            date=today_str,
            temperature=cur_temp,
            feels_like=cur_feels,
            temp_min=temp_min,
            temp_max=temp_max,
            humidity=cur_hum,
            wind_speed=cur_wind,
            precipitation_probability=effective_precip_prob,
            precipitation=cur_precip,
            weather_code=cur_code,
            condition_label=self.get_condition_label(cur_code),
            sunrise=sunrise.split("T")[1][:5] if "T" in sunrise else sunrise,
            sunset=sunset.split("T")[1][:5] if "T" in sunset else sunset,
            hourly=hourly_items,
            morning_temp=morning_temp,
            noon_temp=noon_temp,
            evening_temp=evening_temp,
            is_cached_fallback=False,
            fallback_notice=None,
            day_advice=day_advice,
        )

    async def get_weather_for_user(self, db: Session, user: User) -> WeatherSummaryOut:
        """Kullanıcı için güncel hava durumunu getirir; API hatasında son geçerli kayda döner."""
        location_label = (
            f"{user.district}, {user.city}"
            if getattr(user, "district", None) and user.district.strip().lower() != user.city.strip().lower()
            else user.city
        )
        try:
            raw = await self._fetch_open_meteo_with_retry(
                latitude=user.latitude,
                longitude=user.longitude,
                timezone_str=user.timezone,
            )
            summary = self._parse_open_meteo_payload(raw, location_label, user.timezone)

            # Veritabanına kaydet
            record = WeatherRecord(
                user_id=user.id,
                city=location_label,
                temperature=summary.temperature,
                feels_like=summary.feels_like,
                temp_min=summary.temp_min,
                temp_max=summary.temp_max,
                humidity=summary.humidity,
                wind_speed=summary.wind_speed,
                precipitation_probability=summary.precipitation_probability,
                precipitation=summary.precipitation,
                weather_code=summary.weather_code,
                sunrise=summary.sunrise,
                sunset=summary.sunset,
                hourly_data=[h.model_dump() for h in summary.hourly],
                forecast_date=summary.date,
            )
            db.add(record)
            db.commit()
            return summary
        except Exception as exc:
            logger.error("Hava durumu API hatası, önbelleğe düşülüyor: %s", exc)
            last_record = (
                db.query(WeatherRecord)
                .filter(WeatherRecord.user_id == user.id)
                .order_by(WeatherRecord.created_at.desc())
                .first()
            )
            if last_record:
                hourly_list = [HourlyForecastItem(**h) for h in (last_record.hourly_data or [])]
                morning_t = next((h.temperature for h in hourly_list if h.hour == "08:00"), last_record.temp_min)
                noon_t = next((h.temperature for h in hourly_list if h.hour == "13:00"), last_record.temp_max)
                evening_t = next((h.temperature for h in hourly_list if h.hour == "20:00"), last_record.temperature)
                return WeatherSummaryOut(
                    city=last_record.city,
                    date=last_record.forecast_date,
                    temperature=last_record.temperature,
                    feels_like=last_record.feels_like,
                    temp_min=last_record.temp_min,
                    temp_max=last_record.temp_max,
                    humidity=last_record.humidity,
                    wind_speed=last_record.wind_speed,
                    precipitation_probability=last_record.precipitation_probability,
                    precipitation=last_record.precipitation,
                    weather_code=last_record.weather_code,
                    condition_label=self.get_condition_label(last_record.weather_code),
                    sunrise=last_record.sunrise,
                    sunset=last_record.sunset,
                    hourly=hourly_list,
                    morning_temp=morning_t,
                    noon_temp=noon_t,
                    evening_temp=evening_t,
                    is_cached_fallback=True,
                    fallback_notice="Canlı hava durumu servisine şu an ulaşılamıyor; son geçerli tahmin kullanılıyor.",
                    day_advice=self._build_day_advice(
                        morning_t,
                        noon_t,
                        evening_t,
                        last_record.precipitation_probability,
                        last_record.wind_speed,
                    ),
                )
            raise RuntimeError("Hava durumu servisine ulaşılamadı ve kayıtlı geçmiş tahmin bulunamadı.")
