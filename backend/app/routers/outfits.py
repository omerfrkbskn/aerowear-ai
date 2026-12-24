from datetime import datetime
from typing import List, Optional, Set, Tuple
from fastapi import APIRouter, Depends, HTTPException, Query, status
import pytz
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Outfit, OutfitFeedback, OutfitItem, User
from app.schemas import (
    OutfitFeedbackCreate,
    OutfitFeedbackOut,
    OutfitGenerationOut,
    OutfitOut,
)
from app.services.auth_service import get_current_user
from app.rag.service import rag_service
from app.services.outfit_engine import OutfitGenerator
from app.services.weather_service import WeatherService

router = APIRouter(prefix="/api/outfits", tags=["Kombin Motoru ve Geçmiş"])
weather_service = WeatherService()
outfit_engine = OutfitGenerator()


def _today_str(user: User) -> str:
    try:
        tz = pytz.timezone(user.timezone or "Europe/Istanbul")
    except Exception:
        tz = pytz.timezone("Europe/Istanbul")
    return datetime.now(tz).strftime("%Y-%m-%d")


async def _enrich_outfit_with_rag(outfit: Outfit, weather) -> Outfit:
    """Kombin açıklamasını RAG + yerel LLM + cevap kontrol hattı ile zenginleştirir.

    Herhangi bir hata olursa mevcut kural tabanlı açıklama korunur; uç nokta çökmez.
    """
    try:
        outfit_items = [
            {
                "name": oi.clothing_item.name,
                "category": oi.clothing_item.category,
                "subcategory": oi.clothing_item.subcategory,
                "fabric": oi.clothing_item.fabric,
                "wind_resistance": oi.clothing_item.wind_resistance or "low",
                "warmth_level": oi.clothing_item.warmth_level,
            }
            for oi in outfit.items
            if oi.clothing_item is not None
        ]
        weather_dict = weather.model_dump() if hasattr(weather, "model_dump") else dict(weather or {})
        result = await rag_service.enrich_explanation(
            outfit_items=outfit_items,
            weather=weather_dict,
            base_explanation=outfit.explanation,
            top_k=3,
        )
        explanation = result.get("explanation") or outfit.explanation
        sources = result.get("sources") or []
        if sources and "Kaynak" not in explanation:
            explanation = explanation + " Kaynaklar: " + "; ".join(sources)
        outfit.explanation = explanation
    except Exception:
        pass
    return outfit


@router.get("/today", response_model=OutfitGenerationOut)
async def get_today_outfit(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    today = _today_str(current_user)
    existing = (
        db.query(Outfit)
        .filter(Outfit.user_id == current_user.id, Outfit.date == today)
        .order_by(Outfit.created_at.desc())
        .first()
    )
    if existing:
        return OutfitGenerationOut(outfit=existing, missing_categories=[], message="Günün kombini hazır.")

    try:
        weather = await weather_service.get_weather_for_user(db, current_user)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))

    outfit, missing = outfit_engine.generate_outfit_for_user(
        db=db,
        user=current_user,
        weather=weather,
        source="manual",
        is_alternative=False,
    )
    if not outfit:
        missing_txt = ", ".join(missing) if missing else "uygun kıyafet"
        return OutfitGenerationOut(
            outfit=None,
            missing_categories=missing,
            message=f"Gardırobunda bugünkü hava koşullarına uygun {missing_txt} bulunamadı. Lütfen gardırobuna kıyafet ekle.",
        )

    outfit = await _enrich_outfit_with_rag(outfit, weather)
    db.add(outfit)
    db.commit()
    db.refresh(outfit)

    return OutfitGenerationOut(
        outfit=outfit,
        missing_categories=missing,
        message="Günün kombini oluşturuldu.",
    )


