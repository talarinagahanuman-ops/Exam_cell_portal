import hashlib
import math
import re
from typing import Iterable

import numpy as np
from django.db import transaction

from apps.chatbot.models import DocumentChunk
from apps.documents.models import OfficialDocument
from apps.documents.services import extract_text_from_document

EMBEDDING_DIM = 256
STOPWORDS = {
    "the", "is", "in", "at", "of", "on", "a", "an", "and", "or", "to", "for",
    "what", "when", "where", "how", "who", "which", "are", "was", "were", "be",
    "this", "that", "with", "from", "by", "as", "it", "my", "me", "i", "do", "does",
    "can", "will", "about", "if", "have", "has", "any",
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def chunk_text(text: str, chunk_size: int = 650, overlap: int = 120) -> list[str]:
    """Split document text into overlapping semantic chunks."""
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            # Try breaking at sentence or word boundary
            period = cleaned.rfind(". ", start + chunk_size // 2, end)
            if period != -1:
                end = period + 1
            else:
                space = cleaned.rfind(" ", start + chunk_size // 2, end)
                if space != -1:
                    end = space
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks


def compute_local_embedding(text: str) -> list[float]:
    """Deterministic normalized hashed unigram+bigram vector for offline/fallback RAG."""
    vec = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    tokens = tokenize(text)
    if not tokens:
        return vec.tolist()

    features: list[str] = list(tokens)
    features.extend(f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1))

    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:2], "big") % EMBEDDING_DIM
        sign = 1.0 if (digest[2] % 2 == 0) else -1.0
        vec[idx] += sign

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return [round(float(x), 6) for x in vec]


def cosine_similarity(a: Iterable[float], b: Iterable[float]) -> float:
    va = np.asarray(list(a), dtype=np.float32)
    vb = np.asarray(list(b), dtype=np.float32)
    if va.size == 0 or vb.size == 0 or va.shape != vb.shape:
        return 0.0
    na = float(np.linalg.norm(va))
    nb = float(np.linalg.norm(vb))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(np.dot(va, vb) / (na * nb))


@transaction.atomic
def index_document(document: OfficialDocument) -> int:
    """Extract text if missing, chunk it, compute embeddings, and store DocumentChunks."""
    DocumentChunk.objects.filter(document=document).delete()

    if document.published_status != OfficialDocument.Status.PUBLISHED:
        return 0

    text = (document.extracted_text or "").strip()
    if not text and document.file:
        text = extract_text_from_document(document)
        if text:
            OfficialDocument.objects.filter(pk=document.pk).update(extracted_text=text)

    chunks = chunk_text(text)
    objs = [
        DocumentChunk(
            document=document,
            chunk_index=idx,
            content=chunk,
            embedding=compute_local_embedding(chunk),
        )
        for idx, chunk in enumerate(chunks)
    ]
    DocumentChunk.objects.bulk_create(objs)
    return len(objs)


def reindex_all_documents() -> int:
    total = 0
    for doc in OfficialDocument.objects.all():
        total += index_document(doc)
    return total


def retrieve_relevant_chunks(query: str, top_k: int = 4, min_score: float = 0.14) -> list[dict]:
    """Hybrid vector cosine + lexical overlap retrieval over published official documents."""
    query_tokens = set(tokenize(query))
    if not query_tokens:
        return []

    query_vec = compute_local_embedding(query)
    chunks = DocumentChunk.objects.select_related("document").filter(
        document__published_status=OfficialDocument.Status.PUBLISHED
    )

    scored = []
    for chunk in chunks:
        vec_score = cosine_similarity(query_vec, chunk.embedding)
        chunk_tokens = set(tokenize(chunk.content))
        title_tokens = set(tokenize(chunk.document.title))
        overlap = len(query_tokens & chunk_tokens) / max(1, math.sqrt(len(query_tokens) * max(1, len(chunk_tokens))))
        title_boost = 0.15 if (query_tokens & title_tokens) else 0.0
        combined = (0.55 * max(0.0, vec_score)) + (0.45 * overlap) + title_boost
        if combined >= min_score:
            scored.append(
                {
                    "document_id": chunk.document_id,
                    "title": chunk.document.title,
                    "version": chunk.document.version,
                    "category": chunk.document.get_category_display(),
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "score": round(combined, 4),
                }
            )

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]
