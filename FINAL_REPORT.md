# Aerowear AI — Final Proje Raporu

**Ders:** Phyton Programlama
**Proje:** Aerowear AI — Yapay Zekâ Destekli Akıllı Gardırop ve Günlük Kombin Asistanı  
**Öğrenciler:** Erva Nur Hamide Erol — Öğrenci No: **2526006056** · Ömer Faruk Baskan — Öğrenci No: **2526006041** 
**Tarih:** 23 Aralık 2026

---

## 1. Kapsam Değişikliği ve Gerekçesi

Proje ilk tasarımda farklı bir çalışma adıyla, Streamlit tabanlı tek sayfalık bir arayüz ve çok-ajanlı (multi-agent) bir mimari öngörüyordu. Geliştirme sürecinde üç temel gerekçeyle kapsam güncellenmiştir:

1. **Aerowear AI adı:** Ürün adı, yalnızca "hava durumuna göre kıyafet" değil, rüzgâr-kumaş uyumu ve termal konfor odaklı bir giyim asistanı olduğunu yansıtacak şekilde belirlenmiştir.
2. **Streamlit yerine Next.js + FastAPI:** Streamlit, mobil kullanım, çevrimdışı PWA davranışı ve kullanıcıya özel bildirim/zamanlayıcı akışları için sınırlıdır. Next.js 15 (App Router, TypeScript, Tailwind CSS) ile duyarlı bir PWA arayüzü, FastAPI ile tiplendirilmiş REST API, JWT kimlik doğrulama, SQLAlchemy ORM ve APScheduler tabanlı günlük zamanlayıcı sağlanmıştır. Bu ayrım, değerlendirme ve test edilebilirliği de kolaylaştırmıştır.
3. **Saf çok-ajanlı yapıdan kural motoru + hibrit RAG/LLM yapısına geçiş:** Tamamen serbest LLM ajanlarına dayalı bir tasarım; tutarsızlık, halüsinasyon (gardıropta olmayan kıyafet önerme) ve yüksek gecikme riski taşır. Bunun yerine **açıklanabilir, deterministik bir kural motoru** (puanlama + sert filtreler) ana karar verici yapılmış; doğal dil gerekçesi ise **küçük bir RAG + yerel LLM (Ollama `qwen3:4b`) + cevap kontrol (guardrail)** katmanıyla üretilmiştir. Böylece karar güvenliği kural motorunda kalır, açıklama kalitesi artar ve LLM erişilemezse sistem kesintisiz çalışır.

---

## 2. Makine Öğrenmesi İfadesi (Dürüst Beyan)

Bu projede **eğitilmiş bir makine öğrenmesi modeli yoktur.** Kullanıcı geri bildirimleri (`cok_begendim`, `uygundu`, `kismen_uygundu`, `begenmedim`, `havaya_uygun_degildi`) bir modelin ağırlıklarını öğrenmez; ilgili kıyafetlerin tercih puanına **kural tabanlı sabit puan düzeltmeleri** (+8, +4, 0, −10, −12) ekler. Görsel analiz için OpenAI/Gemini anahtarı tanımlıysa dış servis kullanılır; tanımlı değilse baskın renk (PIL) ve dosya adı/alt tür sezgileriyle yerel çalışır. Yerel LLM yalnızca **açıklama üretimi** için kullanılır, kombin seçimine karar vermez. Rapor ve sunumda "model eğitildi" ifadesi kullanılmamalıdır; doğru ifade "kural tabanlı, açıklanabilir yapay zekâ destekli karar desteği"dir.

---

## 3. Mimari

