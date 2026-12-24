# -*- coding: utf-8 -*-
"""SUS (System Usability Scale) yanıtlarını analiz eder.

Kullanım:
    python evaluation/analyze_sus.py evaluation/sus_responses.csv

CSV sütunları: participant,q1,q2,...,q10  (her puan 1-5)
Örnek dosya yoksa örnek veriyle demo çalışır.
"""
from __future__ import annotations

import csv
import statistics
import sys
from pathlib import Path
from typing import Dict, List


def calculate_sus(scores: List[int]) -> float:
    if len(scores) != 10:
        raise ValueError("SUS için tam olarak 10 puan gerekir.")
    for s in scores:
        if not 1 <= s <= 5:
            raise ValueError(f"Puan 1-5 aralığında olmalı: {s}")
    total = 0
    for idx, s in enumerate(scores):
        if idx % 2 == 0:  # 1,3,5,7,9 (tek sıra) -> pozitif
            total += s - 1
        else:             # 2,4,6,8,10 (çift sıra) -> negatif
            total += 5 - s
    return total * 2.5


def interpret(score: float) -> str:
    if score >= 85:
        return "İnanılmaz / Mükemmel"
    if score >= 72:
        return "İyi"
    if score >= 51:
        return "Kabul edilebilir"
    if score >= 35:
        return "Zayıf"
    return "Kabul edilemez"


def load_rows(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(argv: List[str]) -> int:
    if len(argv) > 1:
        path = Path(argv[1])
        if not path.exists():
            print(f"Dosya bulunamadı: {path}")
            return 1
        rows = load_rows(path)
    else:
        demo = Path(__file__).with_name("sus_responses.csv")
        if demo.exists():
            rows = load_rows(demo)
        else:
            print("CSV verilmedi ve örnek dosya yok. Kullanım: analyze_sus.py <csv>")
            return 1

    if not rows:
        print("CSV boş.")
        return 1

    results = []
    for row in rows:
        try:
            scores = [int(row[f"q{i}"]) for i in range(1, 11)]
        except (KeyError, ValueError) as exc:
            print(f"Satır atlandı ({row.get('participant', '?')}): {exc}")
            continue
        results.append((row.get("participant", "?"), calculate_sus(scores)))

    if not results:
        print("Geçerli katılımcı satırı yok.")
        return 1

    scores_only = [s for _, s in results]
    mean = statistics.mean(scores_only)
    sd = statistics.pstdev(scores_only) if len(scores_only) > 1 else 0.0
    median = statistics.median(scores_only)

    print("Katılımcı bazlı SUS puanları:")
    for pid, score in results:
        print(f"  {pid}: {score:.1f} ({interpret(score)})")
    print(f"\nKatılımcı sayısı : {len(results)}")
    print(f"Ortalama SUS     : {mean:.1f} ({interpret(mean)})")
    print(f"Standart sapma   : {sd:.1f}")
    print(f"Medyan           : {median:.1f}")
    print(f"En düşük / yüksek: {min(scores_only):.1f} / {max(scores_only):.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
