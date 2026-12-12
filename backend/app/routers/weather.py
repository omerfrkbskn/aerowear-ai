from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import CitySearchResult, WeatherSummaryOut
from app.services.auth_service import get_current_user
from app.services.weather_service import WeatherService

router = APIRouter(prefix="/api/weather", tags=["Hava Durumu"])
weather_service = WeatherService()


@router.get("/current", response_model=WeatherSummaryOut)
async def get_current_weather(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return await weather_service.get_weather_for_user(db, current_user)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )


@router.get("/search-city", response_model=List[CitySearchResult])
async def search_city(q: str = Query(..., min_length=2)):
    return await weather_service.search_city(q)


@router.get("/resolve-location", response_model=CitySearchResult)
async def resolve_location(
    city: str = Query(..., min_length=2),
    district: str = Query("", min_length=0),
):
    return await weather_service.resolve_location(city=city, district=district or None)
