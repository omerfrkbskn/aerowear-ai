import base64
import json
import logging
import os
import uuid
from typing import Any, Dict, Tuple
from fastapi import HTTPException, UploadFile, status
import httpx
from PIL import Image

from app.config import get_settings
from app.domain.clothing import derive_wind_resistance, normalize_wind_resistance

logger = logging.getLogger(__name__)
settings = get_settings()

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}

COLOR_PALETTE = {
    "siyah": (20, 20, 20),
    "beyaz": (245, 245, 245),
    "gri": (130, 130, 130),
    "lacivert": (25, 42, 86),
    "mavi": (52, 120, 200),
    "bej": (215, 198, 170),
    "kahverengi": (115, 72, 42),
    "kırmızı": (195, 42, 42),
    "bordo": (110, 25, 40),
    "yeşil": (46, 125, 70),
    "haki": (105, 112, 65),
    "sarı": (230, 190, 50),
    "turuncu": (220, 115, 40),
    "mor": (115, 65, 145),
    "pembe": (220, 130, 165),
}


def _nearest_color_name(rgb: Tuple[int, int, int]) -> str:
    r, g, b = rgb
    best_name = "gri"
    best_dist = float("inf")
    for name, (cr, cg, cb) in COLOR_PALETTE.items():
        dist = (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name


def detect_dominant_color(file_path: str) -> str:
    """PIL ile görselin merkez bölgesinden baskın rengi tahmin eder."""
    try:
        with Image.open(file_path) as img:
            rgb_img = img.convert("RGB")
            w, h = rgb_img.size
            # Arka plan etkisini azaltmak için merkez %50 bölgeyi kırp
            crop_box = (int(w * 0.25), int(h * 0.25), int(w * 0.75), int(h * 0.75))
            center = rgb_img.crop(crop_box).resize((24, 24))
            pixels = list(center.getdata())
            if not pixels:
                return "gri"
            avg_r = sum(p[0] for p in pixels) // len(pixels)
            avg_g = sum(p[1] for p in pixels) // len(pixels)
            avg_b = sum(p[2] for p in pixels) // len(pixels)
            return _nearest_color_name((avg_r, avg_g, avg_b))
    except Exception:
        return "gri"


def suggest_category_from_filename(filename: str) -> Tuple[str, str, str]:
    """Dosya adına veya oranına göre başlangıç kategori önerisi döndürür."""
    lower = (filename or "").lower()
    keywords = [
        ("tişört", ("ust_giyim", "tişört", "Tişört")),
        ("tshirt", ("ust_giyim", "tişört", "Tişört")),
        ("gömlek", ("ust_giyim", "gömlek", "Gömlek")),
        ("sweat", ("ust_giyim", "sweatshirt", "Sweatshirt")),
        ("kazak", ("ust_giyim", "kazak", "Kazak")),
        ("hoodie", ("ust_giyim", "hoodie", "Hoodie")),
        ("hırka", ("ust_giyim", "hırka", "Hırka")),
        ("jean", ("alt_giyim", "jean", "Jean Pantolon")),
        ("kot", ("alt_giyim", "jean", "Jean Pantolon")),
        ("pantolon", ("alt_giyim", "kumaş pantolon", "Pantolon")),
        ("şort", ("alt_giyim", "şort", "Şort")),
        ("etek", ("alt_giyim", "etek", "Etek")),
        ("mont", ("dis_giyim", "mont", "Mont")),
        ("kaban", ("dis_giyim", "kaban", "Kaban")),
        ("ceket", ("dis_giyim", "ceket", "Ceket")),
        ("yağmurluk", ("dis_giyim", "yağmurluk", "Yağmurluk")),
        ("trençkot", ("dis_giyim", "trençkot", "Trençkot")),
        ("ayakkabı", ("ayakkabi", "spor ayakkabı", "Spor Ayakkabı")),
        ("sneaker", ("ayakkabi", "spor ayakkabı", "Spor Ayakkabı")),
        ("bot", ("ayakkabi", "bot", "Bot")),
        ("çizme", ("ayakkabi", "çizme", "Çizme")),
        ("şapka", ("aksesuar", "şapka", "Şapka")),
        ("bere", ("aksesuar", "bere", "Bere")),
        ("atkı", ("aksesuar", "atkı", "Atkı")),
        ("çanta", ("aksesuar", "çanta", "Çanta")),
    ]
    for kw, result in keywords:
        if kw in lower:
            return result
    return ("ust_giyim", "tişört", "Yeni Kıyafet")


SUBCATEGORY_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "tişört": {"season": "yaz", "fabric": "pamuk", "thickness": "ince", "warmth_level": 1, "rain_resistant": False, "style": "günlük"},
    "gömlek": {"season": "tüm_mevsimler", "fabric": "pamuk", "thickness": "ince", "warmth_level": 2, "rain_resistant": False, "style": "klasik"},
    "sweatshirt": {"season": "sonbahar", "fabric": "pamuk", "thickness": "orta", "warmth_level": 3, "rain_resistant": False, "style": "sportif"},
    "kazak": {"season": "kış", "fabric": "yün", "thickness": "kalın", "warmth_level": 4, "rain_resistant": False, "style": "günlük"},
    "hoodie": {"season": "sonbahar", "fabric": "pamuk", "thickness": "kalın", "warmth_level": 4, "rain_resistant": False, "style": "sokak_stili"},
    "hırka": {"season": "sonbahar", "fabric": "yün", "thickness": "orta", "warmth_level": 3, "rain_resistant": False, "style": "günlük"},
    "atlet": {"season": "yaz", "fabric": "pamuk", "thickness": "ince", "warmth_level": 1, "rain_resistant": False, "style": "sportif"},
    "jean": {"season": "tüm_mevsimler", "fabric": "denim", "thickness": "orta", "warmth_level": 3, "rain_resistant": False, "style": "günlük"},
    "kumaş pantolon": {"season": "tüm_mevsimler", "fabric": "polyester", "thickness": "orta", "warmth_level": 3, "rain_resistant": False, "style": "klasik"},
    "eşofman": {"season": "tüm_mevsimler", "fabric": "pamuk", "thickness": "orta", "warmth_level": 3, "rain_resistant": False, "style": "sportif"},
    "şort": {"season": "yaz", "fabric": "pamuk", "thickness": "ince", "warmth_level": 1, "rain_resistant": False, "style": "günlük"},
    "etek": {"season": "ilkbahar", "fabric": "pamuk", "thickness": "ince", "warmth_level": 2, "rain_resistant": False, "style": "şık"},
    "mont": {"season": "kış", "fabric": "polyester", "thickness": "kalın", "warmth_level": 5, "rain_resistant": True, "style": "günlük"},
    "kaban": {"season": "kış", "fabric": "kaşe", "thickness": "kalın", "warmth_level": 5, "rain_resistant": False, "style": "klasik"},
    "ceket": {"season": "ilkbahar", "fabric": "pamuk", "thickness": "orta", "warmth_level": 3, "rain_resistant": False, "style": "günlük"},
    "yağmurluk": {"season": "sonbahar", "fabric": "polyester", "thickness": "ince", "warmth_level": 3, "rain_resistant": True, "style": "sportif"},
    "trençkot": {"season": "sonbahar", "fabric": "pamuk", "thickness": "orta", "warmth_level": 3, "rain_resistant": True, "style": "şık"},
    "spor ayakkabı": {"season": "tüm_mevsimler", "fabric": "polyester", "thickness": "orta", "warmth_level": 2, "rain_resistant": False, "style": "sportif"},
    "bot": {"season": "kış", "fabric": "deri", "thickness": "kalın", "warmth_level": 4, "rain_resistant": True, "style": "günlük"},
    "çizme": {"season": "kış", "fabric": "deri", "thickness": "kalın", "warmth_level": 5, "rain_resistant": True, "style": "şık"},
    "klasik ayakkabı": {"season": "tüm_mevsimler", "fabric": "deri", "thickness": "orta", "warmth_level": 2, "rain_resistant": False, "style": "klasik"},
    "sandalet": {"season": "yaz", "fabric": "deri", "thickness": "ince", "warmth_level": 1, "rain_resistant": False, "style": "günlük"},
    "bere": {"season": "kış", "fabric": "yün", "thickness": "kalın", "warmth_level": 4, "rain_resistant": False, "style": "günlük"},
    "atkı": {"season": "kış", "fabric": "yün", "thickness": "kalın", "warmth_level": 4, "rain_resistant": False, "style": "klasik"},
    "şapka": {"season": "yaz", "fabric": "pamuk", "thickness": "ince", "warmth_level": 1, "rain_resistant": False, "style": "sportif"},
    "çanta": {"season": "tüm_mevsimler", "fabric": "deri", "thickness": "orta", "warmth_level": 1, "rain_resistant": False, "style": "günlük"},
}

