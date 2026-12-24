"""Veritabanı tablolarını oluşturan ve güvenli şema geçişlerini yapan başlangıç betiği."""
from app.database import Base, engine, ensure_schema_migrations
import app.models  # noqa: F401


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_schema_migrations(engine)
    print("Aerowear AI veritabanı tabloları ve sütun geçişleri başarıyla tamamlandı.")


if __name__ == "__main__":
    init_db()