- **Backend:** FastAPI, SQLAlchemy 2, Pydantic V2, SQLite/PostgreSQL, APScheduler, `python-jose` + `bcrypt`.
- **Domain katmanı:** `BaseClothing` ve kalıtımla türeyen `UpperClothing`, `LowerClothing`, `Outerwear`, `Footwear`, `Accessory` sınıfları; `Wardrobe` ve `UserPreferencesDomain`.
- **Servisler:** `WeatherService` (Open-Meteo + önbellek fallback), `OutfitGenerator` (kural motoru), `NotificationService`, `DailyScheduler`, `image_service`.
- **RAG katmanı (`backend/app/rag/`):**
  - `retriever.py`: `backend/knowledge_base/` altındaki 18 kaynaklı `.md` belgeyi indeksler. Varsayılan motor Türkçe karakter katlamalı **BM25 + TF-IDF kosinüs hibrit** skorlayıcıdır; `chromadb` kuruluysa ve `RAG_USE_CHROMA=true` ise ChromaDB arka ucu kullanılır, hata durumunda hibrit skorlamaya düşer. Sorguya göre en ilgili 2-4 belge döner.
  - `generator.py`: Ollama `qwen3:4b` ile kaynaklı, doğal Türkçe kombin gerekçesi üretir; Ollama yoksa kaynak belgelere `[1]`, `[2]` biçiminde atıf yapan kural tabanlı yedeğe döner.
  - `guardrail.py`: Cevap kontrol adımı — açıklamada geçen her kıyafetin kombinde olup olmadığını, rüzgâr > 35 km/sa iken şemsiye önerilmediğini ve rüzgâr kesici zorunluluğuyla çelişki bulunmadığını doğrular; ihlalde güvenli yedeğe döner.
  - `service.py`: Bu üç bileşeni `enrich_explanation` arayüzünde birleştirir.
- **Frontend:** Next.js App Router; ana ekran (günün kombini), gardırop, ekleme modalı (fotoğraf yükleme + gizlilik notu), kombin geçmişi, hava durumu, profil, PWA manifest ve service worker.
- **Güvenlik:** `SECRET_KEY` koda gömülü değildir; ortam değişkeni yoksa uygulama açıklayıcı `ValidationError` ile başlamayı reddeder. İlk kurulumda `Kurulum.bat`, `.env.example`'dan `backend/.env` oluşturup `secrets.token_urlsafe(48)` ile otomatik güvenli `SECRET_KEY` üretir.
- **Zamanlayıcı:** Günlük kombin tekrar kontrolü ve `Outfit.date` kaydı, hava verisinin (hatta önbellekten gelen eski tarihli verinin) tarihine değil **kullanıcının kendi saat dilimindeki bugünkü tarihine** göre yapılır.

---

## 4. Kombin Motoru Puanlaması

Her aday kombin `(üst, alt, dış giyim?, ayakkabı, aksesuar?)` çarpım kümesinden üretilir ve ağırlıklı toplam puanla seçilir:

| Bileşen | Ağırlık | İçerik |
|---------|---------|--------|
| Hava uyumu (`weather`) | 0.35 | Sıcaklık hedefi vs. ortalama ısı puanı, dış katman zorunluluğu, yağmur (+10 / −10), rüzgâr (+5), kumaş-kalınlık-rüzgâr katkısı (−35…+35) |
| Renk uyumu (`color`) | 0.20 | Nötr renk 92, tamamlayıcı 95, aynı renk 78, diğer 60 (tüm çiftlerin ortalaması) |
| Stil uyumu (`style`) | 0.20 | Kullanıcı stiliyle uyumlu parça oranı + stil tutarlılık bonusu |
| Tercih (`preference`) | 0.15 | Favori bonusu + geri bildirim puan düzeltmeleri |
| Çeşitlilik (`diversity`) | 0.10 | Son 7 günde kullanılan parçalara her tekrar için −18 |

**Sert filtreler (aday üretilmeden önce):** soğukta şort/sandalet/atlet; sıcakta kalın kışlık parçalar; yağışta sandalet; rüzgâr > 35 km/sa iken şemsiye; yağış ihtimali < %50 iken şemsiye; zorunlu rüzgâr kesici durumunda `wind_resistance != high` olan dış giyim; çok soğukta dış katmansız ince üst.

