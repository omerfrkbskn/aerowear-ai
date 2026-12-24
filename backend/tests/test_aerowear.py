from datetime import datetime, timedelta
from typing import Optional
from unittest.mock import AsyncMock, patch
import io
import pytest
from fastapi.testclient import TestClient
from PIL import Image
import pytz
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import ClothingItem, Notification, Outfit, User, WeatherRecord
from app.schemas import HourlyForecastItem, WeatherSummaryOut
from app.services.scheduler_service import DailyScheduler

TEST_DB_URL = "sqlite:///:memory:"
engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def _make_weather(
    temp: float,
    precip_prob: float = 10.0,
    wind: float = 10.0,
    weather_date: Optional[str] = None,
) -> WeatherSummaryOut:
    from datetime import date as _date

    wdate = weather_date or _date.today().isoformat()
    return WeatherSummaryOut(
        city="İstanbul",
        date=wdate,
        temperature=temp,
        feels_like=temp,
        temp_min=temp - 3,
        temp_max=temp + 3,
        humidity=60.0,
        wind_speed=wind,
        precipitation_probability=precip_prob,
        precipitation=1.0 if precip_prob >= 50 else 0.0,
        weather_code=63 if precip_prob >= 50 else 1,
        condition_label="Yağmurlu" if precip_prob >= 50 else "Çoğunlukla Açık",
        sunrise="07:45",
        sunset="17:35",
        hourly=[
            HourlyForecastItem(
                time=f"{wdate}T08:00",
                hour="08:00",
                temperature=temp - 2,
                feels_like=temp - 2,
                precipitation_probability=precip_prob,
                precipitation=0.0,
                wind_speed=wind,
                humidity=60.0,
                weather_code=1,
                condition_label="Çoğunlukla Açık",
            ),
            HourlyForecastItem(
                time=f"{wdate}T13:00",
                hour="13:00",
                temperature=temp + 2,
                feels_like=temp + 2,
                precipitation_probability=precip_prob,
                precipitation=0.0,
                wind_speed=wind,
                humidity=55.0,
                weather_code=1,
                condition_label="Çoğunlukla Açık",
            ),
            HourlyForecastItem(
                time=f"{wdate}T20:00",
                hour="20:00",
                temperature=temp - 1,
                feels_like=temp - 1,
                precipitation_probability=precip_prob,
                precipitation=0.0,
                wind_speed=wind,
                humidity=65.0,
                weather_code=1,
                condition_label="Çoğunlukla Açık",
            ),
        ],
        morning_temp=temp - 2,
        noon_temp=temp + 2,
        evening_temp=temp - 1,
        day_advice="Gün içi katman önerisi.",
    )


