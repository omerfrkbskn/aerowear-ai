from datetime import datetime, timedelta
from itertools import product
from typing import Any, Dict, List, Optional, Set, Tuple
from sqlalchemy.orm import Session

from app.domain.clothing import (
    BaseClothing,
    UserPreferencesDomain,
    Wardrobe,
    create_clothing_domain,
)
from app.models import ClothingItem, Outfit, OutfitFeedback, OutfitItem, User
from app.schemas import WeatherSummaryOut

NEUTRAL_COLORS = {"siyah", "beyaz", "gri", "lacivert", "bej", "kahverengi", "krem", "ekru"}

COMPLEMENTARY_COLORS = {
    ("lacivert", "beyaz"),
    ("lacivert", "bej"),
    ("lacivert", "gri"),
    ("siyah", "beyaz"),
    ("siyah", "gri"),
    ("siyah", "bordo"),
    ("siyah", "kırmızı"),
    ("mavi", "beyaz"),
    ("mavi", "bej"),
    ("mavi", "kahverengi"),
    ("yeşil", "bej"),
    ("yeşil", "siyah"),
    ("haki", "siyah"),
    ("haki", "beyaz"),
    ("haki", "bej"),
    ("bordo", "bej"),
    ("kahverengi", "bej"),
}

STYLE_COMPATIBILITY = {
    "sportif": {"sportif", "günlük", "sokak_stili", "sokak stili"},
    "günlük": {"günlük", "sportif", "minimalist", "sokak_stili", "sokak stili"},
    "klasik": {"klasik", "şık", "minimalist"},
    "sokak_stili": {"sokak_stili", "sokak stili", "sportif", "günlük"},
    "sokak stili": {"sokak_stili", "sokak stili", "sportif", "günlük"},
    "minimalist": {"minimalist", "günlük", "klasik", "şık"},
    "şık": {"şık", "klasik", "minimalist"},
    "karışık": {"sportif", "günlük", "klasik", "sokak_stili", "sokak stili", "minimalist", "şık"},
}