---

## 5. Rüzgâr-Kumaş Kuralları ve Sabitler

`wind_resistance` alanı `none / low / medium / high` değerlerini alır ve boşsa kumaş türünden türetilir:

| Kumaş örnekleri | Türetilen seviye |
|-----------------|------------------|
| membran, gore-tex, softshell, deri, yoğun dokuma yün, kaşe, yağmur korumalı dış giyim | `high` |
| kalın pamuk, kot/denim, gabardin, polyester, polyamid, yün, polar | `medium` |
| ince pamuk, keten, viskon, triko, modal, ipek | `low` |

Açıklamalı sabitler (`outfit_engine.py`), MGM Bofor ölçeği ve ISO 7730 termal konfor (hava hızı → konvektif ısı kaybı) mantığıyla gerekçelendirilmiştir:

| Sabit | Değer | Kural |
|-------|-------|-------|
| `WIND_UMBRELLA_BLOCK_KMH` | 35 km/sa | Rüzgâr > 35 iken şemsiye kesinlikle engellenir; ters dönme/güvenlik riski açıklamada belirtilir (Bofor 5-6). |
| `MANDATORY_WINDBREAKER_TEMP_C` + `WIND_MANDATORY_MIN_KMH` | < 5°C ve ≥ 25 km/sa | Rüzgâr kesici (`high`) dış katman zorunlu. |
| `WIND_STRONG_KMH` + `WIND_STRONG_COLD_TEMP_C` | ≥ 35 km/sa ve < 15°C | Kuvvetli rüzgâr + soğukta rüzgâr kesici zorunlu (Keşan poyrazı: 8°C, 42 km/sa bu koşula girer). |
| `WIND_IMPROVE_MIN_KMH` | 20 km/sa | Rüzgâr puanlamasının devreye girdiği eşik. |

Zorunlu rüzgâr kesici yoksa motor eksik parçayı uydurmaz; `missing_categories` içinde "rüzgâr kesici (rüzgâr geçirmez dış giyim)" döndürür ve kombin üretmez.

---

## 6. Değerlendirme Sonuçları

### 6.1 Otomatik Testler
- `pytest`: **26/26 test geçti (%100)** — çekirdek 9 senaryo, misafir/görsel analiz, Keşan poyrazı, şemsiye engeli, zorunlu rüzgâr kesici, kumaş farkı, zamanlayıcı tarih hatası, `SECRET_KEY` zorunluluğu, RAG retriever, LLM'siz fallback, guardrail halüsinasyon/çelişki testleri (`conftest.py` üzerinden `GEMINI_API_KEY` ve `OPENAI_API_KEY` sıfırlanarak dış API'lerden izole, deterministik çalışır).
- `npm run build` (Next.js 15.1.3): **başarılı**, tip/lint hatası yok.

### 6.2 20 Senaryo × 2-3 Gardırop Otomatik Değerlendirme
Betik: `evaluation/evaluate_scenarios.py` · Tam tablo: `evaluation/evaluation_results.md`  
**Toplam 48 vaka, 48 başarılı: %100 doğruluk; 20/20 senaryo tamamen geçti.**

