# Aerowear AI
**Yapay Zekâ Destekli Akıllı Gardırop ve Günlük Kombin Asistanı**  
> *"Hava nasıl olursa olsun, tarzın hazır."*

Aerowear AI, kullanıcıların kendi dijital gardıroplarını oluşturabildiği, Open-Meteo üzerinden alınan günlük ve saatlik hava tahminlerine göre kişiselleştirilmiş kombinler üreten tam yığın (Full-Stack) bir web ve PWA uygulamasıdır. Kombin kararları kural tabanlı bir motorla verilir; açıklamalar hafif bir RAG (bilgi getirme) + yerel LLM (Ollama `qwen3:4b`) + cevap kontrol (guardrail) hattı ile zenginleştirilir.

---

## Mimari ve Klasör Yapısı

```text
.
├── backend/
│   ├── app/
│   │   ├── domain/          # Nesne yönelimli kıyafet sınıfları + rüzgâr geçirmezlik türetimi
│   │   ├── models/          # SQLAlchemy ORM tabloları (wind_resistance sütunu dahil)
│   │   ├── schemas/         # Pydantic V2 şemaları
│   │   ├── services/        # Auth, WeatherService, OutfitGenerator, NotificationService, DailyScheduler
│   │   ├── routers/         # FastAPI REST API uç noktaları
│   │   ├── rag/             # HybridRetriever (BM25+TF-IDF / opsiyonel ChromaDB), Ollama, guardrail
│   │   ├── config.py        # Ortam değişkenleri (SECRET_KEY zorunlu)
│   │   ├── database.py      # SQLAlchemy motoru + güvenli sütun geçişleri
│   │   └── main.py          # FastAPI uygulaması ve APScheduler yaşam döngüsü
│   ├── knowledge_base/      # 18 kaynaklı Türkçe RAG belgesi (.md)
│   ├── tests/
│   │   ├── test_aerowear.py # Çekirdek 9 senaryo + misafir/görsel analiz testleri
│   │   └── test_wind_rag.py # Rüzgâr-kumaş, Keşan poyrazı ve RAG/guardrail testleri
│   ├── conftest.py          # Test ortamı değişkenleri
│   ├── init_db.py           # Veritabanı tablolarını oluşturma betiği
│   └── requirements.txt
├── frontend/                # Next.js 15 + TypeScript + Tailwind CSS (PWA)
├── evaluation/
│   ├── evaluate_scenarios.py          # 20 hava senaryosu x 2-3 gardırop otomatik değerlendirme
│   ├── evaluation_results.md          # Üretilen sonuç tablosu
│   ├── user_study_and_sus_template.md # Kullanıcı çalışması + SUS anket şablonu
│   └── analyze_sus.py                 # SUS puanlama betiği
├── literatur/               # Literatür taraması: 16 adet açık erişim tam metin PDF
├── FINAL_REPORT.md          # Akademik final raporu
├── .env.example             # Örnek çevre değişkenleri
└── README.md
```

---

## Kurulum ve Çalıştırma

> **Hızlı Kurulum (Windows):** `Kurulum.bat` tüm bağımlılıkları kurar, ardından `Başlat.bat` uygulamayı çalıştırır.

### 1. Ortam Değişkenleri (SECRET_KEY zorunlu)
Kök dizindeki `.env.example` dosyasını `backend/.env` olarak kopyalayın. **`SECRET_KEY` tanımlı değilse uygulama açıklayıcı bir hata vererek başlamayı reddeder.** Güvenli bir anahtar üretmek için:

```powershell
py -c "import secrets; print(secrets.token_urlsafe(48))"
```

Çıkan değeri `backend/.env` içindeki `SECRET_KEY=` satırına yazın. Varsayılan geliştirme veritabanı SQLite'tır (`sqlite:///./aerowear.db`); prodüksiyon için `DATABASE_URL` değerini PostgreSQL bağlantı dizesine çevirebilirsiniz.

### 2. Backend Kurulumu (Python / FastAPI)
```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe init_db.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API dokümantasyonu: `http://localhost:8000/docs`

### 3. Frontend Kurulumu (Next.js / TypeScript / Tailwind CSS)
Yeni bir terminal açın:
```powershell
cd frontend
npm install
npm run dev
```
Uygulama adresi: `http://localhost:3000`

