@echo off
echo === Aerowear AI Kurulumu Baslatiliyor ===
echo.
echo 1. Backend sanal ortami ve paketler kuruluyor...
cd backend
py -m venv .venv
call .venv\Scripts\activate.bat
pip install -r requirements.txt
python init_db.py
if not exist .env copy ..\.env.example .env
cd ..

echo.
echo 2. Frontend paketleri yukleniyor...
cd frontend
call npm install
cd ..

echo.
echo === Kurulum tamamlandi! Artik Baslat.bat ile uygulamayi acabilirsiniz. ===
pause