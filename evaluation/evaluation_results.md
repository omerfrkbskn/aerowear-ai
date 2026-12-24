# Aerowear AI - Otomatik Değerlendirme Sonuçları (20 Senaryo)

- Çalıştırma tarihi: 2026-12-23
- Betik: `evaluation/evaluate_scenarios.py`
- Toplam vaka (senaryo x gardırop): **48**
- Başarılı vaka: **48**
- Vaka bazında doğruluk: **100.0%**
- Tamamen geçen senaryo: **20/20 (100.0%)**

## Senaryo Bazlı Sonuç Tablosu

| # | Senaryo | Gardıroplar | Geçen / Toplam | Sonuç |
|---|---------|-------------|----------------|-------|
| 1 | Ilık yaz (28°C, 8 km/sa) | yazlik, kapsamli_kis | 2/2 | ✅ PASS |
| 2 | Sıcak dalgası (32°C, 5 km/sa) | yazlik, ofis | 2/2 | ✅ PASS |
| 3 | Ilık bahar (20°C, 10 km/sa) | ofis, yazlik, kapsamli_kis | 3/3 | ✅ PASS |
| 4 | Serin sonbahar (14°C, 12 km/sa) | ofis, kapsamli_kis | 2/2 | ✅ PASS |
| 5 | Yağmurlu (12°C, %80 yağış, 10 km/sa) | ofis, kapsamli_kis, yazlik | 3/3 | ✅ PASS |
| 6 | Sağanak (10°C, %90 yağış, 18 km/sa) | kapsamli_kis, ofis | 2/2 | ✅ PASS |
| 7 | Soğuk kış (5°C, 10 km/sa) | kapsamli_kis, ofis, yazlik | 3/3 | ✅ PASS |
| 8 | Çok soğuk (0°C, 15 km/sa) | kapsamli_kis, ruzgar_kumas | 2/2 | ✅ PASS |
| 9 | Keşan poyrazı (8°C, 42 km/sa) | kapsamli_kis, ofis, ruzgar_kumas | 3/3 | ✅ PASS |
| 10 | Kuvvetli rüzgâr (18°C, 40 km/sa) | kapsamli_kis, ofis, yazlik | 3/3 | ✅ PASS |
| 11 | Orta rüzgâr (12°C, 28 km/sa) | kapsamli_kis, ruzgar_kumas | 2/2 | ✅ PASS |
| 12 | Ilık rüzgârlı (22°C, 36 km/sa) | yazlik, ofis, kapsamli_kis | 3/3 | ✅ PASS |
| 13 | Yağmur + kuvvetli rüzgâr (15°C, 38 km/sa, %85) | kapsamli_kis, ofis | 2/2 | ✅ PASS |
| 14 | Nemli sıcak (30°C, %70 nem, 6 km/sa) | yazlik, kapsamli_kis | 2/2 | ✅ PASS |
| 15 | Ilık yağmur (18°C, %60 yağış, 8 km/sa) | ofis, kapsamli_kis | 2/2 | ✅ PASS |
| 16 | Kış kuru soğuk (3°C, 20 km/sa) | kapsamli_kis, ofis, yazlik | 3/3 | ✅ PASS |
| 17 | Karlı (0°C, %70 yağış, 25 km/sa) | kapsamli_kis, ofis | 2/2 | ✅ PASS |
| 18 | Rüzgârlı yağmur (6°C, %75 yağış, 30 km/sa) | kapsamli_kis, ruzgar_kumas | 2/2 | ✅ PASS |
| 19 | Sıcak ve rüzgârlı (33°C, 35 km/sa) | yazlik, kapsamli_kis | 2/2 | ✅ PASS |
| 20 | Ilıman (16°C, 10 km/sa) | ofis, yazlik, kapsamli_kis | 3/3 | ✅ PASS |

## Vaka Detayları

