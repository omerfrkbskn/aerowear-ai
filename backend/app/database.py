from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import get_settings

settings = get_settings()

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_schema_migrations(target_engine=None) -> None:
    """Mevcut veritabanındaki kullanıcı verilerini silmeden yeni sütunları güvenle ekler."""
    eng = target_engine or engine
    inspector = inspect(eng)
    if not inspector.has_table("users"):
        return

    existing_cols = {col["name"] for col in inspector.get_columns("users")}
    with eng.begin() as conn:
        if "district" not in existing_cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN district VARCHAR(120) NOT NULL DEFAULT 'Kadıköy'"))
        if "is_guest" not in existing_cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN is_guest BOOLEAN NOT NULL DEFAULT 0"))

    if inspector.has_table("clothing_items"):
        item_cols = {col["name"] for col in inspector.get_columns("clothing_items")}
        with eng.begin() as conn:
            if "wind_resistance" not in item_cols:
                conn.execute(text("ALTER TABLE clothing_items ADD COLUMN wind_resistance VARCHAR(16)"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
