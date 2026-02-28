import logging
import os
from functools import lru_cache
from typing import List

import requests
from transformers import pipeline
from sentence_transformers import SentenceTransformer


logger = logging.getLogger(__name__)

# ── Ollama config (embeddings only) ──────────────────────────────────────────
OLLAMA_BASE_URL        = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_EMBED_MODEL     = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_TIMEOUT_CONNECT = float(os.getenv("OLLAMA_TIMEOUT_CONNECT", "3"))
OLLAMA_TIMEOUT_READ    = float(os.getenv("OLLAMA_TIMEOUT_READ", "30"))


class EmbeddingError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _get_http_session() -> requests.Session:
    return requests.Session()

@lru_cache(maxsize=1)
def get_embedding_model():
    logger.info("Loading embedding model...")
    return SentenceTransformer("sentence-transformers/all-mpnet-base-v2")


def generate_embedding(text: str) -> List[float]:
    if not isinstance(text, str) or not text.strip():
        logger.warning("generate_embedding: empty text — returning []")
        return []

    logger.info("Generating embedding | text_len=%d", len(text))
    model = get_embedding_model()
    embedding = model.encode(text).tolist()
    logger.info("Embedding OK | dimensions=%d", len(embedding))
    return embedding

# ── HuggingFace local models: classification ──────────────────────────────────
@lru_cache(maxsize=1)
def get_lang_identifier():
    logger.info("Loading language detection model...")
    return pipeline("text-classification", model="papluca/xlm-roberta-base-language-detection")


@lru_cache(maxsize=1)
def get_toxicity_classifier():
    logger.info("Loading toxicity classifier...")
    return pipeline("text-classification", model="unitary/toxic-bert")


def is_english(text: str) -> bool:
    if not text or not text.strip():
        return False
    # Truncate to first 512 chars — model works better on shorter text
    sample = text[:512]
    result = get_lang_identifier()(sample)
    label = result[0]["label"]
    score = result[0]["score"]
    logger.debug("Language | label=%s | score=%.4f", label, score)
    # Accept english with lower confidence threshold
    return label == "en" and score > 0.5


def check_text(text: str) -> bool:
    logger.info("check_text | preview=%r", text[:80])

    if not is_english(text):
        logger.info("check_text → rejected (non-English)")
        return False

    result = get_toxicity_classifier()(text)
    label = result[0]["label"].lower()
    score = result[0]["score"]

    logger.debug("Toxicity | label=%s | score=%.4f", label, score)

    # toxic-bert: label=toxic means it thinks it's toxic, score is confidence
    # Only reject if BOTH label is toxic AND confidence is high
    if label == "toxic" and score > 0.8:
        logger.warning("check_text → rejected | label=%s | score=%.4f", label, score)
        return False

    logger.info("check_text → passed | label=%s | score=%.4f", label, score)
    return True


def get_text_toxicity_score(text: str) -> float:
    if not text or not text.strip():
        return 0.0
    result = get_toxicity_classifier()(text)
    label = result[0]["label"].lower()
    score = float(result[0]["score"])
    # Normalize: if label is toxic, score is toxicity. If not_toxic, invert it.
    toxicity = score if label == "toxic" else 1.0 - score
    logger.info("Toxicity score | label=%s | raw_score=%.4f | toxicity=%.4f", label, score, toxicity)
    return toxicity