| # | Senaryo | Gardıroplar | Geçen/Toplam | Sonuç |
|---|---------|-------------|--------------|-------|
| 1 | Ilık yaz (28°C, 8 km/sa) | yazlik, kapsamli_kis | 2/2 | PASS |
| 2 | Sıcak dalgası (32°C, 5 km/sa) | yazlik, ofis | 2/2 | PASS |
| 3 | Ilık bahar (20°C, 10 km/sa) | ofis, yazlik, kapsamli_kis | 3/3 | PASS |
| 4 | Serin sonbahar (14°C, 12 km/sa) | ofis, kapsamli_kis | 2/2 | PASS |
| 5 | Yağmurlu (12°C, %80, 10 km/sa) | ofis, kapsamli_kis, yazlik | 3/3 | PASS |
| 6 | Sağanak (10°C, %90, 18 km/sa) | kapsamli_kis, ofis | 2/2 | PASS |
| 7 | Soğuk kış (5°C, 10 km/sa) | kapsamli_kis, ofis, yazlik | 3/3 | PASS |
| 8 | Çok soğuk (0°C, 15 km/sa) | kapsamli_kis, ruzgar_kumas | 2/2 | PASS |
| 9 | Keşan poyrazı (8°C, 42 km/sa) | kapsamli_kis, ofis, ruzgar_kumas | 3/3 | PASS |
| 10 | Kuvvetli rüzgâr (18°C, 40 km/sa) | kapsamli_kis, ofis, yazlik | 3/3 | PASS |
| 11 | Orta rüzgâr (12°C, 28 km/sa) | kapsamli_kis, ruzgar_kumas | 2/2 | PASS |
| 12 | Ilık rüzgârlı (22°C, 36 km/sa) | yazlik, ofis, kapsamli_kis | 3/3 | PASS |
| 13 | Yağmur + kuvvetli rüzgâr (15°C, 38 km/sa) | kapsamli_kis, ofis | 2/2 | PASS |
| 14 | Nemli sıcak (30°C, %70 nem, 6 km/sa) | yazlik, kapsamli_kis | 2/2 | PASS |
| 15 | Ilık yağmur (18°C, %60, 8 km/sa) | ofis, kapsamli_kis | 2/2 | PASS |
| 16 | Kış kuru soğuk (3°C, 20 km/sa) | kapsamli_kis, ofis, yazlik | 3/3 | PASS |
| 17 | Karlı (0°C, %70, 25 km/sa) | kapsamli_kis, ofis | 2/2 | PASS |
| 18 | Rüzgârlı yağmur (6°C, %75, 30 km/sa) | kapsamli_kis, ruzgar_kumas | 2/2 | PASS |
| 19 | Sıcak ve rüzgârlı (33°C, 35 km/sa) | yazlik, kapsamli_kis | 2/2 | PASS |
| 20 | Ilıman (16°C, 10 km/sa) | ofis, yazlik, kapsamli_kis | 3/3 | PASS |

Bu sonuç, senaryoların ve beklenen parçaların aynı kural tanımından yazarlar tarafından tanımlandığı **kapalı küme** bir doğrulamadır; gerçek kullanıcı algısını ölçmez. Bu nedenle gerçek kullanıcı çalışması ve SUS anketi şablonu `evaluation/user_study_and_sus_template.md` içinde hazırlanmıştır (8-10 katılımcı önerilir).

---

## 7. Literatür ve Kaynakça

Aşağıdaki 16 kaynak, `literatur/` klasöründeki gerçek, tam metin açık erişim PDF'lerle birebir eşleşir (tümü `pypdf` ile doğrulandı; 7–55 sayfa aralığında, bozuk veya 1 sayfalık dosya yoktur). Bilgi tabanındaki MGM, ISO 7730, ISO 11092, WMO gibi kurum/standart atıfları içerik gerekçelendirmesi için korunmuştur; bunların telifli tam metinleri yeniden dağıtılamadığı için klasöre standart PDF'i yerine aynı konuyu işleyen açık erişim akademik çalışmalar konmuştur. Teslim sırasında `literatur/` içinde ReportLab özet PDF'i bulunmadığından (yalnızca README vardı) eski özetler taşınmamış, doğrudan gerçek kaynaklar indirilmiştir; `literatur/_eski_ozetler/` klasörü bu amaçla boş tutulmuştur.

