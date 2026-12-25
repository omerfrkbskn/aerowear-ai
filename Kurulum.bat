@echo off
echo === Aerowear AI Kurulumu Baslatiliyor ===
echo.
echo 1. Backend sanal ortami ve paketler kuruluyor...
cd backend
py -m venv .venv
call .venv\Scripts\activate.bat
pip install -r requirements.txt
if not exist .env copy ..\.env.example .env
python -c "import secrets, pathlib; p = pathlib.Path('.env'); lines = p.read_text(encoding='utf-8').splitlines(); has_key = any(l.startswith('SECRET_KEY=') and len(l.split('=',1)[1].strip()) >= 16 for l in lines); new_lines = [('SECRET_KEY=' + secrets.token_urlsafe(48) if l.startswith('SECRET_KEY=') and not l.split('=',1)[1].strip() else l) for l in lines]; (new_lines.append('SECRET_KEY=' + secrets.token_urlsafe(48)) if not any(l.startswith('SECRET_KEY=') for l in new_lines) else None); p.write_text('\n'.join(new_lines) + '\n', encoding='utf-8') if not has_key else None"
python init_db.py
cd ..

echo.
echo 2. Frontend paketleri yukleniyor...
cd frontend
call npm install
cd ..

echo.
echo === Kurulum tamamlandi! Artik Baslat.bat ile uygulamayi acabilirsiniz. ===
pause