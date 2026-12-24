# -*- coding: utf-8 -*-
"""Aerowear AI - 20 hava senaryosu x 2-3 örnek gardırop otomatik değerlendirme betiği.

Çalıştırma (proje kökünden):
    backend\\.venv\\Scripts\\python.exe evaluation\\evaluate_scenarios.py

Çıktı:
    evaluation/evaluation_results.md  (senaryo bazlı tablo + doğruluk oranları)
    stdout: özet skorlar
"""
from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("SECRET_KEY", "evaluation-secret-key-0123456789abcdef")
os.environ.setdefault("OLLAMA_ENABLED", "false")
os.environ.setdefault("SCHEDULER_ENABLED", "false")

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.database import Base  # noqa: E402
from app.models import ClothingItem, User  # noqa: E402
from app.schemas import WeatherSummaryOut  # noqa: E402
from app.services.outfit_engine import OutfitGenerator  # noqa: E402


# ---------------------------------------------------------------------------
# Örnek gardıroplar
# ---------------------------------------------------------------------------
def item(name, category, subcategory, color, fabric, thickness, warmth, rain=False, wind=None, style="günlük"):
    return {
        "name": name, "category": category, "subcategory": subcategory, "color": color,
        "fabric": fabric, "thickness": thickness, "warmth_level": warmth,
        "rain_resistant": rain, "wind_resistance": wind, "style": style,
    }


WARDROBES: Dict[str, List[Dict[str, Any]]] = {
    "kapsamli_kis": [
        item("Kalın Pamuk Gömlek", "ust_giyim", "gömlek", "beyaz", "kalın pamuk", "kalın", 4),
        item("Yün Kazak", "ust_giyim", "kazak", "lacivert", "yün", "kalın", 5),
        item("Gri Sweatshirt", "ust_giyim", "sweatshirt", "gri", "pamuk", "orta", 3),
        item("Beyaz Tişört", "ust_giyim", "tişört", "beyaz", "ince pamuk", "ince", 1),
        item("Siyah Jean", "alt_giyim", "jean", "siyah", "kot", "kalın", 4),
        item("Lacivert Kumaş Pantolon", "alt_giyim", "kumaş pantolon", "lacivert", "polyester", "orta", 3),
        item("Membran Mont", "dis_giyim", "mont", "siyah", "gore-tex membran", "kalın", 5, rain=True, wind="high"),
        item("Kalın Pamuk Ceket", "dis_giyim", "ceket", "bej", "kalın pamuk", "kalın", 3),
        item("Su Geçirmez Yağmurluk", "dis_giyim", "yağmurluk", "siyah", "polyester membran", "ince", 3, rain=True, wind="high"),
        item("Kışlık Bot", "ayakkabi", "bot", "siyah", "deri", "kalın", 5, rain=True),
        item("Beyaz Sneaker", "ayakkabi", "spor ayakkabı", "beyaz", "polyester", "orta", 2),
        item("Yün Bere", "aksesuar", "bere", "gri", "yün", "kalın", 4),
        item("Yün Atkı", "aksesuar", "atkı", "lacivert", "yün", "kalın", 4),
        item("Katlanır Şemsiye", "aksesuar", "şemsiye", "siyah", "polyester", "ince", 1),
    ],
    "ofis": [
        item("Beyaz Gömlek", "ust_giyim", "gömlek", "beyaz", "pamuk", "ince", 2, style="klasik"),
        item("Lacivert Yün Kazak", "ust_giyim", "kazak", "lacivert", "yün", "kalın", 4, style="klasik"),
        item("Lacivert Kumaş Pantolon", "alt_giyim", "kumaş pantolon", "lacivert", "polyester", "orta", 3, style="klasik"),
        item("Mavi Jean", "alt_giyim", "jean", "mavi", "kot", "orta", 3),
        item("Bej Trençkot", "dis_giyim", "trençkot", "bej", "gabardin", "orta", 3, rain=True, wind="high", style="klasik"),
        item("Siyah Klasik Ayakkabı", "ayakkabi", "klasik ayakkabı", "siyah", "deri", "orta", 2, style="klasik"),
        item("Beyaz Spor Ayakkabı", "ayakkabi", "spor ayakkabı", "beyaz", "polyester", "orta", 2),
        item("Gri Atkı", "aksesuar", "atkı", "gri", "yün", "orta", 3),
        item("Katlanır Şemsiye", "aksesuar", "şemsiye", "siyah", "polyester", "ince", 1),
    ],
    "yazlik": [
        item("Beyaz Tişört", "ust_giyim", "tişört", "beyaz", "ince pamuk", "ince", 1),
        item("Keten Gömlek", "ust_giyim", "gömlek", "bej", "keten", "ince", 1),
        item("Bej Şort", "alt_giyim", "şort", "bej", "pamuk", "ince", 1),
        item("Mavi Jean", "alt_giyim", "jean", "mavi", "kot", "ince", 2),
        item("Deri Sandalet", "ayakkabi", "sandalet", "bej", "deri", "ince", 1),
        item("Beyaz Sneaker", "ayakkabi", "spor ayakkabı", "beyaz", "polyester", "ince", 2),
        item("Hasır Şapka", "aksesuar", "şapka", "bej", "pamuk", "ince", 1),
        item("Katlanır Şemsiye", "aksesuar", "şemsiye", "siyah", "polyester", "ince", 1),
    ],
    "ruzgar_kumas": [
        item("Kalın Pamuk Gömlek", "ust_giyim", "gömlek", "beyaz", "kalın pamuk", "kalın", 4),
        item("Gri Sweatshirt", "ust_giyim", "sweatshirt", "gri", "kalın pamuk", "kalın", 4),
        item("Siyah Jean", "alt_giyim", "jean", "siyah", "kot", "kalın", 4),
        item("Kalın Pamuk Ceket", "dis_giyim", "ceket", "bej", "kalın pamuk", "kalın", 3),
        item("Kışlık Bot", "ayakkabi", "bot", "siyah", "deri", "kalın", 5, rain=True),
        item("Katlanır Şemsiye", "aksesuar", "şemsiye", "siyah", "polyester", "ince", 1),
    ],
}