VISION_PROMPT = (
    "Bu kıyafet görselini analiz et ve SADECE geçerli bir JSON objesi döndür. "
    "Alanlar şunlar olmalı: "
    "name (kısa Türkçe kıyafet adı, örn. 'Lacivert Yün Kazak'), "
    "category (sadece biri: 'ust_giyim', 'alt_giyim', 'dis_giyim', 'ayakkabi', 'aksesuar'), "
    "subcategory (Türkçe alt tür, örn. 'tişört', 'gömlek', 'sweatshirt', 'kazak', 'hoodie', 'jean', 'kumaş pantolon', 'şort', 'etek', 'mont', 'kaban', 'ceket', 'yağmurluk', 'trençkot', 'spor ayakkabı', 'bot', 'çizme', 'sandalet', 'şapka', 'bere', 'atkı', 'çanta'), "
    "color (Türkçe renk adı, küçük harf, örn. 'siyah', 'beyaz', 'lacivert', 'bej', 'gri', 'mavi', 'kırmızı', 'yeşil', 'haki', 'kahverengi'), "
    "season (sadece biri: 'tüm_mevsimler', 'ilkbahar', 'yaz', 'sonbahar', 'kış'), "
    "fabric (örn. 'pamuk', 'yün', 'keten', 'denim', 'polyester', 'deri', 'kaşe'), "
    "thickness (sadece biri: 'ince', 'orta', 'kalın'), "
    "warmth_level (1 ile 5 arası tam sayı), "
    "rain_resistant (boolean), "
    "wind_resistance (sadece biri: 'none', 'low', 'medium', 'high'; kumaşın rüzgâr geçirmezlik seviyesi), "
    "style (sadece biri: 'sportif', 'günlük', 'klasik', 'sokak_stili', 'minimalist', 'şık')."
)


