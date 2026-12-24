import os
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.domain.clothing import derive_wind_resistance, normalize_wind_resistance
from app.models import ClothingItem, User
from app.schemas import (
    ClothingItemCreate,
    ClothingItemOut,
    ClothingItemUpdate,
    ImageAnalysisOut,
)
from app.services.auth_service import get_current_user
from app.services.image_service import (
    analyze_clothing_image_details,
    save_uploaded_image,
)

router = APIRouter(prefix="/api/wardrobe", tags=["Dijital Gardırop"])
settings = get_settings()


@router.get("", response_model=List[ClothingItemOut])
def list_wardrobe(
    category: Optional[str] = Query(None),
    color: Optional[str] = Query(None),
    season: Optional[str] = Query(None),
    favorite_only: bool = Query(False),
    include_inactive: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(ClothingItem).filter(ClothingItem.user_id == current_user.id)
    if category:
        query = query.filter(ClothingItem.category == category)
    if color:
        query = query.filter(ClothingItem.color.ilike(f"%{color.strip()}%"))
    if season:
        query = query.filter(
            (ClothingItem.season == season) | (ClothingItem.season == "tüm_mevsimler")
        )
    if favorite_only:
        query = query.filter(ClothingItem.favorite == True)
    if not include_inactive:
        query = query.filter(ClothingItem.active == True)
    return query.order_by(ClothingItem.created_at.desc()).all()


@router.post("/analyze-image", response_model=ImageAnalysisOut)
async def analyze_clothing_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    image_url = await save_uploaded_image(file, subfolder="clothes")
    rel_path = image_url.lstrip("/")
    local_path = os.path.join(settings.UPLOAD_DIR, *rel_path.split("/")[1:])
    analysis = await analyze_clothing_image_details(local_path, file.filename or "")
    return ImageAnalysisOut(
        image_url=image_url,
        name=analysis["name"],
        category=analysis["category"],
        subcategory=analysis["subcategory"],
        color=analysis["color"],
        season=analysis["season"],
        fabric=analysis["fabric"],
        thickness=analysis["thickness"],
        warmth_level=analysis["warmth_level"],
        rain_resistant=analysis["rain_resistant"],
        wind_resistance=analysis.get("wind_resistance", "low"),
        style=analysis["style"],
        confidence=analysis["confidence"],
        analysis_source=analysis["analysis_source"],
        detected_color=analysis["color"],
        suggested_category=analysis["category"],
        suggested_subcategory=analysis["subcategory"],
        suggested_name=analysis["name"],
    )


@router.post("/{item_id}/image", response_model=ClothingItemOut)
async def upload_item_image(
    item_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(ClothingItem)
        .filter(ClothingItem.id == item_id, ClothingItem.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kıyafet bulunamadı.")
    item.image_url = await save_uploaded_image(file, subfolder="clothes")
    db.commit()
    db.refresh(item)
    return item


@router.post("", response_model=ClothingItemOut, status_code=status.HTTP_201_CREATED)
def add_clothing_item(
    payload: ClothingItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = ClothingItem(
        user_id=current_user.id,
        **payload.model_dump(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/{item_id}", response_model=ClothingItemOut)
def update_clothing_item(
    item_id: int,
    payload: ClothingItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(ClothingItem)
        .filter(ClothingItem.id == item_id, ClothingItem.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kıyafet bulunamadı.")

    updates = payload.model_dump(exclude_unset=True)

    # wind_resistance boş bırakıldıysa güncel kumaş/alt tür bilgisinden türet.
    if "wind_resistance" in updates:
        updates["wind_resistance"] = normalize_wind_resistance(updates["wind_resistance"])
    if not normalize_wind_resistance(updates.get("wind_resistance", item.wind_resistance)):
        updates["wind_resistance"] = derive_wind_resistance(
            updates.get("fabric", item.fabric),
            updates.get("subcategory", item.subcategory),
            updates.get("rain_resistant", item.rain_resistant),
        )

    for field, val in updates.items():
        setattr(item, field, val)
    db.commit()
    db.refresh(item)
    return item


@router.post("/{item_id}/favorite", response_model=ClothingItemOut)
def toggle_favorite(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(ClothingItem)
        .filter(ClothingItem.id == item_id, ClothingItem.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kıyafet bulunamadı.")
    item.favorite = not item.favorite
    db.commit()
    db.refresh(item)
    return item


@router.post("/{item_id}/toggle-active", response_model=ClothingItemOut)
def toggle_active(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(ClothingItem)
        .filter(ClothingItem.id == item_id, ClothingItem.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kıyafet bulunamadı.")
    item.active = not item.active
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_clothing_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(ClothingItem)
        .filter(ClothingItem.id == item_id, ClothingItem.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kıyafet bulunamadı.")
    db.delete(item)
    db.commit()
