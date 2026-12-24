from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.domain.clothing import derive_wind_resistance, normalize_wind_resistance


# --- Auth & User ---
class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    city: str = "İstanbul"
    district: str = "Kadıköy"
    latitude: float = 40.9903
    longitude: float = 29.0295
    timezone: str = "Europe/Istanbul"


class GuestUpgradeRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6, max_length=128)


class UserPreferenceBase(BaseModel):
    preferred_style: str = "günlük"  # sportif, günlük, klasik, sokak_stili, minimalist, şık, karışık
    temperature_sensitivity: str = "normal"  # cabuk_usurum, normal, cabuk_terlerim
    occasion: str = "günlük_yaşam"  # günlük_yaşam, okul, iş, özel_etkinlik, hepsi
    preferences: Dict[str, Any] = Field(default_factory=dict)


class UserPreferenceUpdate(UserPreferenceBase):
    notification_time: Optional[str] = None
    notification_enabled: Optional[bool] = None
    onboarding_completed: Optional[bool] = None


class UserPreferenceOut(UserPreferenceBase):
    id: int
    user_id: int

    model_config = ConfigDict(from_attributes=True)


class UserProfileUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    city: Optional[str] = None
    district: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_permission: Optional[bool] = None
    timezone: Optional[str] = None
    notification_time: Optional[str] = None
    notification_enabled: Optional[bool] = None
    onboarding_completed: Optional[bool] = None


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    avatar_url: Optional[str] = None
    city: str
    district: str = "Kadıköy"
    latitude: float
    longitude: float
    location_permission: bool
    timezone: str
    notification_time: str
    notification_enabled: bool
    onboarding_completed: bool
    is_guest: bool = False
    created_at: datetime
    preferences: Optional[UserPreferenceOut] = None

    model_config = ConfigDict(from_attributes=True)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Clothing / Wardrobe ---
class ClothingItemBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    category: str  # ust_giyim, alt_giyim, dis_giyim, ayakkabi, aksesuar
    subcategory: str
    color: str
    season: str = "tüm_mevsimler"
    fabric: str = "pamuk"
    thickness: str = "orta"  # ince, orta, kalın
    warmth_level: int = Field(3, ge=1, le=5)
    rain_resistant: bool = False
    # none / low / medium / high; boş bırakılırsa kumaş türünden otomatik türetilir.
    wind_resistance: Optional[str] = None
    style: str = "günlük"
    image_url: Optional[str] = None
    favorite: bool = False
    active: bool = True

    @model_validator(mode="after")
    def fill_wind_resistance(self):
        normalized = normalize_wind_resistance(self.wind_resistance)
        self.wind_resistance = normalized or derive_wind_resistance(
            self.fabric, self.subcategory, self.rain_resistant
        )
        return self


class ClothingItemCreate(ClothingItemBase):
    pass


class ClothingItemUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=150)
    category: Optional[str] = None
    subcategory: Optional[str] = None
    color: Optional[str] = None
    season: Optional[str] = None
    fabric: Optional[str] = None
    thickness: Optional[str] = None
    warmth_level: Optional[int] = Field(None, ge=1, le=5)
    rain_resistant: Optional[bool] = None
    wind_resistance: Optional[str] = None
    style: Optional[str] = None
    image_url: Optional[str] = None
    favorite: Optional[bool] = None
    active: Optional[bool] = None


class ClothingItemOut(ClothingItemBase):
    id: int
    user_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ImageAnalysisOut(BaseModel):
    image_url: str
    name: str
    category: str
    subcategory: str
    color: str
    season: str
    fabric: str
    thickness: str
    warmth_level: int
    rain_resistant: bool
    wind_resistance: str = "low"
    style: str
    confidence: str
    analysis_source: str = "local"
    # Geriye dönük uyumluluk alanları
    detected_color: str
    suggested_category: str
    suggested_subcategory: str
    suggested_name: str


# --- Weather ---
class HourlyForecastItem(BaseModel):
    time: str
    hour: str
    temperature: float
    feels_like: float
    precipitation_probability: float
    precipitation: float
    wind_speed: float
    humidity: float
    weather_code: int
    condition_label: str


class WeatherSummaryOut(BaseModel):
    city: str
    date: str
    temperature: float
    feels_like: float
    temp_min: float
    temp_max: float
    humidity: float
    wind_speed: float
    precipitation_probability: float
    precipitation: float
    weather_code: int
    condition_label: str
    sunrise: str
    sunset: str
    hourly: List[HourlyForecastItem] = Field(default_factory=list)
    morning_temp: float
    noon_temp: float
    evening_temp: float
    is_cached_fallback: bool = False
    fallback_notice: Optional[str] = None
    day_advice: str = ""


class CitySearchResult(BaseModel):
    name: str
    country: str = ""
    admin1: str = ""
    latitude: float
    longitude: float
    timezone: str = "Europe/Istanbul"


# --- Outfits ---
class OutfitItemOut(BaseModel):
    id: int
    role: str
    clothing_item: ClothingItemOut

    model_config = ConfigDict(from_attributes=True)


class OutfitFeedbackCreate(BaseModel):
    rating: str  # cok_begendim, uygundu, kismen_uygundu, begenmedim, havaya_uygun_degildi
    feedback: str = ""


class OutfitFeedbackOut(BaseModel):
    id: int
    user_id: int
    outfit_id: int
    rating: str
    feedback: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OutfitOut(BaseModel):
    id: int
    user_id: int
    date: str
    weather_data: Dict[str, Any]
    outfit_score: float
    explanation: str
    hourly_advice: str
    favorite: bool
    is_alternative: bool
    source: str
    created_at: datetime
    items: List[OutfitItemOut] = Field(default_factory=list)
    feedbacks: List[OutfitFeedbackOut] = Field(default_factory=list)
    missing_categories: List[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class OutfitGenerateRequest(BaseModel):
    occasion: Optional[str] = None
    force_new: bool = False


class OutfitGenerationOut(BaseModel):
    outfit: Optional[OutfitOut] = None
    missing_categories: List[str] = Field(default_factory=list)
    message: str = ""


# --- Notifications ---
class NotificationOut(BaseModel):
    id: int
    title: str
    message: str
    outfit_id: Optional[int] = None
    is_read: bool
    channel: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PushSubscriptionCreate(BaseModel):
    endpoint: str
    p256dh: str = ""
    auth: str = ""
