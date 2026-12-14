# Aerowear AI
**Yapay Zekâ Destekli Akıllı Gardırop ve Günlük Kombin Asistanı**  
> *"Hava nasıl olursa olsun, tarzın hazır."*

Aerowear AI, kullanıcıların kendi dijital gardıroplarını oluşturabildiği, Open-Meteo üzerinden alınan günlük ve saatlik hava tahminlerine göre otomatik kişiselleştirilmiş kombinler üreten tam yığın (Full-Stack) bir web ve PWA uygulamasıdır.

---

## Mimari ve Klasör Yapısı

```text
uygulama/
├── backend/
│   ├── app/
│   │   ├── domain/          # Nesne yönelimli kıyafet sınıfları (BaseClothing, Wardrobe, kalıtım)
│   │   ├── models/          # SQLAlchemy ORM tabloları
│   │   ├── schemas/         # Pydantic veri doğrulama şemaları
│   │   ├── services/        # Auth, WeatherService, OutfitGenerator, NotificationService, DailyScheduler
│   │   ├── routers/         # FastAPI REST API uç noktaları
│   │   ├── config.py        # Ortam değişkenleri yönetimi
│   │   ├── database.py      # SQLAlchemy motoru (SQLite / PostgreSQL)
│   │   └── main.py          # FastAPI uygulaması ve APScheduler yaşam döngüsü
│   ├── tests/               # 9 senaryoyu kapsayan pytest testleri
│   ├── init_db.py           # Veritabanı tablolarını oluşturma betiği
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── public/              # PWA manifest.json ve Service Worker (sw.js)
│   ├── src/
│   │   ├── app/             # Next.js App Router sayfaları
│   │   ├── components/      # Ana Sayfa, Gardırop, Kombin Geçmişi, Hava Durumu, Profil
│   │   ├── context/         # AuthContext
│   │   ├── lib/             # API istemcisi ve sabitler
│   │   └── types/           # TypeScript arayüzleri
│   └── package.json
├── .env.example             # Örnek çevre değişkenleri
└── README.md
```

---

## Kurulum ve Çalıştırma

> **Hızlı Kurulum (Windows):** Projeyi indirdikten sonra tek tıkla tüm bağımlılıkları ve veritabanını otomatik kurmak için ana dizindeki `Kurulum.bat` dosyasına çift tıklayabilir, ardından `Başlat.bat` ile uygulamayı çalıştırabilirsiniz.

### 1. Ortam Değişkenleri
Kök dizindeki `.env.example` dosyasını inceleyerek `backend/.env` dosyasını kendi ortamınıza göre düzenleyebilirsiniz. Varsayılan geliştirme veritabanı SQLite (`sqlite:///./aerowear.db`) olarak ayarlıdır; prodüksiyon için `DATABASE_URL` değerini PostgreSQL bağlantı dizesine çevirebilirsiniz.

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

---

## Testleri Çalıştırma

Backend testleri bölüm 16'daki tüm senaryoları (22°C ılık hava, 5°C soğuk hava, %80 yağmur, eksik gardırop, alternatif kombin, zamanlayıcı & bildirim, hava durumu API fallback, yeni kıyafet ve geri bildirim öğrenmesi) doğrular:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v tests\test_aerowear.py
```

Frontend üretim derlemesi kontrolü:
```powershell
cd frontend
npm run build
```
