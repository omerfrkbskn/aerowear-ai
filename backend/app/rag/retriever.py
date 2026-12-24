"""Hafif, kaynaklı ve çevrimdışı çalışabilen hibrit RAG retriever'ı.

Tasarım:
- Bilgi tabanı: `backend/knowledge_base/*.md` (başlık + kaynak + etiketler + gövde).
- Varsayılan motor: saf Python BM25 + TF-IDF kosinüs benzerliği (ağır paket gerekmez).
- Opsiyonel motor: `chromadb` kuruluysa ve `RAG_USE_CHROMA=true` ise ChromaDB koleksiyonu
  kullanılır; Chroma erişilemezse otomatik olarak BM25/TF-IDF'e düşülür.
"""
from __future__ import annotations

import logging
import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

KB_DIR = Path(__file__).resolve().parents[2] / "knowledge_base"

_TOKEN_RE = re.compile(r"[a-zçğıöşü0-9]+")
_STOPWORDS = {
    "ve", "veya", "ile", "için", "bir", "bu", "da", "de", "en", "çok", "daha", "ise",
    "olan", "olarak", "gibi", "kadar", "sonra", "göre", "ancak", "ama", "her", "hem",
    "the", "and", "of", "in", "to", "a", "is",
}


def _fold_tr(text: str) -> str:
    return (
        text.lower()
        .replace("ı", "i")
        .replace("ş", "s")
        .replace("ğ", "g")
        .replace("ü", "u")
        .replace("ö", "o")
        .replace("ç", "c")
    )


def tokenize(text: str) -> List[str]:
    """Türkçe karakterleri katlayarak küçük harfli kök-benzeri tokenlar üretir."""
    folded = _fold_tr(text or "")
    tokens = _TOKEN_RE.findall(folded)
    result = []
    for tok in tokens:
        if tok in _STOPWORDS or len(tok) < 2:
            continue
        # Basit gövde indirgeme: 6+ karakterli kelimelerin eklerini kırp
        if len(tok) > 6:
            tok = tok[:6]
        result.append(tok)
    return result


@dataclass
class KnowledgeDoc:
    doc_id: str
    title: str
    source: str
    tags: List[str]
    content: str
    path: str = ""
    score: float = 0.0

    def citation(self) -> str:
        return f"{self.title} — {self.source}"

    def snippet(self, max_chars: int = 220) -> str:
        clean = re.sub(r"\s+", " ", self.content).strip()
        if len(clean) <= max_chars:
            return clean
        cut = clean[:max_chars]
        last_dot = cut.rfind(". ")
        return (cut[: last_dot + 1] if last_dot > 60 else cut) + " …"


def _parse_markdown(path: Path) -> Optional[KnowledgeDoc]:
    raw = path.read_text(encoding="utf-8")
    meta: Dict[str, str] = {}
    body = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) == 3:
            header, body = parts[1], parts[2]
            for line in header.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"')
    doc_id = meta.get("id") or path.stem
    title = meta.get("title") or path.stem.replace("_", " ").title()
    source = meta.get("source") or "Aerowear AI Bilgi Tabanı"
    tags = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    return KnowledgeDoc(
        doc_id=doc_id,
        title=title,
        source=source,
        tags=tags,
        content=body.strip(),
        path=str(path),
    )


def load_knowledge_docs(kb_dir: Optional[Path] = None) -> List[KnowledgeDoc]:
    directory = Path(kb_dir) if kb_dir else KB_DIR
    if not directory.exists():
        logger.warning("Bilgi tabanı dizini bulunamadı: %s", directory)
        return []
    docs: List[KnowledgeDoc] = []
    for path in sorted(directory.glob("*.md")):
        try:
            doc = _parse_markdown(path)
            if doc:
                docs.append(doc)
        except Exception as exc:  # pragma: no cover - bozuk dosya koruması
            logger.warning("Bilgi belgesi okunamadı (%s): %s", path.name, exc)
    return docs


