from datetime import datetime, timezone
import uuid
import httpx
from app.config import get_settings
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PasswordResetToken, User, UserPreference
from app.schemas import (
    GuestUpgradeRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    TokenOut,
    UserLogin,
    UserOut,
    UserRegister,
)
from app.services.auth_service import (
    create_access_token,
    create_password_reset_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Kimlik Doğrulama"])


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu e-posta adresi ile zaten kayıtlı bir hesap var.",
        )

    user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        city=payload.city,
        district=payload.district,
        latitude=payload.latitude,
        longitude=payload.longitude,
        timezone=payload.timezone,
        onboarding_completed=False,
        is_guest=False,
    )
    db.add(user)
    db.flush()

    pref = UserPreference(
        user_id=user.id,
        preferred_style="günlük",
        temperature_sensitivity="normal",
        occasion="günlük_yaşam",
        preferences={},
    )
    db.add(pref)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)
    return TokenOut(access_token=token, user=user)


@router.post("/guest", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def create_guest_session(db: Session = Depends(get_db)):
    """Hesap açma zorunluluğu olmadan tam özellikli misafir oturumu oluşturur."""
    guest_uid = uuid.uuid4().hex[:10]
    user = User(
        name="Misafir",
        email=f"misafir-{guest_uid}@guest.aerowear.ai",
        password_hash=hash_password(uuid.uuid4().hex),
        city="İstanbul",
        district="Kadıköy",
        latitude=40.9903,
        longitude=29.0295,
        timezone="Europe/Istanbul",
        onboarding_completed=True,
        is_guest=True,
    )
    db.add(user)
    db.flush()

    pref = UserPreference(
        user_id=user.id,
        preferred_style="günlük",
        temperature_sensitivity="normal",
        occasion="günlük_yaşam",
        preferences={},
    )
    db.add(pref)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)
    return TokenOut(access_token=token, user=user)


@router.post("/upgrade-guest", response_model=TokenOut)
def upgrade_guest_account(
    payload: GuestUpgradeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Misafir kullanıcının mevcut verilerini koruyarak kalıcı hesaba geçmesini sağlar."""
    target_email = payload.email.lower().strip()
    existing = (
        db.query(User)
        .filter(User.email == target_email, User.id != current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu e-posta adresi ile zaten kayıtlı bir hesap var.",
        )

    current_user.name = payload.name.strip()
    current_user.email = target_email
    current_user.password_hash = hash_password(payload.password)
    current_user.is_guest = False
    db.commit()
    db.refresh(current_user)

    token = create_access_token(current_user.id)
    return TokenOut(access_token=token, user=current_user)


@router.post("/login", response_model=TokenOut)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta veya şifre hatalı.",
        )

    token = create_access_token(user.id)
    return TokenOut(access_token=token, user=user)


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/password-reset-request")
async def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user:
        return {"message": "Eğer bu e-posta sistemde kayıtlıysa şifre sıfırlama kodu gönderildi."}

    token = create_password_reset_token(db, user)
    settings = get_settings()

    if settings.RESEND_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": "Aerowear AI <onboarding@resend.dev>",
                        "to": [user.email],
                        "subject": "Aerowear AI - Şifre Sıfırlama Kodunuz",
                        "html": f"<p>Merhaba {user.name},</p><p>Şifre sıfırlama kodunuz:</p><p style='font-size:18px;font-weight:bold;'>{token}</p><p>Bu kodu siz talep etmediyseniz dikkate almayabilirsiniz.</p>",
                    },
                )
                if resp.status_code >= 400:
                    print(f"[RESEND HATA] {resp.status_code}: {resp.text}")
        except Exception as exc:
            print(f"[RESEND HATA] {exc!r}")

    return {
        "message": "Eğer bu e-posta sistemde kayıtlıysa şifre sıfırlama kodu gönderildi.",
    }


@router.post("/password-reset")
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    entry = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token == payload.token, PasswordResetToken.used == False)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz veya kullanılmış sıfırlama kodu.")

    expires = entry.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sıfırlama kodunun süresi dolmuş.")

    user = db.query(User).filter(User.id == entry.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı.")

    user.password_hash = hash_password(payload.new_password)
    entry.used = True
    db.commit()
    return {"message": "Şifreniz başarıyla güncellendi."}