| # | Dosya | Kaynak ve Yıl | Konu |
|---|-------|---------------|------|
| 1 | `01_han2017_fashion_compatibility_arxiv_1707.05691.pdf` | Han, Wu, Jiang & Davis (2017), ACM Multimedia, arXiv:1707.05691 | Moda uyumu, kombin tamamlama (Bi-LSTM + VSE) |
| 2 | `02_pog2019_outfit_generation_arxiv_1905.01866.pdf` | Chen vd. (2019), arXiv:1905.01866 (Alibaba iFashion) | Kişiselleştirilmiş kombin üretimi (POG) |
| 3 | `03_abugabah2020_context_aware_outfit_mdpi.pdf` | Abugabah, Cheng & Wang (2020), *Symmetry* 12(6):873, MDPI | Bağlam duyarlı kombin önerisi |
| 4 | `04_ceur2015_context_aware_mobile_shopping.pdf` | Lamche vd. (2015), CEUR-WS Vol-1405 | Hava/sıcaklık bağlamlı mobil giyim önerisi |
| 5 | `05_haruna2017_context_aware_review_mdpi.pdf` | Haruna vd. (2017), *Applied Sciences* 7(12):1211, MDPI | Bağlam duyarlı öneri sistemleri derlemesi |
| 6 | `06_thermal_comfort_variables_mdpi2022.pdf` | *Sustainability* 14(3):1773 (2022), MDPI | Termal konfor değişkenleri, ISO 7730 / ASHRAE 55 |
| 7 | `07_clothing_thermophysiological_comfort_mdpi2023.pdf` | Islam, Golovin & Dolez (2023), *Textiles* 3(4):24, MDPI | Giysi termofizyolojik konforu, clo yalıtımı |
| 8 | `08_adjusted_wind_chill_bmc2019.pdf` | *BMC Public Health* 19 (2019), DOI:10.1186/s12889-019-7612-5 | Düzeltilmiş rüzgâr soğutma (wind chill) indeksi |
| 9 | `09_utci_comparison_thermal_indices_springer2011.pdf` | Błażejczyk vd. (2012), *Int. J. Biometeorol.*, Springer | UTCI ve rüzgâr soğutma dâhil termal indekslerin karşılaştırması |
| 10 | `10_comfort_woven_fabric_cotton_nylon_springer2022.pdf` | Adamu & ... (2022), *Fashion and Textiles* 9:8, Springer | Pamuk/naylon dokumalarda hava ve su buharı geçirgenliği |
| 11 | `11_lewis2020_rag_arxiv_2005.11401.pdf` | Lewis vd. (2020), NeurIPS, arXiv:2005.11401 | RAG: bilgi yoğun NLP için getirme temelli üretim |
| 12 | `12_gao2024_rag_survey_arxiv_2312.10997.pdf` | Gao vd. (2024), arXiv:2312.10997 | Büyük dil modelleri için RAG derlemesi |
| 13 | `13_manakul2023_selfcheckgpt_arxiv_2303.08896.pdf` | Manakul, Liusie & Gales (2023), EMNLP, arXiv:2303.08896 | Halüsinasyon tespiti (SelfCheckGPT) |
| 14 | `14_min2023_factscore_arxiv_2305.14251.pdf` | Min vd. (2023), arXiv:2305.14251 | Olgusal doğruluk değerlendirmesi (FActScore) |
| 15 | `15_trmteb2025_turkish_embeddings_acl.pdf` | TR-MTEB (2025), Findings of EMNLP 2025, ACL Anthology | Türkçe cümle gömme modelleri ve geri getirme kıyaslaması |
| 16 | `16_openmeteo_api_documentation.pdf` | Open-Meteo (erişim: 23 Aralık 2026), open-meteo.com/en/docs | Resmi Weather Forecast API dokümantasyonu (web sayfası PDF çıktısı) |