def make_weather(date_str: str, temp: float, wind: float, precip: float, label: str = "Parçalı Bulutlu") -> WeatherSummaryOut:
    code = 63 if precip >= 50 else 2
    return WeatherSummaryOut(
        city="Keşan / Edirne", date=date_str, temperature=temp, feels_like=temp,
        temp_min=temp - 3, temp_max=temp + 3, humidity=65.0, wind_speed=wind,
        precipitation_probability=precip, precipitation=2.0 if precip >= 50 else 0.0,
        weather_code=code, condition_label="Yağmurlu" if precip >= 50 else label,
        sunrise="07:40", sunset="17:40", hourly=[],
        morning_temp=temp - 2, noon_temp=temp + 2, evening_temp=temp - 1,
        day_advice="", is_cached_fallback=False,
    )


# ---------------------------------------------------------------------------
# 20 senaryo x 2-3 gardırop
# ---------------------------------------------------------------------------
# Her vaka: (gardırop_adı, beklentiler)
#   required_all: hepsi seçilmeli | required_any: en az biri | forbidden: hiçbiri
#   expect_none: kombin üretilmemeli | missing_any: eksik kategorisinde geçmeli
SCENARIOS: List[Dict[str, Any]] = [
    {"id": 1, "name": "Ilık yaz (28°C, 8 km/sa)", "temp": 28.0, "wind": 8.0, "precip": 5.0, "cases": [
        ("yazlik", {"required_all": ["Bej Şort"], "forbidden": ["Mavi Jean"]}),
        ("kapsamli_kis", {"required_all": ["Beyaz Tişört"], "forbidden": ["Membran Mont", "Kalın Pamuk Ceket"]}),
    ]},
    {"id": 2, "name": "Sıcak dalgası (32°C, 5 km/sa)", "temp": 32.0, "wind": 5.0, "precip": 0.0, "cases": [
        ("yazlik", {"required_all": ["Bej Şort"], "forbidden": ["Keten Gömlek"]}),
        ("ofis", {"forbidden": ["Bej Trençkot", "Lacivert Yün Kazak"]}),
    ]},
    {"id": 3, "name": "Ilık bahar (20°C, 10 km/sa)", "temp": 20.0, "wind": 10.0, "precip": 10.0, "cases": [
        ("ofis", {"required_any": ["Beyaz Gömlek", "Lacivert Yün Kazak"], "forbidden": ["Bej Trençkot"]}),
        ("yazlik", {"required_any": ["Beyaz Tişört", "Keten Gömlek"], "forbidden": []}),
        ("kapsamli_kis", {"required_any": ["Gri Sweatshirt", "Beyaz Tişört"], "forbidden": ["Membran Mont"]}),
    ]},
    {"id": 4, "name": "Serin sonbahar (14°C, 12 km/sa)", "temp": 14.0, "wind": 12.0, "precip": 20.0, "cases": [
        ("ofis", {"required_any": ["Lacivert Yün Kazak", "Beyaz Gömlek"], "forbidden": []}),
        ("kapsamli_kis", {"forbidden": ["Beyaz Tişört"]}),
    ]},
    {"id": 5, "name": "Yağmurlu (12°C, %80 yağış, 10 km/sa)", "temp": 12.0, "wind": 10.0, "precip": 80.0, "cases": [
        ("ofis", {"required_all": ["Bej Trençkot"]}),
        ("kapsamli_kis", {"required_any": ["Su Geçirmez Yağmurluk", "Membran Mont"]}),
        ("yazlik", {"forbidden": ["Deri Sandalet"]}),
    ]},
    {"id": 6, "name": "Sağanak (10°C, %90 yağış, 18 km/sa)", "temp": 10.0, "wind": 18.0, "precip": 90.0, "cases": [
        ("kapsamli_kis", {"required_any": ["Su Geçirmez Yağmurluk", "Membran Mont"], "required_all": ["Kışlık Bot"]}),
        ("ofis", {"required_all": ["Bej Trençkot"]}),
    ]},
    {"id": 7, "name": "Soğuk kış (5°C, 10 km/sa)", "temp": 5.0, "wind": 10.0, "precip": 10.0, "cases": [
        ("kapsamli_kis", {"required_all": ["Yün Kazak", "Membran Mont"]}),
        ("ofis", {"required_all": ["Lacivert Yün Kazak", "Bej Trençkot"]}),
        ("yazlik", {"expect_none": True, "missing_any": ["dış giyim"]}),
    ]},
    {"id": 8, "name": "Çok soğuk (0°C, 15 km/sa)", "temp": 0.0, "wind": 15.0, "precip": 20.0, "cases": [
        ("kapsamli_kis", {"required_all": ["Membran Mont"], "required_any": ["Yün Kazak", "Kalın Pamuk Gömlek"], "forbidden": ["Beyaz Tişört"]}),
        ("ruzgar_kumas", {"required_any": ["Kalın Pamuk Ceket", "Gri Sweatshirt"]}),
    ]},
    {"id": 9, "name": "Keşan poyrazı (8°C, 42 km/sa)", "temp": 8.0, "wind": 42.0, "precip": 60.0, "cases": [
        ("kapsamli_kis", {"required_all": ["Membran Mont"], "forbidden": ["Katlanır Şemsiye", "Kalın Pamuk Ceket"]}),
        ("ofis", {"required_all": ["Bej Trençkot"], "forbidden": ["Katlanır Şemsiye"]}),
        ("ruzgar_kumas", {"expect_none": True, "missing_any": ["rüzgâr kesici"]}),
    ]},
    {"id": 10, "name": "Kuvvetli rüzgâr (18°C, 40 km/sa)", "temp": 18.0, "wind": 40.0, "precip": 10.0, "cases": [
        ("kapsamli_kis", {"required_any": ["Membran Mont", "Su Geçirmez Yağmurluk"], "forbidden": ["Katlanır Şemsiye"]}),
        ("ofis", {"required_all": ["Bej Trençkot"], "forbidden": ["Katlanır Şemsiye"]}),
        ("yazlik", {"forbidden": ["Katlanır Şemsiye"]}),
    ]},
    {"id": 11, "name": "Orta rüzgâr (12°C, 28 km/sa)", "temp": 12.0, "wind": 28.0, "precip": 20.0, "cases": [
        ("kapsamli_kis", {"required_all": ["Membran Mont"]}),
        ("ruzgar_kumas", {"required_all": ["Kalın Pamuk Ceket"], "forbidden": ["Katlanır Şemsiye"]}),
    ]},
    {"id": 12, "name": "Ilık rüzgârlı (22°C, 36 km/sa)", "temp": 22.0, "wind": 36.0, "precip": 10.0, "cases": [
        ("yazlik", {"forbidden": ["Katlanır Şemsiye"]}),
        ("ofis", {"forbidden": ["Katlanır Şemsiye"]}),
        ("kapsamli_kis", {"forbidden": ["Katlanır Şemsiye", "Membran Mont"]}),
    ]},
    {"id": 13, "name": "Yağmur + kuvvetli rüzgâr (15°C, 38 km/sa, %85)", "temp": 15.0, "wind": 38.0, "precip": 85.0, "cases": [
        ("kapsamli_kis", {"required_all": ["Membran Mont"], "forbidden": ["Katlanır Şemsiye"]}),
        ("ofis", {"required_all": ["Bej Trençkot"], "forbidden": ["Katlanır Şemsiye"]}),
    ]},
    {"id": 14, "name": "Nemli sıcak (30°C, %70 nem, 6 km/sa)", "temp": 30.0, "wind": 6.0, "precip": 30.0, "cases": [
        ("yazlik", {"required_any": ["Beyaz Tişört", "Keten Gömlek"]}),
        ("kapsamli_kis", {"required_all": ["Beyaz Tişört"], "forbidden": ["Membran Mont", "Yün Kazak"]}),
    ]},
    {"id": 15, "name": "Ilık yağmur (18°C, %60 yağış, 8 km/sa)", "temp": 18.0, "wind": 8.0, "precip": 60.0, "cases": [
        ("ofis", {"required_all": ["Bej Trençkot"]}),
        ("kapsamli_kis", {"required_any": ["Su Geçirmez Yağmurluk", "Membran Mont"]}),
    ]},
    {"id": 16, "name": "Kış kuru soğuk (3°C, 20 km/sa)", "temp": 3.0, "wind": 20.0, "precip": 5.0, "cases": [
        ("kapsamli_kis", {"required_all": ["Membran Mont"], "required_any": ["Yün Kazak", "Kalın Pamuk Gömlek"]}),
        ("ofis", {"required_any": ["Lacivert Yün Kazak", "Bej Trençkot"]}),
        ("yazlik", {"expect_none": True, "missing_any": ["dış giyim"]}),
    ]},
    {"id": 17, "name": "Karlı (0°C, %70 yağış, 25 km/sa)", "temp": 0.0, "wind": 25.0, "precip": 70.0, "cases": [
        ("kapsamli_kis", {"required_all": ["Membran Mont"], "forbidden": ["Katlanır Şemsiye"]}),
        ("ofis", {"required_all": ["Bej Trençkot"], "forbidden": ["Katlanır Şemsiye"]}),
    ]},
    {"id": 18, "name": "Rüzgârlı yağmur (6°C, %75 yağış, 30 km/sa)", "temp": 6.0, "wind": 30.0, "precip": 75.0, "cases": [
        ("kapsamli_kis", {"required_any": ["Membran Mont", "Su Geçirmez Yağmurluk"], "forbidden": ["Katlanır Şemsiye", "Kalın Pamuk Ceket"]}),
        ("ruzgar_kumas", {"required_all": ["Kalın Pamuk Ceket"], "forbidden": ["Katlanır Şemsiye"]}),
    ]},
    {"id": 19, "name": "Sıcak ve rüzgârlı (33°C, 35 km/sa)", "temp": 33.0, "wind": 35.0, "precip": 0.0, "cases": [
        ("yazlik", {"required_all": ["Bej Şort"], "forbidden": ["Katlanır Şemsiye"]}),
        ("kapsamli_kis", {"required_all": ["Beyaz Tişört"], "forbidden": ["Membran Mont", "Yün Kazak"]}),
    ]},
    {"id": 20, "name": "Ilıman (16°C, 10 km/sa)", "temp": 16.0, "wind": 10.0, "precip": 15.0, "cases": [
        ("ofis", {"required_any": ["Beyaz Gömlek", "Lacivert Yün Kazak"], "forbidden": []}),
        ("yazlik", {"required_any": ["Beyaz Tişört", "Keten Gömlek"], "forbidden": []}),
        ("kapsamli_kis", {"forbidden": ["Beyaz Tişört", "Katlanır Şemsiye"]}),
    ]},
]


