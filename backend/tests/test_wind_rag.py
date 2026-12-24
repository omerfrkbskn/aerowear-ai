"""FAZ 1 & FAZ 4: Rüzgâr-kumaş kuralları, Keşan poyrazı senaryoları ve RAG/Cevap Kontrol testleri."""
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
import pytz

from app.database import Base
from app.domain.clothing import (
    BaseClothing,
    derive_wind_resistance,
    normalize_wind_resistance,
)
from app.models import Notification, Outfit, User
from app.services.outfit_engine import (
    OutfitGenerator,
    requires_windbreaker,
    should_block_umbrella,
)
from app.services.scheduler_service import DailyScheduler

from test_aerowear import (
    TestingSessionLocal,
    _add_item,
    _make_weather,
    _register_and_login,
    client,
    engine,
)


@pytest.fixture(autouse=True)
def setup_db_isolated():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def _add_winter_wardrobe(headers: dict, windproof_outer: bool = True, with_umbrella: bool = False) -> dict:
    _add_item(headers, name="Kalın Pamuk Gömlek", category="ust_giyim", subcategory="gömlek",
              color="beyaz", fabric="kalın pamuk", thickness="kalın", warmth_level=4)
    _add_item(headers, name="Yün Kazak", category="ust_giyim", subcategory="kazak",
              color="lacivert", fabric="yün", thickness="kalın", warmth_level=5)
    _add_item(headers, name="Kot Pantolon", category="alt_giyim", subcategory="jean",
              color="siyah", fabric="kot", thickness="kalın", warmth_level=4)
    _add_item(headers, name="Kışlık Bot", category="ayakkabi", subcategory="bot",
              color="siyah", fabric="deri", thickness="kalın", warmth_level=5, rain_resistant=True)
    if windproof_outer:
        _add_item(headers, name="Membran Rüzgâr Kesici Mont", category="dis_giyim", subcategory="mont",
                  color="siyah", fabric="gore-tex membran", thickness="kalın", warmth_level=5,
                  rain_resistant=True, wind_resistance="high")
    else:
        _add_item(headers, name="Kalın Pamuk Ceket", category="dis_giyim", subcategory="ceket",
                  color="bej", fabric="kalın pamuk", thickness="kalın", warmth_level=3,
                  rain_resistant=False)
    if with_umbrella:
        _add_item(headers, name="Katlanır Şemsiye", category="aksesuar", subcategory="şemsiye",
                  color="siyah", fabric="polyester", thickness="ince", warmth_level=1)
    return headers


def test_wind_resistance_derivation_rules():
    assert derive_wind_resistance("gore-tex membran") == "high"
    assert derive_wind_resistance("softshell") == "high"
    assert derive_wind_resistance("deri") == "high"
    assert derive_wind_resistance("kalın pamuk") == "medium"
    assert derive_wind_resistance("kot") == "medium"
    assert derive_wind_resistance("gabardin") == "medium"
    assert derive_wind_resistance("ince pamuk") == "low"
    assert derive_wind_resistance("keten") == "low"
    assert derive_wind_resistance("viskon") == "low"
    assert derive_wind_resistance("triko") == "low"
    assert derive_wind_resistance("", "mont", rain_resistant=True) == "high"
    assert normalize_wind_resistance("YÜKSEK") == "high"
    item = BaseClothing(1, "Test", "dis_giyim", "mont", "siyah", fabric="membran")
    assert item.wind_resistance == "high"
    assert item.is_strictly_windproof() is True


def test_wind_resistance_api_auto_derived_on_create():
    _, h = _register_and_login("derive@aerowear.ai")
    item = _add_item(h, name="Test Kaban", category="dis_giyim", subcategory="kaban",
                     fabric="gore-tex membran", thickness="kalın", warmth_level=5)
    assert item["wind_resistance"] == "high"
    item2 = _add_item(h, name="İnce Keten Gömlek", category="ust_giyim", subcategory="gömlek",
                      fabric="keten", thickness="ince", warmth_level=2)
    assert item2["wind_resistance"] == "low"


