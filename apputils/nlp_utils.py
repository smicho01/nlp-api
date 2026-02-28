import os
import logging
from functools import lru_cache
from typing import List

from transformers import pipeline
from sentence_transformers import SentenceTransformer


logger = logging.getLogger(__name__)

LANG_CONFIDENCE_THRESHOLD = float(os.getenv("LANG_CONFIDENCE_THRESHOLD", "0.5"))
TOXICITY_SCORE_THRESHOLD = float(os.getenv("TOXICITY_SCORE_THRESHOLD", "0.8"))
CHECK_TOXICITY_DEFAULT = os.getenv("CHECK_TOXICITY_DEFAULT", "true").lower() in ("true", "1", "yes")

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
    sample = text[:512]
    result = get_lang_identifier()(sample)
    label = result[0]["label"]
    score = result[0]["score"]
    logger.debug("Language | label=%s | score=%.4f", label, score)
    return label == "en" and score > LANG_CONFIDENCE_THRESHOLD


def check_text(text: str, check_toxicity: bool = None) -> bool:
    if check_toxicity is None:
        check_toxicity = CHECK_TOXICITY_DEFAULT
    
    logger.info("check_text | preview=%r | check_toxicity=%s", text[:80], check_toxicity)

    if not is_english(text):
        logger.info("check_text → rejected (non-English)")
        return False

    if not check_toxicity:
        logger.info("check_text → passed (toxicity check skipped)")
        return True

    result = get_toxicity_classifier()(text)
    label = result[0]["label"].lower()
    score = result[0]["score"]

    logger.debug("Toxicity | label=%s | score=%.4f", label, score)

    if label == "toxic" and score > TOXICITY_SCORE_THRESHOLD:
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
    toxicity = score if label == "toxic" else 1.0 - score
    logger.info("Toxicity score | label=%s | raw_score=%.4f | toxicity=%.4f", label, score, toxicity)
    return toxicity

def warm_cache():
    """Pre-load all models on startup to avoid cold starts"""
    logger.info("Pre-warming model cache...")
    try:
        get_embedding_model()
        logger.info("✓ Embedding model loaded")
        get_lang_identifier()
        logger.info("✓ Language detector loaded")
        get_toxicity_classifier()
        logger.info("✓ Toxicity classifier loaded")
        logger.info("Model cache warmed up - ready for requests")
    except Exception as e:
        logger.error("Error warming cache: %s", e)


# Pre-warm on module import
warm_cache()