### 7.1 Kaynak Doğrulama Notu
- **Han vd. (2017) sayı düzeltmesi:** Önceki özetlerde geçen "%88'in üzerinde doğruluk" iddiası indirilen gerçek PDF'te (Tablo 1) doğrulanmamıştır. Tablo 1'e göre önerilen Bi-LSTM + VSE modeli **FITB doğruluğu %68.6**, **uyumluluk tahmini AUC 0.90** elde eder; rapor ve sunumlarda bu değerler kullanılmalıdır.
- **Kapsam farkı:** Daha önceki kaynak listesindeki kurumsal web sayfaları ve standartlar bu kez yerlerini doğrulanabilir açık erişim akademik PDF'lere ve Open-Meteo resmi dokümantasyonunun PDF çıktısına bırakmıştır. Bilgi tabanı belgelerindeki MGM/ISO/WMO atıfları içerik için geçerliliğini korumaktadır; yalnızca literatür klasöründeki dosyalar bu 16 kaynakla sınırlıdır.
- **Kimlik bilgisi:** Kapakta öğrenci numaraları **Erva Nur Hamide Erol (2526006056)** ve **Ömer Faruk Baskan (2526006041)** olarak doğrulanmıştır.

## 8. Sınırlılıklar

- Değerlendirme, önceden tanımlı 20 senaryo ve 4 örnek gardıropla sınırlıdır; gerçek kullanıcı çeşitliliğini ve öznel tarz tercihlerini tam temsil etmez.
- Hava durumu verisi Open-Meteo'ya bağlıdır; API kesintisinde son kayıtlı veri kullanılır (kullanıcıya `is_cached_fallback` ile bildirilir).
- `wind_resistance` kumaş adına dayalı sezgisel eşlemeyle türetilir; gerçek kumaş testi (hava geçirgenliği ölçümü) değildir.
- Yerel LLM (Ollama `qwen3:4b`) donanıma bağlı gecikme gösterebilir; kapalıysa açıklama kural tabanlı yedeğe düşer.
- ChromaDB arka ucu opsiyoneldir ve varsayılan olarak kapalıdır; varsayılan retriever sözcük tabanlıdır, semantik eşanlamlıları sınırlı yakalar.
- Görsel analiz, API anahtarı tanımlı değilse yalnızca baskın renk ve dosya adı sezgilerine dayanır.
- Geri bildirim "öğrenme"si gerçek ML değil, sabit puan düzeltmeleridir.

---

## 9. Yapay Zekâ Kullanım Beyanı

Proje geliştirme sürecinde kod iskeleti, test taslakları ve dokümantasyon düzenlemeleri için yapay zekâ destekli kodlama asistanından yararlanılmıştır. Üretilen tüm kod, kural tanımları, testler ve rapor içeriği öğrenciler tarafından incelenmiş, çalıştırılmış ve doğrulanmıştır. Uygulamadaki yerel LLM (Ollama `qwen3:4b`) yalnızca kullanıcıya gösterilecek kombin açıklamasını üretir ve cevap kontrol adımından geçer. Akademik dürüstlük ilkesi gereği bu kullanım açıkça beyan edilir.

---

## 10. Görev Dağılımı

| Görev Alanı | Sorumlu |
|-------------|---------|
| Proje kapsamı, gereksinim analizi ve literatür taraması | Erva Nur Hamide Erol, Ömer Faruk Baskan |
| Domain modeli, kural motoru ve rüzgâr-kumaş kuralları | Erva Nur Hamide Erol |
| Backend API, veritabanı, zamanlayıcı ve güvenlik | Ömer Faruk Baskan |
| RAG bilgi tabanı, Ollama entegrasyonu ve cevap kontrol | Erva Nur Hamide Erol, Ömer Faruk Baskan |
| Frontend (Next.js) ve PWA | Ömer Faruk Baskan |
| Testler ve 20 senaryoluk otomatik değerlendirme | Erva Nur Hamide Erol |
| Kullanıcı çalışması / SUS uygulaması | Erva Nur Hamide Erol, Ömer Faruk Baskan |
| Rapor yazımı ve sunum | Erva Nur Hamide Erol, Ömer Faruk Baskan |
