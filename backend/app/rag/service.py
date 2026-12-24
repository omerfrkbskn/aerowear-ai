"""RAG + Yerel LLM + Cevap Kontrol hattını tek arayüzde birleştirir."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from app.rag.generator import OllamaGenerator, build_fallback_explanation, build_rag_explanation
from app.rag.guardrail import check_explanation
from app.rag.retriever import HybridRetriever, KnowledgeDoc, get_retriever

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(
        self,
        retriever: Optional[HybridRetriever] = None,
        generator: Optional[OllamaGenerator] = None,
    ):
        self._retriever = retriever
        self._generator_override = generator

    @property
    def retriever(self) -> HybridRetriever:
        if self._retriever is None:
            self._retriever = get_retriever()
        return self._retriever

    async def enrich_explanation(
        self,
        outfit_items: List[Dict[str, Any]],
        weather: Dict[str, Any],
        base_explanation: str,
        top_k: int = 3,
    ) -> Dict[str, Any]:
        """Kombin için kaynaklı açıklama üretir, guardrail'den geçirir.

        Döner sözlük: explanation, sources, retrieved_docs, llm_used, guardrail_passed, guardrail_issues.
        """
        try:
            query = self.retriever.build_query(
                temperature=weather.get("temperature"),
                feels_like=weather.get("feels_like"),
                wind_speed=weather.get("wind_speed"),
                precipitation_probability=weather.get("precipitation_probability"),
                condition_label=str(weather.get("condition_label", "")),
                outfit_names=[str(i.get("name", "")) for i in outfit_items],
            )
            docs: List[KnowledgeDoc] = self.retriever.retrieve(query, top_k=max(2, min(top_k, 4)))
        except Exception as exc:
            logger.warning("RAG belge getirme hatası: %s", exc)
            docs = []

        generator = self._generator_override or OllamaGenerator()
        fallback = build_fallback_explanation(outfit_items, weather, docs, base_explanation)

        try:
            text, llm_used = await build_rag_explanation(
                outfit_items, weather, docs, base_explanation, generator=generator
            )
        except Exception as exc:
            logger.warning("LLM açıklama üretim hatası, yedeğe dönülüyor: %s", exc)
            text, llm_used = fallback, False

        guard = check_explanation(text, outfit_items, weather, fallback_text=fallback)
        return {
            "explanation": guard.text,
            "sources": [f"[{i}] {d.citation()}" for i, d in enumerate(docs, start=1)],
            "retrieved_docs": [
                {"id": d.doc_id, "title": d.title, "source": d.source, "score": d.score}
                for d in docs
            ],
            "llm_used": llm_used,
            "guardrail_passed": guard.passed,
            "guardrail_issues": guard.issues,
        }


rag_service = RAGService()