class OutfitGenerator:
    """Kural tabanlı, açıklanabilir yapay zekâ kombin oluşturma motoru."""

    DEFAULT_WEIGHTS = {
        "weather": 0.35,
        "color": 0.20,
        "style": 0.20,
        "preference": 0.15,
        "diversity": 0.10,
    }

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or dict(self.DEFAULT_WEIGHTS)

    @staticmethod
    def _color_pair_score(c1: str, c2: str) -> float:
        c1, c2 = c1.lower().strip(), c2.lower().strip()
        if c1 == c2:
            return 78.0
        if c1 in NEUTRAL_COLORS or c2 in NEUTRAL_COLORS:
            return 92.0
        if (c1, c2) in COMPLEMENTARY_COLORS or (c2, c1) in COMPLEMENTARY_COLORS:
            return 95.0
        return 60.0

    def _score_color_harmony(self, items: List[BaseClothing]) -> float:
        if len(items) < 2:
            return 80.0
        scores = []
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                scores.append(self._color_pair_score(items[i].color, items[j].color))
        return sum(scores) / len(scores) if scores else 80.0

    @staticmethod
    def _score_style_harmony(items: List[BaseClothing], user_style: str) -> float:
        target_group = STYLE_COMPATIBILITY.get(user_style.lower(), {"günlük"})
        matched = sum(1 for item in items if item.style.lower() in target_group)
        base_score = (matched / len(items)) * 100.0 if items else 0.0

        # Kıyafetlerin kendi aralarındaki stil tutarlılığı
        styles = {item.style.lower() for item in items}
        if len(styles) <= 2:
            base_score = min(100.0, base_score + 10.0)
        return base_score

    @staticmethod
    def _hard_weather_filter(
        item: BaseClothing,
        eff_temp: float,
        min_temp: float,
        precip_prob: float,
        wind_speed: float,
    ) -> bool:
        sub = item.subcategory.lower()

        # Çok soğuk hava (< 12°C): şort, sandalet, atlet uygun değil
        if eff_temp < 12.0 or min_temp < 9.0:
            if sub in {"şort", "sandalet", "atlet"}:
                return False

        # Soğuk hava (< 10°C): ince tişört tek başına uygun değil ama dış giyim ile katmanlanabilir;
        # ancak warmth_level=1 alt giyim veya açık ayakkabı elenir
        if eff_temp < 10.0 and item.category == "ayakkabi" and item.warmth_level <= 1:
            return False

        # Sıcak hava (>= 25°C): kalın kışlık mont/kaban/kazak/bot/bere/atkı elenir
        if eff_temp >= 25.0:
            if item.category == "dis_giyim" and item.warmth_level >= 3:
                return False
            if sub in {"kazak", "bot", "çizme", "bere", "atkı", "eldiven", "mont", "kaban"}:
                return False

        # Ilık hava (>= 20°C): çok kalın kışlık mont/kaban/kazak elenir
        if eff_temp >= 20.0:
            if sub in {"mont", "kaban", "bere", "atkı", "eldiven"} or item.warmth_level >= 5:
                return False

        # Yağışlı hava (>= 50%): sandalet elenir
        if precip_prob >= 50.0 and sub == "sandalet":
            return False

        return True

    @staticmethod
    def _target_warmth(eff_temp: float) -> float:
        if eff_temp < 5.0:
            return 4.8
        if eff_temp < 12.0:
            return 4.0
        if eff_temp < 18.0:
            return 3.0
        if eff_temp < 24.0:
            return 2.0
        return 1.2

    def _score_weather_fit(
        self,
        items: List[BaseClothing],
        eff_temp: float,
        precip_prob: float,
        wind_speed: float,
    ) -> float:
        target_w = self._target_warmth(eff_temp)
        avg_w = sum(i.warmth_level for i in items) / len(items)
        diff = abs(avg_w - target_w)
        score = max(0.0, 100.0 - diff * 22.0)

        has_outer = any(i.category == "dis_giyim" for i in items)
        if eff_temp < 16.0 and has_outer:
            score += 10.0
        if eff_temp < 10.0 and not has_outer:
            score -= 25.0

        # Yağmur bonusu: yağışlı havada yağmurluk/su geçirmez dış giyim ve su geçirmez ayakkabı önceliklidir
        if precip_prob >= 50.0:
            for item in items:
                if item.category in {"dis_giyim", "ayakkabi"}:
                    if item.rain_resistant:
                        score += 22.0
                    else:
                        score -= 18.0

        # Rüzgâr bonusu
        if wind_speed >= 20.0 and any(
            i.category == "dis_giyim" and (i.rain_resistant or i.warmth_level >= 3) for i in items
        ):
            score += 8.0

        return max(0.0, min(100.0, score))

    @staticmethod
    def _score_preferences(
        items: List[BaseClothing],
        prefs: UserPreferencesDomain,
        feedback_adjustments: Dict[int, float],
    ) -> float:
        fav_count = sum(1 for i in items if i.favorite)
        base = 70.0 + fav_count * 10.0
        for item in items:
            base += feedback_adjustments.get(item.id, 0.0)
        return max(0.0, min(100.0, base))

    @staticmethod
    def _score_diversity(items: List[BaseClothing], recent_item_counts: Dict[int, int]) -> float:
        penalty = sum(recent_item_counts.get(i.id, 0) * 18.0 for i in items)
        return max(0.0, 100.0 - penalty)

    @staticmethod
    def _get_recent_item_counts(db: Session, user_id: int, days: int = 7) -> Dict[int, int]:
        cutoff = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
        recent_outfits = (
            db.query(Outfit)
            .filter(Outfit.user_id == user_id, Outfit.date >= cutoff)
            .all()
        )
        counts: Dict[int, int] = {}
        for outfit in recent_outfits:
            for oi in outfit.items:
                counts[oi.clothing_item_id] = counts.get(oi.clothing_item_id, 0) + 1
        return counts

    @staticmethod
    def _get_feedback_adjustments(db: Session, user_id: int) -> Dict[int, float]:
        rating_delta = {
            "cok_begendim": 8.0,
            "uygundu": 4.0,
            "kismen_uygundu": 0.0,
            "begenmedim": -10.0,
            "havaya_uygun_degildi": -12.0,
        }
        feedbacks = (
            db.query(OutfitFeedback)
            .filter(OutfitFeedback.user_id == user_id)
            .order_by(OutfitFeedback.created_at.desc())
            .limit(50)
            .all()
        )
        adjustments: Dict[int, float] = {}
        for fb in feedbacks:
            delta = rating_delta.get(fb.rating, 0.0)
            if fb.outfit:
                for oi in fb.outfit.items:
                    adjustments[oi.clothing_item_id] = adjustments.get(oi.clothing_item_id, 0.0) + delta
        return adjustments

    @staticmethod
    def _build_explanation(
        selected: List[BaseClothing],
        weather: WeatherSummaryOut,
        eff_temp: float,
        missing: List[str],
    ) -> Tuple[str, str]:
        by_cat = {i.category: i for i in selected}
        top = by_cat.get("ust_giyim")
        bottom = by_cat.get("alt_giyim")
        outer = by_cat.get("dis_giyim")
        shoe = by_cat.get("ayakkabi")
        acc = by_cat.get("aksesuar")

        parts: List[str] = []
        if weather.morning_temp < 14 and weather.noon_temp - weather.morning_temp >= 4:
            parts.append(
                f"Sabah saatlerinde hava {weather.morning_temp:.0f}°C ile serin başlayıp öğlen {weather.noon_temp:.0f}°C'ye yükseleceği için"
            )
        elif eff_temp < 10:
            parts.append(f"Bugün hissedilen sıcaklık {eff_temp:.0f}°C civarında soğuk olacağı için")
        elif weather.precipitation_probability >= 50:
            parts.append(
                f"Bugün %{weather.precipitation_probability:.0f} yağış ihtimali bulunduğu için"
            )
        else:
            parts.append(f"Bugün hava {weather.temperature:.0f}°C ve {weather.condition_label.lower()} olduğu için")

        chosen_names = []
        if top:
            chosen_names.append(f"{top.color} {top.name}")
        if bottom:
            chosen_names.append(f"{bottom.color} {bottom.name}")
        if outer:
            chosen_names.append(f"{outer.name}")
        if shoe:
            chosen_names.append(f"{shoe.name}")
        if acc:
            chosen_names.append(f"{acc.name}")

        if chosen_names:
            parts.append(", ".join(chosen_names) + " kombinini seçtik.")

        if outer and weather.noon_temp >= 17 and weather.morning_temp < 14:
            parts.append("Öğle saatlerinde dış katmanını çıkarıp akşam tekrar giyerek rahat edebilirsin.")
        if weather.precipitation_probability >= 50 and any(i.rain_resistant for i in selected):
            parts.append("Yağışa dayanıklı parçalarla ıslanmaya karşı koruma sağlandı.")
        if missing:
            missing_tr = ", ".join(missing)
            parts.append(f"Not: Gardırobunda bu hava koşullarına uygun {missing_tr} eksik görünüyor.")

        return " ".join(parts), weather.day_advice

    def generate_outfit_for_user(
        self,
        db: Session,
        user: User,
        weather: WeatherSummaryOut,
        exclude_combo_keys: Optional[Set[Tuple[int, ...]]] = None,
        source: str = "manual",
        is_alternative: bool = False,
    ) -> Tuple[Optional[Outfit], List[str]]:
        """Kullanıcının gerçek gardırobundan en yüksek puanlı kombini üretir ve DB'ye kaydeder."""
        orm_items = db.query(ClothingItem).filter(ClothingItem.user_id == user.id).all()
        domain_items = [create_clothing_domain(item) for item in orm_items]
        wardrobe = Wardrobe(user_id=user.id, items=domain_items)

        pref_model = user.preferences
        prefs = UserPreferencesDomain(
            preferred_style=pref_model.preferred_style if pref_model else "günlük",
            temperature_sensitivity=pref_model.temperature_sensitivity if pref_model else "normal",
            occasion=pref_model.occasion if pref_model else "günlük_yaşam",
        )

        # Sabah, öğlen ve akşam koşullarını birlikte değerlendir
        weighted_day_temp = (weather.morning_temp * 0.30) + (weather.noon_temp * 0.40) + (weather.evening_temp * 0.30)
        eff_temp = prefs.adjust_temperature((weather.feels_like + weighted_day_temp) / 2.0)

        def filter_cat(cat: str) -> List[BaseClothing]:
            return [
                item
                for item in wardrobe.filter_by_category(cat)
                if self._hard_weather_filter(
                    item,
                    eff_temp=eff_temp,
                    min_temp=weather.temp_min,
                    precip_prob=weather.precipitation_probability,
                    wind_speed=weather.wind_speed,
                )
            ]

        tops = filter_cat("ust_giyim")
        bottoms = filter_cat("alt_giyim")
        outers = filter_cat("dis_giyim")
        shoes = filter_cat("ayakkabi")
        accessories = filter_cat("aksesuar")

        missing_categories: List[str] = []
        if not tops:
            missing_categories.append("üst giyim")
        if not bottoms:
            missing_categories.append("alt giyim")
        if not shoes:
            missing_categories.append("ayakkabı")

        need_outer = eff_temp < 17.0 or weather.morning_temp < 13.0 or weather.precipitation_probability >= 50.0 or weather.wind_speed >= 22.0
        if need_outer and not outers:
            missing_categories.append("dış giyim")

        # Eğer temel parçalar (üst + alt) hiç yoksa gardıropta olmayan kıyafet uydurmadan durumu bildir
        if not tops or not bottoms:
            return None, missing_categories

        recent_counts = self._get_recent_item_counts(db, user.id, days=7)
        feedback_adj = self._get_feedback_adjustments(db, user.id)
        exclude_combo_keys = exclude_combo_keys or set()

        # Kombin adaylarını sınırlandır (performans için en iyi 6'şar parça)
        outer_options: List[Optional[BaseClothing]] = outers[:6] if (need_outer and outers) else ([None] + outers[:3] if eff_temp < 21.0 else [None])
        shoe_options: List[Optional[BaseClothing]] = shoes[:6] if shoes else [None]
        acc_options: List[Optional[BaseClothing]] = ([None] + accessories[:4]) if accessories else [None]

        best_score = -1.0
        best_combo: Optional[List[BaseClothing]] = None

        for top, bottom, outer, shoe, acc in product(
            tops[:8], bottoms[:8], outer_options, shoe_options, acc_options
        ):
            combo = [x for x in (top, bottom, outer, shoe, acc) if x is not None]
            combo_key = tuple(sorted(x.id for x in combo))
            if combo_key in exclude_combo_keys:
                continue

            # Çok soğukta tek başına ince tişörtü dış giyim olmadan engelle
            if eff_temp < 11.0 and top.warmth_level <= 1 and outer is None:
                continue

            w_score = self._score_weather_fit(
                combo, eff_temp, weather.precipitation_probability, weather.wind_speed
            )
            c_score = self._score_color_harmony(combo)
            s_score = self._score_style_harmony(combo, prefs.preferred_style)
            p_score = self._score_preferences(combo, prefs, feedback_adj)
            d_score = self._score_diversity(combo, recent_counts)

            total = (
                w_score * self.weights["weather"]
                + c_score * self.weights["color"]
                + s_score * self.weights["style"]
                + p_score * self.weights["preference"]
                + d_score * self.weights["diversity"]
            )
            if total > best_score:
                best_score = total
                best_combo = combo

        # Eğer alternatif istenirken tüm kombinler hariç tutulduysa en iyiye düş
        if best_combo is None and exclude_combo_keys:
            return self.generate_outfit_for_user(
                db=db,
                user=user,
                weather=weather,
                exclude_combo_keys=set(),
                source=source,
                is_alternative=is_alternative,
            )

        if best_combo is None:
            return None, missing_categories

        explanation, hourly_advice = self._build_explanation(best_combo, weather, eff_temp, missing_categories)

        outfit = Outfit(
            user_id=user.id,
            date=weather.date,
            weather_data=weather.model_dump(),
            outfit_score=round(best_score, 1),
            explanation=explanation,
            hourly_advice=hourly_advice,
            favorite=False,
            is_alternative=is_alternative,
            source=source,
        )
        db.add(outfit)
        db.flush()

        for item in best_combo:
            db.add(
                OutfitItem(
                    outfit_id=outfit.id,
                    clothing_item_id=item.id,
                    role=item.category,
                )
            )
        db.commit()
        db.refresh(outfit)
        return outfit, missing_categories
