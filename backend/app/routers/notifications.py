from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Notification, PushSubscription, User
from app.schemas import NotificationOut, PushSubscriptionCreate
from app.services.auth_service import get_current_user
from app.services.scheduler_service import daily_scheduler

router = APIRouter(prefix="/api/notifications", tags=["Bildirimler"])


@router.get("", response_model=List[NotificationOut])
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )


@router.post("/{notif_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notif_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notif_id, Notification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bildirim bulunamadı.")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.post("/push-subscribe")
def subscribe_web_push(
    payload: PushSubscriptionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(PushSubscription)
        .filter(PushSubscription.user_id == current_user.id, PushSubscription.endpoint == payload.endpoint)
        .first()
    )
    if not existing:
        sub = PushSubscription(
            user_id=current_user.id,
            endpoint=payload.endpoint,
            p256dh=payload.p256dh,
            auth=payload.auth,
        )
        db.add(sub)
        db.commit()
    return {"message": "Web Push bildirim aboneliği kaydedildi."}


@router.post("/trigger-daily")
async def trigger_daily_for_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Kullanıcının günlük otomatik kombin + bildirim akışını manuel test etmek için tetikler."""
    created = await daily_scheduler.process_user_daily_outfit(db, current_user, force=True)
    return {"triggered": created, "message": "Günlük kombin ve bildirim kontrolü tamamlandı."}