class HybridRetriever:
    """BM25 + TF-IDF kosinüs hibrit retriever; isteğe bağlı ChromaDB arka ucu."""

    def __init__(self, kb_dir: Optional[Path] = None, use_chroma: bool = False):
        self.kb_dir = Path(kb_dir) if kb_dir else KB_DIR
        self.docs: List[KnowledgeDoc] = load_knowledge_docs(self.kb_dir)
        self.use_chroma = use_chroma and os.getenv("RAG_USE_CHROMA", "false").lower() == "true"
        self._chroma_collection = None
        self._doc_tokens: List[List[str]] = []
        self._doc_tf: List[Dict[str, float]] = []
        self._df: Dict[str, int] = {}
        self._avgdl: float = 1.0
        self._idf: Dict[str, float] = {}
        self._build_index()
        if self.use_chroma:
            self._try_init_chroma()

    # ---------------- İndeks ----------------
    def _doc_text(self, doc: KnowledgeDoc) -> str:
        return f"{doc.title} {' '.join(doc.tags)} {doc.content}"

    def _build_index(self) -> None:
        self._doc_tokens = [tokenize(self._doc_text(d)) for d in self.docs]
        self._df = {}
        self._doc_tf = []
        for tokens in self._doc_tokens:
            tf: Dict[str, float] = {}
            for tok in tokens:
                tf[tok] = tf.get(tok, 0.0) + 1.0
            self._doc_tf.append(tf)
            for tok in tf:
                self._df[tok] = self._df.get(tok, 0) + 1

        n_docs = max(1, len(self.docs))
        total_len = sum(len(t) for t in self._doc_tokens)
        self._avgdl = total_len / n_docs if n_docs else 1.0
        self._idf = {
            tok: math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            for tok, df in self._df.items()
        }

    def _try_init_chroma(self) -> None:
        try:
            import chromadb  # type: ignore

            client = chromadb.Client()
            collection = client.get_or_create_collection("aerowear_kb")
            if collection.count() == 0 and self.docs:
                collection.add(
                    ids=[d.doc_id for d in self.docs],
                    documents=[self._doc_text(d) for d in self.docs],
                    metadatas=[{"title": d.title, "source": d.source} for d in self.docs],
                )
            self._chroma_collection = collection
            logger.info("ChromaDB bilgi tabanı indeksi hazır (%s belge).", collection.count())
        except Exception as exc:
            logger.warning("ChromaDB başlatılamadı, BM25/TF-IDF kullanılacak: %s", exc)
            self._chroma_collection = None

    # ---------------- Skorlama ----------------
    def _bm25_scores(self, query_tokens: List[str], k1: float = 1.5, b: float = 0.75) -> List[float]:
        scores: List[float] = []
        for tokens, tf in zip(self._doc_tokens, self._doc_tf):
            dl = len(tokens) or 1
            score = 0.0
            for q in query_tokens:
                if q not in tf:
                    continue
                idf = self._idf.get(q, 0.0)
                freq = tf[q]
                score += idf * (freq * (k1 + 1.0)) / (freq + k1 * (1.0 - b + b * dl / self._avgdl))
            scores.append(score)
        return scores

    def _tfidf_cosine_scores(self, query_tokens: List[str]) -> List[float]:
        if not query_tokens:
            return [0.0 for _ in self.docs]
        q_tf: Dict[str, float] = {}
        for tok in query_tokens:
            q_tf[tok] = q_tf.get(tok, 0.0) + 1.0
        q_vec = {tok: (1.0 + math.log(c)) * self._idf.get(tok, 0.0) for tok, c in q_tf.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scores: List[float] = []
        for tf in self._doc_tf:
            dot = 0.0
            for tok, w in tf.items():
                if tok in q_vec:
                    d_w = (1.0 + math.log(w)) * self._idf.get(tok, 0.0)
                    dot += d_w * q_vec[tok]
            d_norm = math.sqrt(
                sum(((1.0 + math.log(c)) * self._idf.get(t, 0.0)) ** 2 for t, c in tf.items())
            ) or 1.0
            scores.append(dot / (q_norm * d_norm))
        return scores

    @staticmethod
    def _normalize(values: List[float]) -> List[float]:
        if not values:
            return []
        mx = max(values)
        if mx <= 0:
            return [0.0 for _ in values]
        return [v / mx for v in values]

    def retrieve(self, query: str, top_k: int = 3, min_score: float = 0.05) -> List[KnowledgeDoc]:
        """Sorguya en yakın 2-4 belgeyi hibrit skorla döndürür."""
        top_k = max(1, min(int(top_k), 6))
        if not self.docs:
            return []
        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        bm25 = self._normalize(self._bm25_scores(query_tokens))
        cosine = self._tfidf_cosine_scores(query_tokens)
        hybrid = [0.65 * bm + 0.35 * cos for bm, cos in zip(bm25, cosine)]

        # ChromaDB opsiyonel destek: skoru hafifçe harmanla (varsa)
        if self._chroma_collection is not None:
            try:
                res = self._chroma_collection.query(query_texts=[query], n_results=min(top_k + 2, len(self.docs)))
                id_to_idx = {d.doc_id: i for i, d in enumerate(self.docs)}
                for rank, doc_id in enumerate((res.get("ids") or [[]])[0]):
                    idx = id_to_idx.get(doc_id)
                    if idx is not None:
                        hybrid[idx] += 0.15 / (rank + 1)
            except Exception as exc:
                logger.warning("ChromaDB sorgusu başarısız, hibrit skor kullanılıyor: %s", exc)

        ranked: List[Tuple[int, float]] = sorted(
            enumerate(hybrid), key=lambda x: x[1], reverse=True
        )
        results: List[KnowledgeDoc] = []
        for idx, score in ranked:
            if score < min_score and results:
                break
            doc = self.docs[idx]
            results.append(
                KnowledgeDoc(
                    doc_id=doc.doc_id,
                    title=doc.title,
                    source=doc.source,
                    tags=list(doc.tags),
                    content=doc.content,
                    path=doc.path,
                    score=round(float(score), 4),
                )
            )
            if len(results) >= top_k:
                break
        return results

    def build_query(
        self,
        temperature: Optional[float] = None,
        feels_like: Optional[float] = None,
        wind_speed: Optional[float] = None,
        precipitation_probability: Optional[float] = None,
        condition_label: str = "",
        outfit_names: Optional[List[str]] = None,
    ) -> str:
        """Hava koşullarından ve seçilen parçalardan retriever sorgusu üretir."""
        parts = ["rüzgâr kumaş termal konfor"]
        if wind_speed is not None:
            parts.append(f"rüzgâr hızı {wind_speed:.0f} km/sa bofor poyraz lodos")
            if wind_speed > 35:
                parts.append("kuvvetli rüzgâr şemsiye güvenlik rüzgâr kesici")
            elif wind_speed >= 25:
                parts.append("rüzgâr kesici dış giyim membran")
        if feels_like is not None:
            parts.append(f"hissedilen sıcaklık {feels_like:.0f} derece wind chill")
        if temperature is not None:
            parts.append(f"sıcaklık {temperature:.0f} derece")
        if precipitation_probability is not None and precipitation_probability >= 50:
            parts.append("yağış yağmur su geçirmezlik")
        if condition_label:
            parts.append(condition_label.lower())
        if outfit_names:
            parts.append(" ".join(outfit_names).lower())
        return " ".join(parts)


_default_retriever: Optional[HybridRetriever] = None


def get_retriever() -> HybridRetriever:
    """Süreç içi tekil (singleton) retriever döndürür."""
    global _default_retriever
    if _default_retriever is None:
        _default_retriever = HybridRetriever()
    return _default_retriever