def setup_db():
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)()


def run_case(db, generator: OutfitGenerator, weather: WeatherSummaryOut, wardrobe_name: str, expectations: Dict[str, Any], user_id: int):
    # Kullanıcı ve gardırop kaydı
    db.query(ClothingItem).filter(ClothingItem.user_id == user_id).delete()
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        user = User(id=user_id, name="Değerlendirme Kullanıcısı", email=f"eval{user_id}@aerowear.ai",
                    password_hash="x", city="Edirne", district="Keşan")
        db.add(user)
        db.commit()
    for i, spec in enumerate(WARDROBES[wardrobe_name], start=1):
        db.add(ClothingItem(user_id=user_id, name=spec["name"], category=spec["category"],
                            subcategory=spec["subcategory"], color=spec["color"],
                            fabric=spec["fabric"], thickness=spec["thickness"],
                            warmth_level=spec["warmth_level"], rain_resistant=spec["rain_resistant"],
                            wind_resistance=spec["wind_resistance"], style=spec["style"]))
    db.commit()

    outfit, missing = generator.generate_outfit_for_user(db=db, user=user, weather=weather, source="manual")
    failures: List[str] = []

    if expectations.get("expect_none"):
        if outfit is not None:
            failures.append("kombin üretildi ama üretilmemeliydi")
        missing_any = expectations.get("missing_any", [])
        if missing_any and not any(m.lower() in " ".join(missing).lower() for m in missing_any):
            failures.append(f"eksik kategorisi beklenen '{missing_any}' değil: {missing}")
    else:
        if outfit is None:
            failures.append(f"kombin üretilemedi; eksik: {missing}")
            return False, [], failures, missing
        selected = [oi.clothing_item.name for oi in outfit.items]
        for req in expectations.get("required_all", []):
            if req not in selected:
                failures.append(f"eksik beklenen parça: {req}")
        any_req = expectations.get("required_any", [])
        if any_req and not any(r in selected for r in any_req):
            failures.append(f"şu parçalardan en az biri bekleniyordu: {any_req}")
        for forb in expectations.get("forbidden", []):
            if forb in selected:
                failures.append(f"istenmeyen parça seçildi: {forb}")

    # Açıklama güvenlik kontrolü: rüzgâr > 35 iken şemsiye önerilmemeli
    if outfit is not None and weather.wind_speed > 35:
        exp = outfit.explanation.lower()
        if "şemsiye" in exp and "önerilmedi" not in exp and "önerilmez" not in exp:
            failures.append("rüzgâr > 35 iken açıklamada şemsiye önerisi var")

    selected_names = [oi.clothing_item.name for oi in outfit.items] if outfit else []
    return (len(failures) == 0), selected_names, failures, missing


