"""Test ortamı: SECRET_KEY zorunluluğunu ve Ollama'nın testte devre dışı kalmasını sağlar."""
import os

# app.config SECRET_KEY'i ortam değişkeninden zorunlu okur; testler için güvenli bir değer ver.
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-only-0123456789abcdef")
os.environ.setdefault("OLLAMA_ENABLED", "false")
os.environ.setdefault("SCHEDULER_ENABLED", "false")

# Dış görsel analiz API'lerini testlerde kapat: .env dosyasında anahtar olsa bile
# testler ağa çıkmaz ve deterministik olarak yerel dosya adı/rengi sezgisini kullanır.
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