async def _analyze_with_openai(file_path: str) -> Dict[str, Any]:
    with open(file_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    ext = os.path.splitext(file_path)[1].lower().lstrip(".") or "jpeg"
    mime = "image/png" if ext == "png" else ("image/webp" if ext == "webp" else "image/jpeg")

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={
                "model": "gpt-4o-mini",
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": VISION_PROMPT},
                            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                        ],
                    }
                ],
                "max_tokens": 300,
            },
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        return json.loads(content)


async def _analyze_with_gemini(file_path: str) -> Dict[str, Any]:
    with open(file_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    ext = os.path.splitext(file_path)[1].lower().lstrip(".") or "jpeg"
    mime = "image/png" if ext == "png" else ("image/webp" if ext == "webp" else "image/jpeg")

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(
            url,
            headers={"x-goog-api-key": settings.GEMINI_API_KEY},
            json={
                "contents": [
                    {
                        "parts": [
                            {"text": VISION_PROMPT},
                            {"inline_data": {"mime_type": mime, "data": b64}},
                        ]
                    }
                ],
                "generationConfig": {"responseMimeType": "application/json"},
            },
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)


async def analyze_clothing_image_details(file_path: str, filename: str) -> Dict[str, Any]:
    """Önce varsa Vision AI API ile, yoksa güvenli yerel sezgisel + dominant renk analizi ile tüm kıyafet özelliklerini çıkarır."""
    color = detect_dominant_color(file_path)
    cat, subcat, base_name = suggest_category_from_filename(filename)
    defaults = SUBCATEGORY_DEFAULTS.get(
        subcat,
        {"season": "tüm_mevsimler", "fabric": "pamuk", "thickness": "orta", "warmth_level": 3, "rain_resistant": False, "style": "günlük"},
    )
    fallback = {
        "name": f"{color.capitalize()} {base_name}",
        "category": cat,
        "subcategory": subcat,
        "color": color,
        "season": defaults["season"],
        "fabric": defaults["fabric"],
        "thickness": defaults["thickness"],
        "warmth_level": defaults["warmth_level"],
        "rain_resistant": defaults["rain_resistant"],
        "wind_resistance": derive_wind_resistance(
            defaults["fabric"], subcat, defaults["rain_resistant"]
        ),
        "style": defaults["style"],
        "confidence": "orta",
        "analysis_source": "local",
    }

    ai_result: Dict[str, Any] = {}
    source = "local"
    try:
        if settings.OPENAI_API_KEY:
            ai_result = await _analyze_with_openai(file_path)
            source = "openai"
        elif settings.GEMINI_API_KEY:
            ai_result = await _analyze_with_gemini(file_path)
            source = "gemini"
    except Exception as exc:
        logger.warning("Vision AI görsel analizi başarısız, yerel yedek kullanılıyor: %r", exc)
        return fallback

    if not ai_result:
        return fallback

    valid_cats = {"ust_giyim", "alt_giyim", "dis_giyim", "ayakkabi", "aksesuar"}
    valid_seasons = {"tüm_mevsimler", "ilkbahar", "yaz", "sonbahar", "kış"}
    valid_thickness = {"ince", "orta", "kalın"}
    valid_styles = {"sportif", "günlük", "klasik", "sokak_stili", "minimalist", "şık", "karışık"}

    res_cat = str(ai_result.get("category", fallback["category"])).lower()
    if res_cat not in valid_cats:
        res_cat = fallback["category"]

    res_season = str(ai_result.get("season", fallback["season"])).lower()
    if res_season not in valid_seasons:
        res_season = fallback["season"]

    res_thickness = str(ai_result.get("thickness", fallback["thickness"])).lower()
    if res_thickness not in valid_thickness:
        res_thickness = fallback["thickness"]

    res_style = str(ai_result.get("style", fallback["style"])).lower()
    if res_style not in valid_styles:
        res_style = fallback["style"]

    try:
        warmth = max(1, min(5, int(ai_result.get("warmth_level", fallback["warmth_level"]))))
    except (TypeError, ValueError):
        warmth = fallback["warmth_level"]

    return {
        "name": str(ai_result.get("name") or fallback["name"])[:150],
        "category": res_cat,
        "subcategory": str(ai_result.get("subcategory") or fallback["subcategory"]).lower(),
        "color": str(ai_result.get("color") or color).lower(),
        "season": res_season,
        "fabric": str(ai_result.get("fabric") or fallback["fabric"]).lower(),
        "thickness": res_thickness,
        "warmth_level": warmth,
        "rain_resistant": bool(ai_result.get("rain_resistant", fallback["rain_resistant"])),
        "wind_resistance": normalize_wind_resistance(ai_result.get("wind_resistance"))
        or fallback["wind_resistance"],
        "style": res_style,
        "confidence": "yüksek",
        "analysis_source": source,
    }


async def save_uploaded_image(file: UploadFile, subfolder: str = "clothes") -> str:
    """Yüklenen görseli doğrular, diske kaydeder ve erişim URL'sini döndürür."""
    if file.content_type and file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Desteklenmeyen dosya formatı. Yalnızca JPG, PNG veya WEBP yükleyebilirsiniz.",
        )

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        ext = ".jpg"

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dosya boyutu {settings.MAX_UPLOAD_SIZE_MB} MB sınırını aşamaz.",
        )
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Boş dosya yüklenemez.",
        )

    target_dir = os.path.join(settings.UPLOAD_DIR, subfolder)
    os.makedirs(target_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(target_dir, filename)

    with open(file_path, "wb") as f:
        f.write(content)

    # PIL ile geçerli görsel olduğunu doğrula
    try:
        with Image.open(file_path) as img:
            img.verify()
    except Exception:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Yüklenen dosya geçerli bir görsel değil.",
        )

    return f"/uploads/{subfolder}/{filename}"
