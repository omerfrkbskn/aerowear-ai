from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    avatar_url = Column(String(500), nullable=True)
    city = Column(String(120), default="İstanbul", nullable=False)
    district = Column(String(120), default="Kadıköy", nullable=False)
    latitude = Column(Float, default=40.9903, nullable=False)
    longitude = Column(Float, default=29.0295, nullable=False)
    location_permission = Column(Boolean, default=False, nullable=False)
    timezone = Column(String(64), default="Europe/Istanbul", nullable=False)
    notification_time = Column(String(5), default="07:00", nullable=False)  # HH:MM
    notification_enabled = Column(Boolean, default=True, nullable=False)
    onboarding_completed = Column(Boolean, default=False, nullable=False)
    is_guest = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    clothing_items = relationship("ClothingItem", back_populates="user", cascade="all, delete-orphan")
    outfits = relationship("Outfit", back_populates="user", cascade="all, delete-orphan")
    feedbacks = relationship("OutfitFeedback", back_populates="user", cascade="all, delete-orphan")
    weather_records = relationship("WeatherRecord", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    push_subscriptions = relationship("PushSubscription", back_populates="user", cascade="all, delete-orphan")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    preferred_style = Column(String(64), default="günlük", nullable=False)
    temperature_sensitivity = Column(String(64), default="normal", nullable=False)  # cabuk_usurum, normal, cabuk_terlerim
    occasion = Column(String(64), default="günlük_yaşam", nullable=False)
    preferences = Column(JSON, default=dict, nullable=False)

    user = relationship("User", back_populates="preferences")


class ClothingItem(Base):
    __tablename__ = "clothing_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name = Column(String(150), nullable=False)
    category = Column(String(64), index=True, nullable=False)  # ust_giyim, alt_giyim, dis_giyim, ayakkabi, aksesuar
    subcategory = Column(String(64), nullable=False)  # tişört, jean, mont, spor ayakkabı, vb.
    color = Column(String(64), index=True, nullable=False)
    season = Column(String(64), default="tüm_mevsimler", nullable=False)
    fabric = Column(String(64), default="pamuk", nullable=False)
    thickness = Column(String(32), default="orta", nullable=False)  # ince, orta, kalın
    warmth_level = Column(Integer, default=3, nullable=False)  # 1-5
    rain_resistant = Column(Boolean, default=False, nullable=False)
    wind_resistance = Column(String(16), nullable=True)  # none, low, medium, high (boşsa kumaştan türetilir)
    style = Column(String(64), default="günlük", nullable=False)
    image_url = Column(String(500), nullable=True)
    favorite = Column(Boolean, default=False, nullable=False)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="clothing_items")
    outfit_items = relationship("OutfitItem", back_populates="clothing_item", cascade="all, delete-orphan")


class Outfit(Base):
    __tablename__ = "outfits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    date = Column(String(10), index=True, nullable=False)  # YYYY-MM-DD
    weather_data = Column(JSON, default=dict, nullable=False)
    outfit_score = Column(Float, default=0.0, nullable=False)
    explanation = Column(Text, nullable=False)
    hourly_advice = Column(Text, default="", nullable=False)
    favorite = Column(Boolean, default=False, nullable=False)
    is_alternative = Column(Boolean, default=False, nullable=False)
    source = Column(String(32), default="manual", nullable=False)  # auto, manual, alternative, reused
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="outfits")
    items = relationship("OutfitItem", back_populates="outfit", cascade="all, delete-orphan")
    feedbacks = relationship("OutfitFeedback", back_populates="outfit", cascade="all, delete-orphan")


class OutfitItem(Base):
    __tablename__ = "outfit_items"

    id = Column(Integer, primary_key=True, index=True)
    outfit_id = Column(Integer, ForeignKey("outfits.id", ondelete="CASCADE"), index=True, nullable=False)
    clothing_item_id = Column(Integer, ForeignKey("clothing_items.id", ondelete="CASCADE"), index=True, nullable=False)
    role = Column(String(32), nullable=False)  # ust_giyim, alt_giyim, dis_giyim, ayakkabi, aksesuar

    outfit = relationship("Outfit", back_populates="items")
    clothing_item = relationship("ClothingItem", back_populates="outfit_items")


class OutfitFeedback(Base):
    __tablename__ = "outfit_feedback"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    outfit_id = Column(Integer, ForeignKey("outfits.id", ondelete="CASCADE"), index=True, nullable=False)
    rating = Column(String(48), nullable=False)  # cok_begendim, uygundu, kismen_uygundu, begenmedim, havaya_uygun_degildi
    feedback = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="feedbacks")
    outfit = relationship("Outfit", back_populates="feedbacks")


class WeatherRecord(Base):
    __tablename__ = "weather_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    city = Column(String(120), default="İstanbul", nullable=False)
    temperature = Column(Float, nullable=False)
    feels_like = Column(Float, nullable=False)
    temp_min = Column(Float, default=0.0, nullable=False)
    temp_max = Column(Float, default=0.0, nullable=False)
    humidity = Column(Float, default=50.0, nullable=False)
    wind_speed = Column(Float, default=0.0, nullable=False)
    precipitation_probability = Column(Float, default=0.0, nullable=False)
    precipitation = Column(Float, default=0.0, nullable=False)
    weather_code = Column(Integer, default=0, nullable=False)
    sunrise = Column(String(32), default="", nullable=False)
    sunset = Column(String(32), default="", nullable=False)
    hourly_data = Column(JSON, default=list, nullable=False)
    forecast_date = Column(String(10), index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="weather_records")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    outfit_id = Column(Integer, ForeignKey("outfits.id", ondelete="SET NULL"), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    channel = Column(String(32), default="in_app", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class PushSubscription(Base):
    __tablename__ = "push_subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    endpoint = Column(Text, nullable=False)
    p256dh = Column(String(255), default="", nullable=False)
    auth = Column(String(255), default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="push_subscriptions")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token = Column(String(128), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
