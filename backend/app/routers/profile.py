from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserPreference
from app.schemas import UserOut, UserPreferenceUpdate, UserProfileUpdate
from app.services.auth_service import get_current_user
from app.services.image_service import save_uploaded_image
from app.services.weather_service import WeatherService

router = APIRouter(prefix="/api/profile", tags=["Profil ve Tercihler"])
weather_service = WeatherService()


@router.put("", response_model=UserOut)
async def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    location_changed = ("city" in data or "district" in data) and (
        "latitude" not in data and "longitude" not in data
    )
    for field, value in data.items():
        setattr(current_user, field, value)

    if location_changed:
        resolved = await weather_service.resolve_location(
            city=current_user.city,
            district=current_user.district,
        )
        current_user.latitude = resolved.latitude
        current_user.longitude = resolved.longitude
        current_user.timezone = resolved.timezone

    db.commit()
    db.refresh(current_user)
    return current_user


@router.put("/preferences", response_model=UserOut)
def update_preferences(
    payload: UserPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = current_user.preferences
    if not pref:
        pref = UserPreference(user_id=current_user.id)
        db.add(pref)

    pref.preferred_style = payload.preferred_style
    pref.temperature_sensitivity = payload.temperature_sensitivity
    pref.occasion = payload.occasion
    pref.preferences = payload.preferences

    if payload.notification_time is not None:
        current_user.notification_time = payload.notification_time
    if payload.notification_enabled is not None:
        current_user.notification_enabled = payload.notification_enabled
    if payload.onboarding_completed is not None:
        current_user.onboarding_completed = payload.onboarding_completed
    else:
        current_user.onboarding_completed = True

    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/avatar", response_model=UserOut)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    url = await save_uploaded_image(file, subfolder="avatars")
    current_user.avatar_url = url
    db.commit()
    db.refresh(current_user)
    return current_user