### 4. RAG Bilgi Tabanı ve Yerel LLM (Ollama)
- Bilgi tabanı `backend/knowledge_base/` altında **18 kısa, kaynaklı Türkçe `.md` belgesidir** (MGM Bofor ölçeği, poyraz/lodos, wind chill, ISO 7730, membran/yün/softshell/pamuk/keten/polyester/deri, şemsiye güvenliği vb.).
- Retriever **varsayılan olarak saf Python BM25 + TF-IDF hibrit** çalışır; ek paket veya internet gerekmez. `chromadb` kuruluysa ve `.env` içinde `RAG_USE_CHROMA=true` ise ChromaDB koleksiyonu kullanılır, erişilemezse otomatik olarak BM25/TF-IDF'e düşer.
- Yerel LLM için [Ollama](https://ollama.com) kurun, ardından:
  ```powershell
  ollama pull qwen3:4b
  ollama serve
  ```
- İlgili `.env` değişkenleri: `OLLAMA_ENABLED=true`, `OLLAMA_BASE_URL=http://localhost:11434`, `OLLAMA_MODEL=qwen3:4b`, `OLLAMA_TIMEOUT_SECONDS=20`.
- Ollama kapalıysa veya model yoksa sistem çökmez; getirilen RAG belgelerine doğrudan atıf yapan kural tabanlı yedek açıklama üretilir.
- **Cevap Kontrol (Guardrail):** LLM çıktısında kombinde olmayan kıyafet adı, rüzgâr > 35 km/sa iken şemsiye önerisi veya rüzgâr kesici zorunluluğuyla çelişki varsa açıklama güvenli yedek metne döndürülür.

---

## Rüzgâr-Kumaş Kuralları (Özet)
- Her kıyafette `wind_resistance` alanı vardır: `none`, `low`, `medium`, `high`. Boş bırakılırsa `fabric` ve `subcategory` bilgisinden otomatik türetilir (membran/gore-tex/softshell/deri/yoğun dokuma yün/kaşe → `high`; kalın pamuk/kot/gabardin/polyester/yün → `medium`; ince pamuk/keten/viskon/triko → `low`).
- **Şemsiye engeli:** Rüzgâr > 35 km/sa olduğunda şemsiye kesinlikle önerilmez ve gerekçede ters dönme/güvenlik riski belirtilir.
- **Zorunlu rüzgâr kesici:** Hissedilen sıcaklık < 5°C ve rüzgâr ≥ 25 km/sa **veya** rüzgâr ≥ 35 km/sa ve hissedilen sıcaklık < 15°C (Keşan poyrazı 8°C + 42 km/sa) olduğunda `high` rüzgâr geçirmez dış katman zorunludur. Gardıropta yoksa kombin uydurulmaz; eksik parça açıkça bildirilir.

---

## Testleri Çalıştırma

Backend testleri çekirdek senaryoları (22°C ılık hava, 5°C soğuk hava, %80 yağmur, eksik gardırop, alternatif kombin, zamanlayıcı & bildirim, hava durumu API fallback, yeni kıyafet ve geri bildirim güncellemesi), Keşan poyrazı senaryosunu, rüzgâr-kumaş kurallarını, RAG retriever'ı ve guardrail'i doğrular:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Tek dosya çalıştırmak için: `.\.venv\Scripts\python.exe -m pytest -v tests\test_aerowear.py` veya `tests\test_wind_rag.py`.

Frontend üretim derlemesi kontrolü:
```powershell
cd frontend
npm run build
```

## Otomatik Değerlendirme ve SUS

20 hava senaryosu × 2-3 örnek gardırobun doğruluk tablosu:
```powershell
.\.venv\Scripts\python.exe evaluation\evaluate_scenarios.py
```
Çıktı: `evaluation/evaluation_results.md`

SUS analizi (şablon: `evaluation/user_study_and_sus_template.md`):
```powershell
.\.venv\Scripts\python.exe evaluation\analyze_sus.py evaluation\sus_responses.csv
```

---

## Literatür Taraması

Projenin moda uyumu, bağlam duyarlı öneri, termal konfor/rüzgâr soğutma, kumaş geçirgenliği, RAG ve halüsinasyon kontrolü alanlarındaki akademik dayanaklarını oluşturan **16 adet açık erişim tam metin PDF** (ve Open-Meteo dokümantasyonu) doğrudan bu repodaki `literatur/` klasörüne eklenmiştir. Kaynakların tam listesi ve doğrulama notları `FINAL_REPORT.md` (Bölüm 7) içinde yer almaktadır.
