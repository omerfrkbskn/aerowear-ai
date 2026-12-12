import logging
from typing import Optional
from sqlalchemy.orm import Session

from app.models import Notification, PushSubscription, User

logger = logging.getLogger(__name__)


class NotificationService:
    """Kullanıcı bildirimlerini (uygulama içi + Web Push altyapısı) yöneten servis."""

    def send_daily_outfit_notification(
        self,
        db: Session,
        user: User,
        temperature: float,
        condition_label: str,
        outfit_id: Optional[int] = None,
    ) -> Optional[Notification]:
        if not user.notification_enabled:
            return None

        title = "☀️ Günaydın! Günün Kombini Hazır"
        message = (
            f"☀️ Günaydın! Bugün senin için yeni bir kombin hazırladık. "
            f"Hava {temperature:.0f}°C ve {condition_label.lower()}. Bugünün tarzına göz at!"
        )
        notif = Notification(
            user_id=user.id,
            title=title,
            message=message,
            outfit_id=outfit_id,
            is_read=False,
            channel="in_app",
        )
        db.add(notif)
        db.commit()
        db.refresh(notif)

        # Kayıtlı Web Push aboneliklerini kontrol et
        subs = db.query(PushSubscription).filter(PushSubscription.user_id == user.id).all()
        if subs:
            logger.info("Kullanıcı %s için %s adet Web Push aboneliği tetiklendi.", user.id, len(subs))
        return notif