def test_wind_rule_constants_and_thresholds():
    assert should_block_umbrella(35.0) is False
    assert should_block_umbrella(35.1) is True
    assert requires_windbreaker(4.0, 25.0) is True
    assert requires_windbreaker(4.0, 24.0) is False
    # Keşan poyrazı: 8°C, 42 km/sa
    assert requires_windbreaker(8.0, 42.0) is True
    assert requires_windbreaker(20.0, 42.0) is False


def test_kesan_poyraz_8c_42km_mandatory_windbreaker_and_no_umbrella():
    """Keşan senaryosu: 8°C, 42 km/sa poyraz -> rüzgâr kesici zorunlu, şemsiye engelli."""
    _, h = _register_and_login("kesan@aerowear.ai")
    _add_winter_wardrobe(h, windproof_outer=True, with_umbrella=True)

    weather = _make_weather(8.0, precip_prob=60.0, wind=42.0)
    with patch("app.routers.outfits.weather_service.get_weather_for_user", new=AsyncMock(return_value=weather)):
        resp = client.get("/api/outfits/today", headers=h)
        assert resp.status_code == 200
        outfit = resp.json()["outfit"]
        assert outfit is not None
        names = [i["clothing_item"]["name"] for i in outfit["items"]]
        assert "Membran Rüzgâr Kesici Mont" in names
        assert "Katlanır Şemsiye" not in names
        explanation = outfit["explanation"].lower()
        assert "şemsiye" in explanation
        assert "rüzgâr" in explanation
        assert outfit["date"] == datetime.now(pytz.timezone("Europe/Istanbul")).strftime("%Y-%m-%d")


def test_kesan_without_windbreaker_reports_missing_not_fabricated():
    _, h = _register_and_login("kesan2@aerowear.ai")
    _add_winter_wardrobe(h, windproof_outer=False, with_umbrella=True)

    weather = _make_weather(8.0, precip_prob=60.0, wind=42.0)
    with patch("app.routers.outfits.weather_service.get_weather_for_user", new=AsyncMock(return_value=weather)):
        data = client.get("/api/outfits/today", headers=h).json()
        assert data["outfit"] is None
        assert any("rüzgâr kesici" in m.lower() for m in data["missing_categories"])
        assert "bulunamadı" in data["message"]


def test_fabric_difference_thick_cotton_vs_windproof_jacket():
    _, h = _register_and_login("fabric@aerowear.ai")
    _add_item(h, name="Kalın Sweatshirt", category="ust_giyim", subcategory="sweatshirt",
              color="gri", fabric="kalın pamuk", thickness="kalın", warmth_level=4)
    _add_item(h, name="Jean", category="alt_giyim", subcategory="jean",
              color="lacivert", fabric="kot", thickness="kalın", warmth_level=3)
    _add_item(h, name="Sneaker", category="ayakkabi", subcategory="spor ayakkabı",
              color="beyaz", fabric="deri", thickness="orta", warmth_level=2)
    _add_item(h, name="Kalın Pamuk Ceket", category="dis_giyim", subcategory="ceket",
              color="bej", fabric="kalın pamuk", thickness="kalın", warmth_level=3)
    _add_item(h, name="Softshell Rüzgâr Kesici", category="dis_giyim", subcategory="mont",
              color="siyah", fabric="softshell", thickness="kalın", warmth_level=4,
              rain_resistant=True)

    with patch("app.routers.outfits.weather_service.get_weather_for_user",
               new=AsyncMock(return_value=_make_weather(9.0, wind=30.0))):
        outfit = client.get("/api/outfits/today", headers=h).json()["outfit"]
        assert outfit is not None
        names = [i["clothing_item"]["name"] for i in outfit["items"]]
        assert "Softshell Rüzgâr Kesici" in names
        assert "Kalın Pamuk Ceket" not in names


def test_umbrella_blocked_only_above_35kmh():
    umbrella = BaseClothing(10, "Şemsiye", "aksesuar", "şemsiye", "siyah", fabric="polyester")
    assert OutfitGenerator._hard_weather_filter(
        umbrella, eff_temp=15.0, min_temp=12.0, precip_prob=70.0, wind_speed=42.0
    ) is False
    assert OutfitGenerator._hard_weather_filter(
        umbrella, eff_temp=15.0, min_temp=12.0, precip_prob=70.0, wind_speed=15.0
    ) is True