| Senaryo | Gardırop | Sonuç | Seçilen Kombin | Not |
|---------|----------|-------|----------------|-----|
| 1 | yazlik | ✅ | Beyaz Tişört, Bej Şort, Beyaz Sneaker, Hasır Şapka | — |
| 1 | kapsamli_kis | ✅ | Beyaz Tişört, Lacivert Kumaş Pantolon, Beyaz Sneaker | — |
| 2 | yazlik | ✅ | Beyaz Tişört, Bej Şort, Beyaz Sneaker, Hasır Şapka | — |
| 2 | ofis | ✅ | Beyaz Gömlek, Mavi Jean, Beyaz Spor Ayakkabı | — |
| 3 | ofis | ✅ | Beyaz Gömlek, Mavi Jean, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 3 | yazlik | ✅ | Keten Gömlek, Mavi Jean, Beyaz Sneaker | — |
| 3 | kapsamli_kis | ✅ | Beyaz Tişört, Lacivert Kumaş Pantolon, Beyaz Sneaker | — |
| 4 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 4 | kapsamli_kis | ✅ | Gri Sweatshirt, Lacivert Kumaş Pantolon, Kalın Pamuk Ceket, Beyaz Sneaker, Yün Bere | — |
| 5 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 5 | kapsamli_kis | ✅ | Gri Sweatshirt, Lacivert Kumaş Pantolon, Membran Mont, Kışlık Bot | — |
| 5 | yazlik | ✅ | Keten Gömlek, Mavi Jean, Beyaz Sneaker | — |
| 6 | kapsamli_kis | ✅ | Gri Sweatshirt, Lacivert Kumaş Pantolon, Membran Mont, Kışlık Bot | — |
| 6 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 7 | kapsamli_kis | ✅ | Yün Kazak, Siyah Jean, Membran Mont, Kışlık Bot, Yün Bere | — |
| 7 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 7 | yazlik | ✅ | - | — |
| 8 | kapsamli_kis | ✅ | Yün Kazak, Siyah Jean, Membran Mont, Kışlık Bot, Yün Bere | — |
| 8 | ruzgar_kumas | ✅ | Kalın Pamuk Gömlek, Siyah Jean, Kalın Pamuk Ceket, Kışlık Bot | — |
| 9 | kapsamli_kis | ✅ | Kalın Pamuk Gömlek, Lacivert Kumaş Pantolon, Membran Mont, Kışlık Bot, Yün Bere | — |
| 9 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 9 | ruzgar_kumas | ✅ | - | — |
| 10 | kapsamli_kis | ✅ | Gri Sweatshirt, Lacivert Kumaş Pantolon, Su Geçirmez Yağmurluk, Beyaz Sneaker, Yün Bere | — |
| 10 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 10 | yazlik | ✅ | Keten Gömlek, Mavi Jean, Beyaz Sneaker | — |
| 11 | kapsamli_kis | ✅ | Gri Sweatshirt, Lacivert Kumaş Pantolon, Membran Mont, Kışlık Bot | — |
| 11 | ruzgar_kumas | ✅ | Kalın Pamuk Gömlek, Siyah Jean, Kalın Pamuk Ceket, Kışlık Bot | — |
| 12 | yazlik | ✅ | Keten Gömlek, Mavi Jean, Beyaz Sneaker | — |
| 12 | ofis | ✅ | Beyaz Gömlek, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı | — |
| 12 | kapsamli_kis | ✅ | Beyaz Tişört, Lacivert Kumaş Pantolon, Su Geçirmez Yağmurluk, Beyaz Sneaker | — |
| 13 | kapsamli_kis | ✅ | Beyaz Tişört, Lacivert Kumaş Pantolon, Membran Mont, Kışlık Bot, Yün Bere | — |
| 13 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 14 | yazlik | ✅ | Beyaz Tişört, Bej Şort, Beyaz Sneaker, Hasır Şapka | — |
| 14 | kapsamli_kis | ✅ | Beyaz Tişört, Lacivert Kumaş Pantolon, Beyaz Sneaker | — |
| 15 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 15 | kapsamli_kis | ✅ | Beyaz Tişört, Lacivert Kumaş Pantolon, Su Geçirmez Yağmurluk, Kışlık Bot | — |
| 16 | kapsamli_kis | ✅ | Yün Kazak, Siyah Jean, Membran Mont, Kışlık Bot, Yün Bere | — |
| 16 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 16 | yazlik | ✅ | - | — |
| 17 | kapsamli_kis | ✅ | Kalın Pamuk Gömlek, Lacivert Kumaş Pantolon, Membran Mont, Kışlık Bot, Yün Bere | — |
| 17 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 18 | kapsamli_kis | ✅ | Kalın Pamuk Gömlek, Lacivert Kumaş Pantolon, Membran Mont, Kışlık Bot, Yün Bere | — |
| 18 | ruzgar_kumas | ✅ | Kalın Pamuk Gömlek, Siyah Jean, Kalın Pamuk Ceket, Kışlık Bot | — |
| 19 | yazlik | ✅ | Beyaz Tişört, Bej Şort, Beyaz Sneaker, Hasır Şapka | — |
| 19 | kapsamli_kis | ✅ | Beyaz Tişört, Lacivert Kumaş Pantolon, Beyaz Sneaker | — |
| 20 | ofis | ✅ | Lacivert Yün Kazak, Mavi Jean, Bej Trençkot, Beyaz Spor Ayakkabı, Gri Atkı | — |
| 20 | yazlik | ✅ | Keten Gömlek, Mavi Jean, Beyaz Sneaker | — |
| 20 | kapsamli_kis | ✅ | Gri Sweatshirt, Lacivert Kumaş Pantolon, Kalın Pamuk Ceket, Beyaz Sneaker, Yün Bere | — |

## Yöntem Notu

- Her vaka, boş bir SQLite veritabanında ilgili gardıropla `OutfitGenerator.generate_outfit_for_user` çağrılarak koşturulur.
- Sıcaklık, rüzgâr ve yağış ihtimali doğrudan `WeatherSummaryOut` nesnesiyle verilir; ağ/API bağımlılığı yoktur.
- Beklentiler alan uzmanı kurallarına göre (MGM Bofor + ISO 7730 + rüzgâr-kumaş kuralları) önceden tanımlanmıştır.
