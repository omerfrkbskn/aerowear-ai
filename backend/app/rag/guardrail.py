"""Cevap Kontrol (Fact-Check / Guardrail) adımı.

LLM çıktısındaki halüsinasyonları ve güvenlik kurallarıyla çelişen ifadeleri yakalar:
1. Açıklamada geçen her kıyafet parçası gerçekten önerilen kombinde var mı?
2. Rüzgâr > 35 km/sa iken şemsiye öneriliyor mu?
3. Düşük sıcaklık + yüksek rüzgârda rüzgâr kesici uyarısıyla çelişen bir ifade var mı?
4. Soğuk/rüzgârlı havada rüzgâr kesici eksikse bu açıkça belirtilmiş mi?

Çelişki veya halüsinasyon varsa güvenli yedek açıklamaya dönülür.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.services.outfit_engine import (
    UMBRELLA_SUBCATEGORIES,
    requires_windbreaker,
    should_block_umbrella,
)

# Türkçe kıyafet adları: açıklamada geçerse kombinde karşılığı olmalı.
GARMENT_KEYWORDS = (
    "tişört", "gömlek", "sweatshirt", "kazak", "hoodie", "hırka", "atlet",
    "jean", "pantolon", "eşofman", "şort", "etek",
    "mont", "kaban", "ceket", "yağmurluk", "trençkot", "yelek", "rüzgarlık", "rüzgârlık",
    "bot", "çizme", "sandalet", "ayakkabı",
    "bere", "atkı", "eldiven", "şapka", "çanta", "gözlük",
)

_NEGATION_MARKERS = (
    "önerilmedi", "önerilmez", "önerilmiyor", "kullanmayın", "kullanılmamalı",
    "engellendi", "engellenir", "uygun değil", "kaçının", "risk", "ters dönme",
    "yerine", "değil",
)


def _fold(text: str) -> str:
    return (
        (text or "").lower()
        .replace("ı", "i")
        .replace("ş", "s")
        .replace("ğ", "g")
        .replace("ü", "u")
        .replace("ö", "o")
        .replace("ç", "c")
    )


def _item_matches_keyword(item: Dict[str, Any], keyword: str) -> bool:
    haystack = _fold(
        " ".join(
            str(item.get(k, "") or "")
            for k in ("name", "subcategory", "category")
        )
    )
    kw = _fold(keyword)
    if kw in haystack:
        return True
    # "ayakkabı" -> "spor ayakkabi" gibi gövde eşleşmeleri için ilk 5 harf
    return len(kw) >= 5 and kw[:5] in haystack


@dataclass
class GuardrailResult:
    text: str
    passed: bool
    issues: List[str] = field(default_factory=list)
    corrected: bool = False
    sources: List[str] = field(default_factory=list)


def check_explanation(
    explanation: str,
    outfit_items: List[Dict[str, Any]],
    weather: Dict[str, Any],
    fallback_text: str,
) -> GuardrailResult:
    """LLM açıklamasını doğrular; sorun varsa güvenli yedek metni döndürür."""
    text = (explanation or "").strip()
    issues: List[str] = []

    if not text:
        issues.append("boş açıklama")
        return GuardrailResult(text=fallback_text, passed=False, issues=issues, corrected=True)

    folded = _fold(text)
    wind = float(weather.get("wind_speed", 0) or 0)
    feels = float(weather.get("feels_like", 0) or 0)

    # 1) Kıyafet halüsinasyonu kontrolü
    for kw in GARMENT_KEYWORDS:
        fkw = _fold(kw)
        if fkw in folded:
            if not any(_item_matches_keyword(it, kw) for it in outfit_items):
                issues.append(f"kombinde olmayan kıyafet bahsediliyor: {kw}")

    # 2) Rüzgâr > 35 km/sa iken şemsiye önerisi
    if should_block_umbrella(wind):
        if any(u in folded for u in ("semsiye", "şemsiye")):
            # Cümle bazında incele: olumsuzlama yoksa öneri olarak kabul et
            sentences = re.split(r"(?<=[.!?])\s+", text)
            for sent in sentences:
                fsent = _fold(sent)
                if "semsiye" in fsent and not any(m in fsent for m in _NEGATION_MARKERS):
                    issues.append("rüzgâr > 35 km/sa iken şemsiye öneriliyor")
                    break

    # 3) Zorunlu rüzgâr kesici ile çelişki
    if requires_windbreaker(feels, wind):
        contradiction_phrases = (
            "ruzgar kesici gerekmez", "ruzgar kesiciye gerek yok", "ruzgar kesici gerekli degil",
            "ruzgar kesici gerekmiyor", "mont gerekmez", "dis katman gerekmez",
        )
        if any(p in folded for p in contradiction_phrases):
            issues.append("rüzgâr kesici zorunluluğuyla çelişen ifade var")

        has_windproof_outer = any(
            it.get("category") == "dis_giyim" and it.get("wind_resistance") == "high"
            for it in outfit_items
        )
        if not has_windproof_outer:
            mentions_gap = any(
                k in folded for k in ("eksik", "bulunmuyor", "yok", "temin", "ruzgar kesici")
            )
            if not mentions_gap:
                issues.append("rüzgâr kesici eksikliği açıkça belirtilmemiş")

    if issues:
        return GuardrailResult(text=fallback_text, passed=False, issues=issues, corrected=True)
    return GuardrailResult(text=text, passed=True, issues=[])