def test_scenario_cold_low_temp_high_wind_5c_30km():
    _, h = _register_and_login("coldwind@aerowear.ai")
    _add_winter_wardrobe(h, windproof_outer=True)
    weather = _make_weather(5.0, wind=30.0)
    with patch("app.routers.outfits.weather_service.get_weather_for_user", new=AsyncMock(return_value=weather)):
        outfit = client.get("/api/outfits/today", headers=h).json()["outfit"]
        assert outfit is not None
        names = [i["clothing_item"]["name"] for i in outfit["items"]]
        assert "Membran Rüzgâr Kesici Mont" in names


def test_scenario_warm_summer_no_outer_and_no_sleepwear():
    _, h = _register_and_login("summer@aerowear.ai")
    _add_item(h, name="Keten Gömlek", category="ust_giyim", subcategory="gömlek",
              color="beyaz", fabric="keten", thickness="ince", warmth_level=1)
    _add_item(h, name="Şort", category="alt_giyim", subcategory="şort",
              color="bej", fabric="pamuk", thickness="ince", warmth_level=1)
    _add_item(h, name="Sandalet", category="ayakkabi", subcategory="sandalet",
              color="bej", fabric="deri", thickness="ince", warmth_level=1)
    _add_item(h, name="Kışlık Mont", category="dis_giyim", subcategory="mont",
              color="siyah", fabric="membran", thickness="kalın", warmth_level=5)
    with patch("app.routers.outfits.weather_service.get_weather_for_user",
               new=AsyncMock(return_value=_make_weather(30.0, wind=5.0))):
        outfit = client.get("/api/outfits/today", headers=h).json()["outfit"]
        assert outfit is not None
        names = [i["clothing_item"]["name"] for i in outfit["items"]]
        assert "Kışlık Mont" not in names
        assert "Şort" in names


def test_scenario_scheduler_uses_local_today_with_cached_weather_date():
    """Önbellek hava verisi dünün tarihini taşısa bile kombin bugünkü tarihle kaydedilir, mükerrer olmaz."""
    import asyncio

    user_data, h = _register_and_login("cached@aerowear.ai")
    _add_item(h, name="Gömlek", category="ust_giyim", subcategory="gömlek", color="beyaz", warmth_level=2)
    _add_item(h, name="Pantolon", category="alt_giyim", subcategory="kumaş pantolon", color="lacivert", warmth_level=3)
    _add_item(h, name="Ayakkabı", category="ayakkabi", subcategory="klasik ayakkabı", color="siyah", warmth_level=2)

    tz = pytz.timezone("Europe/Istanbul")
    today = datetime.now(tz).strftime("%Y-%m-%d")
    yesterday = (datetime.now(tz) - timedelta(days=1)).strftime("%Y-%m-%d")
    client.put("/api/profile", json={"notification_time": datetime.now(tz).strftime("%H:%M"),
                                      "notification_enabled": True}, headers=h)

    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.id == user_data["id"]).first()
        scheduler = DailyScheduler()
        scheduler.weather_service.get_weather_for_user = AsyncMock(
            return_value=_make_weather(16.0, weather_date=yesterday)
        )
        first = asyncio.run(scheduler.process_user_daily_outfit(db, user, force=False))
        second = asyncio.run(scheduler.process_user_daily_outfit(db, user, force=False))
        assert first is True
        assert second is False
        outfits = db.query(Outfit).filter(Outfit.user_id == user.id).all()
        assert len(outfits) == 1
        assert outfits[0].date == today
        notifs = db.query(Notification).filter(Notification.user_id == user.id).all()
        assert len(notifs) == 1
    finally:
        db.close()


def test_secret_key_is_required(monkeypatch):
    from pydantic import ValidationError
    from app.config import Settings

    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None)
    assert "SECRET_KEY" in str(exc_info.value)