def _register_and_login(email: str = "test@aerowear.ai") -> tuple:
    resp = client.post(
        "/api/auth/register",
        json={
            "name": "Erva Test",
            "email": email,
            "password": "password123",
            "city": "İstanbul",
            "latitude": 41.0082,
            "longitude": 28.9784,
            "timezone": "Europe/Istanbul",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    return data["user"], headers


def _add_item(headers: dict, **kwargs) -> dict:
    payload = {
        "name": "Test Kıyafet",
        "category": "ust_giyim",
        "subcategory": "tişört",
        "color": "beyaz",
        "season": "tüm_mevsimler",
        "fabric": "pamuk",
        "thickness": "orta",
        "warmth_level": 2,
        "rain_resistant": False,
        "style": "günlük",
        "favorite": False,
        "active": True,
    }
    payload.update(kwargs)
    resp = client.post("/api/wardrobe", json=payload, headers=headers)
    assert resp.status_code == 201
    return resp.json()


def test_user_isolation_and_image_upload():
    _, h1 = _register_and_login("user1@aerowear.ai")
    _, h2 = _register_and_login("user2@aerowear.ai")

    item1 = _add_item(h1, name="User1 Kazak", subcategory="kazak", warmth_level=4)

    # User2 göremez / silemez
    w2 = client.get("/api/wardrobe", headers=h2).json()
    assert len(w2) == 0
    del_resp = client.delete(f"/api/wardrobe/{item1['id']}", headers=h2)
    assert del_resp.status_code == 404

    # Görsel analizi ve yükleme testi
    img = Image.new("RGB", (60, 60), color=(25, 42, 86))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    up_resp = client.post(
        "/api/wardrobe/analyze-image",
        files={"file": ("lacivert_gomlek.png", buf, "image/png")},
        headers=h1,
    )
    assert up_resp.status_code == 200
    assert up_resp.json()["detected_color"] == "lacivert"


def test_scenario_1_warm_22c_outfit():
    """Senaryo 1: Tişört, jean, sweatshirt + 22°C -> uygun kombin."""
    _, h = _register_and_login()
    _add_item(h, name="Beyaz Tişört", category="ust_giyim", subcategory="tişört", color="beyaz", warmth_level=1)
    _add_item(h, name="Kalın Sweatshirt", category="ust_giyim", subcategory="sweatshirt", color="gri", warmth_level=4)
    _add_item(h, name="Mavi Jean", category="alt_giyim", subcategory="jean", color="mavi", warmth_level=2)
    _add_item(h, name="Beyaz Sneaker", category="ayakkabi", subcategory="spor ayakkabı", color="beyaz", warmth_level=2)

    with patch("app.routers.outfits.weather_service.get_weather_for_user", new=AsyncMock(return_value=_make_weather(22.0))):
        resp = client.get("/api/outfits/today", headers=h)
        assert resp.status_code == 200
        data = resp.json()
        assert data["outfit"] is not None
        names = [i["clothing_item"]["name"] for i in data["outfit"]["items"]]
        assert "Beyaz Tişört" in names
        assert "Mavi Jean" in names


def test_scenario_2_cold_5c_outfit():
    """Senaryo 2: 5°C -> sıcak tutacak kıyafetler tercih edilmeli."""
    _, h = _register_and_login()
    _add_item(h, name="İnce Tişört", category="ust_giyim", subcategory="tişört", color="beyaz", warmth_level=1)
    _add_item(h, name="Yün Kazak", category="ust_giyim", subcategory="kazak", color="lacivert", warmth_level=5)
    _add_item(h, name="Kışlık Pantolon", category="alt_giyim", subcategory="jean", color="siyah", warmth_level=4)
    _add_item(h, name="Şort", category="alt_giyim", subcategory="şort", color="bej", warmth_level=1)
    _add_item(h, name="Kaşe Kaban", category="dis_giyim", subcategory="kaban", color="siyah", warmth_level=5)
    _add_item(h, name="Kışlık Bot", category="ayakkabi", subcategory="bot", color="siyah", warmth_level=5)

    with patch("app.routers.outfits.weather_service.get_weather_for_user", new=AsyncMock(return_value=_make_weather(5.0))):
        resp = client.get("/api/outfits/today", headers=h)
        assert resp.status_code == 200
        names = [i["clothing_item"]["name"] for i in resp.json()["outfit"]["items"]]
        assert "Yün Kazak" in names
        assert "Kaşe Kaban" in names
        assert "Şort" not in names


def test_scenario_3_rainy_12c_outfit():
    """Senaryo 3: 12°C ve %80 yağmur -> yağmura uygun dış giyim ve ayakkabı."""
    _, h = _register_and_login()
    _add_item(h, name="Sweatshirt", category="ust_giyim", subcategory="sweatshirt", color="gri", warmth_level=3)
    _add_item(h, name="Jean", category="alt_giyim", subcategory="jean", color="lacivert", warmth_level=3)
    _add_item(h, name="Kot Ceket", category="dis_giyim", subcategory="ceket", color="mavi", warmth_level=3, rain_resistant=False)
    _add_item(h, name="Su Geçirmez Yağmurluk", category="dis_giyim", subcategory="yağmurluk", color="siyah", warmth_level=3, rain_resistant=True)
    _add_item(h, name="Bez Ayakkabı", category="ayakkabi", subcategory="spor ayakkabı", color="beyaz", warmth_level=2, rain_resistant=False)
    _add_item(h, name="Su Geçirmez Bot", category="ayakkabi", subcategory="bot", color="siyah", warmth_level=4, rain_resistant=True)

    with patch("app.routers.outfits.weather_service.get_weather_for_user", new=AsyncMock(return_value=_make_weather(12.0, precip_prob=80.0))):
        resp = client.get("/api/outfits/today", headers=h)
        assert resp.status_code == 200
        names = [i["clothing_item"]["name"] for i in resp.json()["outfit"]["items"]]
        assert "Su Geçirmez Yağmurluk" in names
        assert "Su Geçirmez Bot" in names


def test_scenario_4_missing_wardrobe_no_hallucination():
    """Senaryo 4: Gardıropta uygun kıyafet yok -> olmayan kıyafet üretilmemeli."""
    _, h = _register_and_login()
    # Sadece yazlık şort var
    _add_item(h, name="Yazlık Şort", category="alt_giyim", subcategory="şort", color="bej", warmth_level=1)

    with patch("app.routers.outfits.weather_service.get_weather_for_user", new=AsyncMock(return_value=_make_weather(6.0))):
        resp = client.get("/api/outfits/today", headers=h)
        assert resp.status_code == 200
        data = resp.json()
        assert data["outfit"] is None
        assert len(data["missing_categories"]) > 0
        assert "bulunamadı" in data["message"]


def test_scenario_5_alternative_outfit_preserves_original():
    """Senaryo 5: Alternatif kombin istendiğinde önceki kombin korunmalı."""
    _, h = _register_and_login()
    _add_item(h, name="Tişört 1", category="ust_giyim", subcategory="tişört", color="beyaz", warmth_level=2)
    _add_item(h, name="Tişört 2", category="ust_giyim", subcategory="gömlek", color="mavi", warmth_level=2)
    _add_item(h, name="Jean", category="alt_giyim", subcategory="jean", color="siyah", warmth_level=2)
    _add_item(h, name="Sneaker", category="ayakkabi", subcategory="spor ayakkabı", color="beyaz", warmth_level=2)

    with patch("app.routers.outfits.weather_service.get_weather_for_user", new=AsyncMock(return_value=_make_weather(20.0))):
        r1 = client.get("/api/outfits/today", headers=h).json()
        r2 = client.post("/api/outfits/alternative", headers=h).json()
        assert r1["outfit"]["id"] != r2["outfit"]["id"]
        assert r2["outfit"]["is_alternative"] is True

        history = client.get("/api/outfits/history", headers=h).json()
        assert len(history) == 2


def test_scenario_6_scheduler_creates_daily_outfit_and_notification():
    """Senaryo 6: Bildirim saatinde sunucu otomatik kombin ve bildirim oluşturmalı."""
    user_data, h = _register_and_login()
    _add_item(h, name="Gömlek", category="ust_giyim", subcategory="gömlek", color="beyaz", warmth_level=2)
    _add_item(h, name="Pantolon", category="alt_giyim", subcategory="kumaş pantolon", color="lacivert", warmth_level=3)
    _add_item(h, name="Ayakkabı", category="ayakkabi", subcategory="klasik ayakkabı", color="siyah", warmth_level=2)

    tz = pytz.timezone("Europe/Istanbul")
    current_hhmm = datetime.now(tz).strftime("%H:%M")
    client.put("/api/profile", json={"notification_time": current_hhmm, "notification_enabled": True}, headers=h)

    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.id == user_data["id"]).first()
        scheduler = DailyScheduler()
        scheduler.weather_service.get_weather_for_user = AsyncMock(return_value=_make_weather(18.0))
        import asyncio
        created = asyncio.run(scheduler.process_user_daily_outfit(db, user, force=False))
        assert created is True

        # İkinci kez aynı dakika tetiklenirse duplicate oluşturmamalı
        created_again = asyncio.run(scheduler.process_user_daily_outfit(db, user, force=False))
        assert created_again is False

        notifs = db.query(Notification).filter(Notification.user_id == user.id).all()
        assert len(notifs) == 1
        assert "Günaydın" in notifs[0].message
    finally:
        db.close()


def test_scenario_7_weather_api_fallback():
    """Senaryo 7: Hava durumu API çalışmıyorsa kontrollü hata yönetimi / önbellek."""
    user_data, h = _register_and_login()
    db = TestingSessionLocal()
    try:
        db.add(
            WeatherRecord(
                user_id=user_data["id"],
                city="İstanbul",
                temperature=16.5,
                feels_like=15.5,
                temp_min=12.0,
                temp_max=19.0,
                humidity=60.0,
                wind_speed=12.0,
                precipitation_probability=15.0,
                precipitation=0.0,
                weather_code=2,
                forecast_date=datetime.now(pytz.timezone("Europe/Istanbul")).strftime("%Y-%m-%d"),
                hourly_data=[],
            )
        )
        db.commit()
    finally:
        db.close()

    with patch("app.services.weather_service.WeatherService._fetch_open_meteo_with_retry", side_effect=RuntimeError("API down")):
        resp = client.get("/api/weather/current", headers=h)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_cached_fallback"] is True
        assert data["temperature"] == 16.5


def test_scenario_8_and_9_new_item_and_feedback_learning():
    """Senaryo 8 & 9: Yeni eklenen kıyafet kullanılır; beğenilmeyen kombin puanı düşürülür."""
    _, h = _register_and_login()
    t1 = _add_item(h, name="Eski Tişört", category="ust_giyim", subcategory="tişört", color="siyah", warmth_level=2)
    _add_item(h, name="Jean", category="alt_giyim", subcategory="jean", color="mavi", warmth_level=2)
    _add_item(h, name="Sneaker", category="ayakkabi", subcategory="spor ayakkabı", color="beyaz", warmth_level=2)

    with patch("app.routers.outfits.weather_service.get_weather_for_user", new=AsyncMock(return_value=_make_weather(21.0))):
        o1 = client.get("/api/outfits/today", headers=h).json()["outfit"]
        # Kullanıcı beğenmediğini bildirir
        fb_resp = client.post(
            f"/api/outfits/{o1['id']}/feedback",
            json={"rating": "begenmedim", "feedback": "Tarzıma uymadı"},
            headers=h,
        )
        assert fb_resp.status_code == 201

        # Yeni favori kıyafet eklenir
        _add_item(h, name="Yeni Bej Gömlek", category="ust_giyim", subcategory="gömlek", color="bej", warmth_level=2, favorite=True)

        o2 = client.post("/api/outfits/alternative", headers=h).json()["outfit"]
        names2 = [i["clothing_item"]["name"] for i in o2["items"]]
        assert "Yeni Bej Gömlek" in names2
        assert t1["name"] not in names2


def test_guest_mode_upgrade_and_full_image_analysis():
    """Misafir oturumu, kalıcı hesaba yükseltme ve tam görsel analiz alanları testi."""
    guest_resp = client.post("/api/auth/guest")
    assert guest_resp.status_code == 201
    guest_data = guest_resp.json()
    assert guest_data["user"]["is_guest"] is True
    assert guest_data["user"]["district"] == "Kadıköy"
    g_headers = {"Authorization": f"Bearer {guest_data['access_token']}"}

    # Misafir olarak görsel analiz ve kıyafet ekleme
    img = Image.new("RGB", (60, 60), color=(20, 20, 20))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    an_resp = client.post(
        "/api/wardrobe/analyze-image",
        files={"file": ("siyah_mont.png", buf, "image/png")},
        headers=g_headers,
    )
    assert an_resp.status_code == 200
    an = an_resp.json()
    for field in ("name", "category", "subcategory", "color", "season", "fabric", "thickness", "warmth_level", "rain_resistant", "style"):
        assert field in an
    assert an["category"] == "dis_giyim"
    assert an["color"] == "siyah"

    _add_item(g_headers, name="Misafir Kazak", category="ust_giyim", subcategory="kazak", warmth_level=4)

    # Misafir hesabı kalıcı hesaba yükseltildiğinde gardırop korunmalı
    up_resp = client.post(
        "/api/auth/upgrade-guest",
        json={"name": "Kalıcı Kullanıcı", "email": "kalici@aerowear.ai", "password": "password123"},
        headers=g_headers,
    )
    assert up_resp.status_code == 200
    assert up_resp.json()["user"]["is_guest"] is False
    wardrobe = client.get("/api/wardrobe", headers=g_headers).json()
    assert len(wardrobe) == 1
    assert wardrobe[0]["name"] == "Misafir Kazak"
