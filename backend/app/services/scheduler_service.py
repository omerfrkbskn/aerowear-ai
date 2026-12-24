from datetime import datetime
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import pytz
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.models import Outfit, User
from app.services.notification_service import NotificationService
from app.services.outfit_engine import OutfitGenerator
from app.services.weather_service import WeatherService

logger = logging.getLogger(__name__)
settings = get_settings()


class DailyScheduler:
    """Her kullanıcının kendi saat dilimi ve bildirim saatine göre günlük kombin üreten arka plan zamanlayıcısı."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.weather_service = WeatherService()
        self.outfit_engine = OutfitGenerator()
        self.notification_service = NotificationService()

    async def process_user_daily_outfit(self, db: Session, user: User, force: bool = False) -> bool:
        try:
            tz = pytz.timezone(user.timezone or "Europe/Istanbul")
        except Exception:
            tz = pytz.timezone("Europe/Istanbul")

        now_local = datetime.now(tz)
        today_str = now_local.strftime("%Y-%m-%d")
        current_hhmm = now_local.strftime("%H:%M")

        if not force and current_hhmm != user.notification_time:
            return False

        # Aynı gün aynı kullanıcı için zaten otomatik kombin oluşturulmuş mu?
        existing = (
            db.query(Outfit)
            .filter(
                Outfit.user_id == user.id,
                Outfit.date == today_str,
                Outfit.source == "auto",
            )
            .first()
        )
        if existing and not force:
            return False

        try:
            weather = await self.weather_service.get_weather_for_user(db, user)
            # Yinelenme kontrolü ve kayıt tarihi hava verisinin tarihine değil,
            # kullanıcının yerel bugünkü tarihine (now_local) göre yapılır.
            # Böylece önbellekten (cached) eski tarihli hava verisi gelse bile
            # aynı gün mükerrer kombin/bildirim oluşmaz.
            outfit, _ = self.outfit_engine.generate_outfit_for_user(
                db=db,
                user=user,
                weather=weather,
                source="auto",
                is_alternative=False,
                outfit_date=today_str,
            )
            if outfit:
                self.notification_service.send_daily_outfit_notification(
                    db=db,
                    user=user,
                    temperature=weather.temperature,
                    condition_label=weather.condition_label,
                    outfit_id=outfit.id,
                )
                logger.info("Kullanıcı %s için otomatik günlük kombin (#%s) oluşturuldu.", user.id, outfit.id)
                return True
        except Exception as exc:
            logger.error("Kullanıcı %s günlük kombin zamanlayıcı hatası: %s", user.id, exc)
        return False

    async def run_tick(self) -> None:
        db = SessionLocal()
        try:
            users = db.query(User).filter(User.notification_enabled == True).all()
            for user in users:
                await self.process_user_daily_outfit(db, user, force=False)
        finally:
            db.close()

    def start(self) -> None:
        if not settings.SCHEDULER_ENABLED:
            return
        if not self.scheduler.running:
            self.scheduler.add_job(
                self.run_tick,
                "interval",
                seconds=settings.SCHEDULER_CHECK_INTERVAL_SECONDS,
                id="daily_outfit_tick",
                replace_existing=True,
            )
            self.scheduler.start()
            logger.info("DailyScheduler başlatıldı (kontrol aralığı: %ss).", settings.SCHEDULER_CHECK_INTERVAL_SECONDS)

    def stop(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("DailyScheduler durduruldu.")


daily_scheduler = DailyScheduler()
