from typing import Any, Dict, List, Optional


class BaseClothing:
    """Tüm kıyafet türleri için temel OOP sınıfı."""

    def __init__(
        self,
        item_id: int,
        name: str,
        category: str,
        subcategory: str,
        color: str,
        season: str = "tüm_mevsimler",
        fabric: str = "pamuk",
        thickness: str = "orta",
        warmth_level: int = 3,
        rain_resistant: bool = False,
        style: str = "günlük",
        image_url: Optional[str] = None,
        favorite: bool = False,
        active: bool = True,
    ):
        self.id = item_id
        self.name = name
        self.category = category
        self.subcategory = subcategory
        self.color = color.lower().strip()
        self.season = season
        self.fabric = fabric
        self.thickness = thickness
        self._warmth_level = max(1, min(5, int(warmth_level)))
        self.rain_resistant = bool(rain_resistant)
        self.style = style.lower().strip()
        self.image_url = image_url
        self.favorite = bool(favorite)
        self.active = bool(active)

    @property
    def warmth_level(self) -> int:
        return self._warmth_level

    @warmth_level.setter
    def warmth_level(self, value: int) -> None:
        if not 1 <= value <= 5:
            raise ValueError("Isı koruma seviyesi 1 ile 5 arasında olmalıdır.")
        self._warmth_level = value

    def effective_temp_range(self) -> tuple:
        """Kıyafetin uygun olduğu sıcaklık aralığını (°C) döndürür."""
        ranges = {
            1: (22.0, 45.0),  # Çok ince / yazlık
            2: (16.0, 30.0),  # İnce / ilkbahar-yaz
            3: (10.0, 22.0),  # Orta / mevsimlik
            4: (2.0, 15.0),   # Kalın / serin-soğuk
            5: (-20.0, 9.0),  # Çok kalın / kışlık
        }
        return ranges.get(self._warmth_level, (10.0, 22.0))

    def is_suitable_for_temp(self, effective_temp: float) -> bool:
        low, high = self.effective_temp_range()
        return low <= effective_temp <= high

    def is_rain_ready(self) -> bool:
        return self.rain_resistant

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "subcategory": self.subcategory,
            "color": self.color,
            "season": self.season,
            "fabric": self.fabric,
            "thickness": self.thickness,
            "warmth_level": self._warmth_level,
            "rain_resistant": self.rain_resistant,
            "style": self.style,
            "image_url": self.image_url,
            "favorite": self.favorite,
            "active": self.active,
        }


class UpperClothing(BaseClothing):
    """Üst giyim sınıfı (tişört, gömlek, sweatshirt, kazak, vb.)."""

    def is_layerable(self) -> bool:
        return self.subcategory.lower() in {"tişört", "gömlek", "atlet"}


class LowerClothing(BaseClothing):
    """Alt giyim sınıfı (jean, pantolon, şort, etek, vb.)."""

    def is_short_bottom(self) -> bool:
        return self.subcategory.lower() in {"şort", "etek"}


class Outerwear(BaseClothing):
    """Dış giyim sınıfı (mont, kaban, ceket, yağmurluk, vb.)."""

    def is_windproof(self) -> bool:
        return self.subcategory.lower() in {"mont", "kaban", "yağmurluk", "trençkot", "ceket"} or self.rain_resistant


class Footwear(BaseClothing):
    """Ayakkabı sınıfı (spor ayakkabı, bot, çizme, sandalet, vb.)."""

    def is_open_shoe(self) -> bool:
        return self.subcategory.lower() in {"sandalet"}


class Accessory(BaseClothing):
    """Aksesuar sınıfı (şapka, bere, atkı, eldiven, çanta, gözlük)."""

    def is_winter_accessory(self) -> bool:
        return self.subcategory.lower() in {"bere", "atkı", "eldiven"}


def create_clothing_domain(orm_item: Any) -> BaseClothing:
    """ORM modelinden uygun alt sınıf nesnesi üretir."""
    cls_map = {
        "ust_giyim": UpperClothing,
        "alt_giyim": LowerClothing,
        "dis_giyim": Outerwear,
        "ayakkabi": Footwear,
        "aksesuar": Accessory,
    }
    target_cls = cls_map.get(orm_item.category, BaseClothing)
    return target_cls(
        item_id=orm_item.id,
        name=orm_item.name,
        category=orm_item.category,
        subcategory=orm_item.subcategory,
        color=orm_item.color,
        season=orm_item.season,
        fabric=orm_item.fabric,
        thickness=orm_item.thickness,
        warmth_level=orm_item.warmth_level,
        rain_resistant=orm_item.rain_resistant,
        style=orm_item.style,
        image_url=orm_item.image_url,
        favorite=orm_item.favorite,
        active=orm_item.active,
    )


class Wardrobe:
    """Kullanıcının dijital gardırobunu yöneten sınıf."""

    def __init__(self, user_id: int, items: Optional[List[BaseClothing]] = None):
        self.user_id = user_id
        self._items: List[BaseClothing] = items or []

    def add_item(self, item: BaseClothing) -> None:
        self._items.append(item)

    def get_active_items(self) -> List[BaseClothing]:
        return list(filter(lambda x: x.active, self._items))

    def filter_by_category(self, category: str) -> List[BaseClothing]:
        return list(filter(lambda x: x.active and x.category == category, self._items))

    def filter_by_color(self, color: str) -> List[BaseClothing]:
        target = color.lower().strip()
        return list(filter(lambda x: x.active and target in x.color, self._items))

    def filter_by_season(self, season: str) -> List[BaseClothing]:
        target = season.lower().strip()
        return list(
            filter(
                lambda x: x.active and (x.season.lower() == target or x.season.lower() == "tüm_mevsimler"),
                self._items,
            )
        )

    def get_item_names(self) -> List[str]:
        return list(map(lambda x: x.name, self._items))


class UserPreferencesDomain:
    """Kullanıcı stil ve sıcaklık tercihlerini kapsülleyen sınıf."""

    SENSITIVITY_OFFSET = {
        "cabuk_usurum": -3.5,   # Havayı 3.5°C daha soğuk hisseder
        "normal": 0.0,
        "cabuk_terlerim": 3.5,  # Havayı 3.5°C daha sıcak hisseder
    }

    def __init__(
        self,
        preferred_style: str = "günlük",
        temperature_sensitivity: str = "normal",
        occasion: str = "günlük_yaşam",
        extra: Optional[Dict[str, Any]] = None,
    ):
        self.preferred_style = preferred_style.lower().strip()
        self.temperature_sensitivity = temperature_sensitivity
        self.occasion = occasion.lower().strip()
        self.extra = extra or {}

    def adjust_temperature(self, actual_feels_like: float) -> float:
        offset = self.SENSITIVITY_OFFSET.get(self.temperature_sensitivity, 0.0)
        return actual_feels_like + offset
