from functools import lru_cache
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Aerowear AI"
    APP_ENV: str = "development"
    # SECRET_KEY koda gömülü DEĞİLDİR; ortam değişkeni veya .env dosyasından zorunlu okunur.
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 gün

    DATABASE_URL: str = "sqlite:///./aerowear.db"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 8

    OPEN_METEO_FORECAST_URL: str = "https://api.open-meteo.com/v1/forecast"
    OPEN_METEO_GEOCODING_URL: str = "https://geocoding-api.open-meteo.com/v1/search"

    SCHEDULER_ENABLED: bool = True
    SCHEDULER_CHECK_INTERVAL_SECONDS: int = 60

    VAPID_PUBLIC_KEY: str = ""
    VAPID_PRIVATE_KEY: str = ""
    VAPID_CLAIMS_EMAIL: str = "mailto:destek@aerowear.ai"

    # Yerel LLM (Ollama) - opsiyonel; erişilemezse kural tabanlı RAG yedeği devreye girer
    OLLAMA_ENABLED: bool = True
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3:4b"
    OLLAMA_TIMEOUT_SECONDS: float = 20.0

    # Opsiyonel Yapay Zekâ Görsel Analiz API Anahtarları
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    RESEND_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("SECRET_KEY")
    @classmethod
    def secret_key_must_be_set(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError(
                "SECRET_KEY ortam değişkeni tanımlı değil. Uygulamayı başlatmadan önce "
                "backend/.env dosyasına güvenli, en az 32 karakterlik bir SECRET_KEY ekleyin "
                "(örnek: .env.example dosyasına bakın)."
            )
        if len(cleaned) < 16:
            raise ValueError("SECRET_KEY en az 16 karakter olmalıdır.")
        return cleaned

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