# ---------------------------- RAG + Guardrail -------------------------------
def test_rag_retriever_returns_relevant_sources():
    from app.rag.retriever import get_retriever

    retriever = get_retriever()
    assert len(retriever.docs) >= 15
    query = retriever.build_query(
        temperature=8.0, feels_like=2.0, wind_speed=42.0,
        precipitation_probability=70.0, condition_label="Yağmurlu",
        outfit_names=["Membran Mont", "Yün Kazak"],
    )
    docs = retriever.retrieve(query, top_k=3)
    assert 2 <= len(docs) <= 4
    titles = " ".join(d.title.lower() for d in docs)
    assert any(k in titles for k in ("şemsiye", "rüzgâr", "wind", "bofor", "membran", "poyraz"))
    for d in docs:
        assert d.source and d.title and d.content


def test_rag_service_fallback_without_ollama_cites_sources():
    import asyncio
    from app.rag.service import RAGService
    from app.rag.generator import OllamaGenerator

    service = RAGService(generator=OllamaGenerator(enabled=False))
    items = [
        {"name": "Membran Rüzgâr Kesici Mont", "category": "dis_giyim", "subcategory": "mont",
         "fabric": "membran", "wind_resistance": "high", "warmth_level": 5},
        {"name": "Yün Kazak", "category": "ust_giyim", "subcategory": "kazak",
         "fabric": "yün", "wind_resistance": "medium", "warmth_level": 5},
    ]
    weather = {"city": "Keşan", "temperature": 8.0, "feels_like": 1.0, "wind_speed": 42.0,
               "precipitation_probability": 60.0, "condition_label": "Yağmurlu"}
    result = asyncio.run(service.enrich_explanation(items, weather, "Kural tabanlı ön açıklama."))
    assert result["llm_used"] is False
    assert result["guardrail_passed"] is True
    assert result["sources"], "RAG kaynakları boş olmamalı"
    assert "[" in result["explanation"]
    assert "şemsiye" in result["explanation"].lower()


def test_guardrail_catches_hallucinated_item_and_umbrella():
    from app.rag.guardrail import check_explanation

    items = [
        {"name": "Membran Mont", "category": "dis_giyim", "subcategory": "mont", "wind_resistance": "high"},
    ]
    weather = {"wind_speed": 42.0, "feels_like": 2.0}
    bad_text = "Bugün şemsiye almalısın ve yanına lacivert kaban giymelisin."
    fallback = "Güvenli kural tabanlı açıklama."
    res = check_explanation(bad_text, items, weather, fallback_text=fallback)
    assert res.passed is False
    assert res.corrected is True
    assert res.text == fallback
    joined = " ".join(res.issues)
    assert "şemsiye" in joined
    assert "kaban" in joined


def test_guardrail_accepts_consistent_explanation():
    from app.rag.guardrail import check_explanation

    items = [
        {"name": "Membran Mont", "category": "dis_giyim", "subcategory": "mont", "wind_resistance": "high"},
        {"name": "Yün Kazak", "category": "ust_giyim", "subcategory": "kazak", "wind_resistance": "medium"},
    ]
    weather = {"wind_speed": 42.0, "feels_like": 2.0}
    good_text = (
        "Rüzgâr 42 km/sa olduğu için şemsiye önerilmedi; ters dönme riski vardır. "
        "Rüzgâr kesici Membran Mont ve Yün Kazak ile sıcak kalabilirsin."
    )
    res = check_explanation(good_text, items, weather, fallback_text="yedek")
    assert res.passed is True
    assert res.text == good_text


def test_guardrail_blocks_windbreaker_contradiction():
    from app.rag.guardrail import check_explanation

    items = [{"name": "Yün Kazak", "category": "ust_giyim", "subcategory": "kazak"}]
    weather = {"wind_speed": 30.0, "feels_like": 4.0}
    bad = "Bugün rüzgâr kesici gerekmez, Yün Kazak yeterlidir."
    res = check_explanation(bad, items, weather, fallback_text="eksik: rüzgâr kesici dış giyim")
    assert res.passed is False
    assert res.corrected is True
    assert any("rüzgâr kesici" in i for i in res.issues)