@router.post("/alternative", response_model=OutfitGenerationOut)
async def generate_alternative_outfit(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mevcut kombini koruyarak yeni bir alternatif kombin oluşturur."""
    today = _today_str(current_user)
    today_outfits = (
        db.query(Outfit)
        .filter(Outfit.user_id == current_user.id, Outfit.date == today)
        .all()
    )
    exclude_keys: Set[Tuple[int, ...]] = set()
    for o in today_outfits:
        ids = tuple(sorted(oi.clothing_item_id for oi in o.items))
        if ids:
            exclude_keys.add(ids)

    try:
        weather = await weather_service.get_weather_for_user(db, current_user)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))

    outfit, missing = outfit_engine.generate_outfit_for_user(
        db=db,
        user=current_user,
        weather=weather,
        exclude_combo_keys=exclude_keys,
        source="alternative",
        is_alternative=True,
    )
    if not outfit:
        missing_txt = ", ".join(missing) if missing else "uygun kıyafet"
        return OutfitGenerationOut(
            outfit=None,
            missing_categories=missing,
            message=f"Alternatif kombin için gardırobunda yeterli {missing_txt} bulunamadı.",
        )
    outfit = await _enrich_outfit_with_rag(outfit, weather)
    db.add(outfit)
    db.commit()
    db.refresh(outfit)

    return OutfitGenerationOut(
        outfit=outfit,
        missing_categories=missing,
        message="Yeni alternatif kombin hazırlandı.",
    )


@router.get("/history", response_model=List[OutfitOut])
def get_outfit_history(
    favorite_only: bool = Query(False),
    date: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Outfit).filter(Outfit.user_id == current_user.id)
    if favorite_only:
        query = query.filter(Outfit.favorite == True)
    if date:
        query = query.filter(Outfit.date == date)
    return query.order_by(Outfit.date.desc(), Outfit.created_at.desc()).all()


@router.post("/{outfit_id}/favorite", response_model=OutfitOut)
def toggle_outfit_favorite(
    outfit_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    outfit = db.query(Outfit).filter(Outfit.id == outfit_id, Outfit.user_id == current_user.id).first()
    if not outfit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kombin bulunamadı.")
    outfit.favorite = not outfit.favorite
    db.commit()
    db.refresh(outfit)
    return outfit


@router.post("/{outfit_id}/reuse", response_model=OutfitOut)
def reuse_outfit_today(
    outfit_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    orig = db.query(Outfit).filter(Outfit.id == outfit_id, Outfit.user_id == current_user.id).first()
    if not orig:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kombin bulunamadı.")

    today = _today_str(current_user)
    cloned = Outfit(
        user_id=current_user.id,
        date=today,
        weather_data=orig.weather_data,
        outfit_score=orig.outfit_score,
        explanation=f"Geçmiş kombinlerinden tekrar seçildi: {orig.explanation}",
        hourly_advice=orig.hourly_advice,
        favorite=orig.favorite,
        is_alternative=True,
        source="reused",
    )
    db.add(cloned)
    db.flush()
    for oi in orig.items:
        db.add(OutfitItem(outfit_id=cloned.id, clothing_item_id=oi.clothing_item_id, role=oi.role))
    db.commit()
    db.refresh(cloned)
    return cloned


@router.post("/{outfit_id}/feedback", response_model=OutfitFeedbackOut, status_code=status.HTTP_201_CREATED)
def submit_outfit_feedback(
    outfit_id: int,
    payload: OutfitFeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    outfit = db.query(Outfit).filter(Outfit.id == outfit_id, Outfit.user_id == current_user.id).first()
    if not outfit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kombin bulunamadı.")

    fb = OutfitFeedback(
        user_id=current_user.id,
        outfit_id=outfit.id,
        rating=payload.rating,
        feedback=payload.feedback,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return fb


@router.delete("/{outfit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_outfit(
    outfit_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    outfit = db.query(Outfit).filter(Outfit.id == outfit_id, Outfit.user_id == current_user.id).first()
    if not outfit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kombin bulunamadı.")
    db.delete(outfit)
    db.commit()