def main() -> int:
    db = setup_db()
    generator = OutfitGenerator()
    today = datetime.now().strftime("%Y-%m-%d")
    rows: List[Dict[str, Any]] = []
    total = passed = 0
    user_id = 1000

    for scenario in SCENARIOS:
        weather = make_weather(today, scenario["temp"], scenario["wind"], scenario["precip"])
        cases = scenario["cases"]
        scenario_total = len(cases)
        scenario_pass = 0
        details = []
        for wardrobe_name, exp in cases:
            user_id += 1
            ok, selected, failures, missing = run_case(db, generator, weather, wardrobe_name, exp, user_id)
            total += 1
            if ok:
                passed += 1
                scenario_pass += 1
            details.append({
                "wardrobe": wardrobe_name, "ok": ok, "selected": selected,
                "failures": failures, "missing": missing,
            })
        rows.append({
            "id": scenario["id"], "name": scenario["name"],
            "wardrobes": ", ".join(c[0] for c in cases),
            "pass": scenario_pass, "total": scenario_total,
            "all_ok": scenario_pass == scenario_total,
            "details": details,
        })
        status = "PASS" if scenario_pass == scenario_total else "FAIL"
        print(f"[{status}] Senaryo {scenario['id']:>2} - {scenario['name']} ({scenario_pass}/{scenario_total})")
        for d in details:
            if not d["ok"]:
                print(f"    - {d['wardrobe']}: {d['failures']} ... seçilen: {d['selected']} eksik: {d['missing']}")

    accuracy = (passed / total * 100.0) if total else 0.0
    scenario_accuracy = sum(1 for r in rows if r["all_ok"]) / len(rows) * 100.0

    # Markdown raporu
    out = ROOT / "evaluation" / "evaluation_results.md"
    lines: List[str] = []
    lines.append("# Aerowear AI - Otomatik Değerlendirme Sonuçları (20 Senaryo)\n")
    lines.append(f"- Çalıştırma tarihi: {today}")
    lines.append("- Betik: `evaluation/evaluate_scenarios.py`")
    lines.append(f"- Toplam vaka (senaryo x gardırop): **{total}**")
    lines.append(f"- Başarılı vaka: **{passed}**")
    lines.append(f"- Vaka bazında doğruluk: **{accuracy:.1f}%**")
    lines.append(f"- Tamamen geçen senaryo: **{sum(1 for r in rows if r['all_ok'])}/{len(rows)} ({scenario_accuracy:.1f}%)**\n")
    lines.append("## Senaryo Bazlı Sonuç Tablosu\n")
    lines.append("| # | Senaryo | Gardıroplar | Geçen / Toplam | Sonuç |")
    lines.append("|---|---------|-------------|----------------|-------|")
    for r in rows:
        lines.append(f"| {r['id']} | {r['name']} | {r['wardrobes']} | {r['pass']}/{r['total']} | {'✅ PASS' if r['all_ok'] else '❌ FAIL'} |")
    lines.append("\n## Vaka Detayları\n")
    lines.append("| Senaryo | Gardırop | Sonuç | Seçilen Kombin | Not |")
    lines.append("|---------|----------|-------|----------------|-----|")
    for r in rows:
        for d in r["details"]:
            note = "—" if d["ok"] else "; ".join(d["failures"])
            selected = ", ".join(d["selected"]) if d["selected"] else "-"
            lines.append(f"| {r['id']} | {d['wardrobe']} | {'✅' if d['ok'] else '❌'} | {selected} | {note} |")
    lines.append("\n## Yöntem Notu\n")
    lines.append("- Her vaka, boş bir SQLite veritabanında ilgili gardıropla `OutfitGenerator.generate_outfit_for_user` çağrılarak koşturulur.")
    lines.append("- Sıcaklık, rüzgâr ve yağış ihtimali doğrudan `WeatherSummaryOut` nesnesiyle verilir; ağ/API bağımlılığı yoktur.")
    lines.append("- Beklentiler alan uzmanı kurallarına göre (MGM Bofor + ISO 7730 + rüzgâr-kumaş kuralları) önceden tanımlanmıştır.")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nBAŞARI: {passed}/{total} vaka ({accuracy:.1f}%), senaryo: {scenario_accuracy:.1f}%")
    print(f"Rapor yazıldı: {out}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
