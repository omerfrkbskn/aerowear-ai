"""Yerel LLM (Ollama qwen3:4b) ile kaynaklı kombin açıklaması üretir.

Ollama kurulu değilse veya erişilemiyorsa sistem çökmez; getirilen RAG belgelerine
doğrudan atıf yapan kural tabanlı yedek (fallback) açıklama döndürülür.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.config import get_settings
from app.rag.retriever import KnowledgeDoc

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Sen Aerowear AI adlı Türkçe giyim danışmanısın. Yalnızca verilen kombin parçalarını "
    "ve verilen kaynak belgeleri kullanarak kısa, doğal ve gerekçeli bir Türkçe açıklama yaz. "
    "Kurallar: (1) Kombinde OLMAYAN hiçbir kıyafeti önermeyin veya adını anmayın. "
    "(2) Kaynakları köşeli parantezle belirtin örn. [1]. "
    "(3) Rüzgâr 35 km/sa üzerindeyse şemsiye önermeyin; ters dönme ve güvenlik riskini belirtin. "
    "(4) Soğuk ve rüzgârlı havada rüzgâr kesici dış katmanın gerekliliğini vurgulayın. "
    "(5) En fazla 5 cümle yazın."
)


class OllamaGenerator:
    """Ollama HTTP API istemcisi (varsayılan model: qwen3:4b)."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
        enabled: Optional[bool] = None,
    ):
        settings = get_settings()
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL
        self.timeout = timeout if timeout is not None else settings.OLLAMA_TIMEOUT_SECONDS
        self.enabled = settings.OLLAMA_ENABLED if enabled is None else enabled

    async def generate(self, prompt: str) -> Optional[str]:
        """Ollama'dan yanıt üretir; herhangi bir hata durumunda None döndürür."""
        if not self.enabled:
            return None
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "system": SYSTEM_PROMPT,
                        "prompt": prompt,
                        "stream": False,
                        "options": {"temperature": 0.3, "num_predict": 320},
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = str(data.get("response") or "").strip()
                # qwen3 gibi düşünen modellerin <think> bloklarını temizle
                text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
                return text or None
        except Exception as exc:
            logger.info("Ollama erişilemedi (%s); kural tabanlı RAG yedeği kullanılacak: %s", self.model, exc)
            return None

    async def is_available(self) -> bool:
        if not self.enabled:
            return False
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False


def _format_docs(docs: List[KnowledgeDoc]) -> str:
    lines = []
    for i, doc in enumerate(docs, start=1):
        lines.append(f"[{i}] {doc.title} ({doc.source}): {doc.snippet(360)}")
    return "\n".join(lines) if lines else "(Kaynak belge bulunamadı)"


def _format_items(outfit_items: List[Dict[str, Any]]) -> str:
    lines = []
    for item in outfit_items:
        fabric = item.get("fabric", "-")
        wind = item.get("wind_resistance", "-")
        lines.append(
            f"- {item.get('name', 'Parça')} ({item.get('category', '')}/{item.get('subcategory', '')}, "
            f"kumaş: {fabric}, rüzgâr geçirmezlik: {wind}, sıcaklık puanı: {item.get('warmth_level', '-')}/5)"
        )
    return "\n".join(lines) if lines else "(Parça yok)"


def build_prompt(
    outfit_items: List[Dict[str, Any]],
    weather: Dict[str, Any],
    docs: List[KnowledgeDoc],
    base_explanation: str,
) -> str:
    weather_txt = (
        f"Şehir: {weather.get('city', '-')}, sıcaklık: {weather.get('temperature', 0):.0f}°C, "
        f"hissedilen: {weather.get('feels_like', 0):.0f}°C, rüzgâr: {weather.get('wind_speed', 0):.0f} km/sa, "
        f"yağış ihtimali: %{weather.get('precipitation_probability', 0):.0f}, durum: {weather.get('condition_label', '-')}"
    )
    return (
        "HAVA DURUMU:\n" + weather_txt + "\n\n"
        "SEÇİLEN KOMBİN:\n" + _format_items(outfit_items) + "\n\n"
        "KURAL TABANLI ÖN AÇIKLAMA:\n" + (base_explanation or "-") + "\n\n"
        "KAYNAK BELGELER:\n" + _format_docs(docs) + "\n\n"
        "Görev: Yukarıdaki kombin için kısa, doğal Türkçe bir gerekçe yaz ve kaynakları [1], [2] şeklinde göster."
    )


def build_fallback_explanation(
    outfit_items: List[Dict[str, Any]],
    weather: Dict[str, Any],
    docs: List[KnowledgeDoc],
    base_explanation: str,
) -> str:
    """Ollama yoksa kural tabanlı, getirilen RAG belgelerine doğrudan atıf yapan açıklama."""
    parts: List[str] = []
    if base_explanation:
        parts.append(base_explanation.strip())

    wind = float(weather.get("wind_speed", 0) or 0)
    feels = float(weather.get("feels_like", 0) or 0)
    names = [str(i.get("name", "")) for i in outfit_items if i.get("name")]
    if names:
        parts.append("Bu kombin şu parçalardan oluşur: " + ", ".join(names) + ".")
    if wind > 35:
        parts.append(
            "Rüzgâr 35 km/sa üzerinde olduğu için şemsiye güvenlik riski (ters dönme) nedeniyle önerilmez; "
            "rüzgâr geçirmez dış katman tercih edilmelidir."
        )
    elif wind >= 25 and feels < 15:
        parts.append("Rüzgârın serinletici etkisine karşı rüzgâr kesici dış katman gereklidir.")

    if docs:
        citations = " ".join(f"[{i}] {d.citation()}" for i, d in enumerate(docs, start=1))
        parts.append(f"Bilgi tabanı kaynakları: {citations}.")
    return " ".join(parts)


async def build_rag_explanation(
    outfit_items: List[Dict[str, Any]],
    weather: Dict[str, Any],
    docs: List[KnowledgeDoc],
    base_explanation: str,
    generator: Optional[OllamaGenerator] = None,
) -> Tuple[str, bool]:
    """(açıklama_metni, llm_kullanildi_mi) döndürür."""
    gen = generator or OllamaGenerator()
    prompt = build_prompt(outfit_items, weather, docs, base_explanation)
    llm_text = await gen.generate(prompt)
    if llm_text:
        return llm_text, True
    return build_fallback_explanation(outfit_items, weather, docs, base_explanation), False
