"""Tag suggestion pipeline (keyword baseline + optional Gemini enhancement)."""
from __future__ import annotations

import logging
import unicodedata
from typing import Dict, List, Optional

import config  # noqa: F401 - ensures repo root is on sys.path
from contracts.schemas import TAGS, Tag

logger = logging.getLogger(__name__)

# Bilingual (EN + RO) keywords mapped to every Tag in contracts/schemas.py TAGS
_TAG_KEYWORDS: Dict[str, List[str]] = {
    "music": ["music", "muzica", "song", "piesa", "dj", "track", "audio", "beat", "album", "artist", "singer", "band", "sound", "sunet"],
    "festival": ["festival", "beach please", "untold", "neversea", "electric castle", "summer well", "stage", "scena", "lineup", "crowd", "multime", "mainstage", "pass"],
    "nightlife": ["nightlife", "club", "party", "petrecere", "afterparty", "noapte", "night", "bar", "drinks", "rave", "rooftop"],
    "concerts": ["concert", "concerte", "concerts", "live", "tour", "turneu", "show", "arena", "encore", "gig", "tickets", "bilete"],
    "lifestyle": ["lifestyle", "vlog", "daily", "routine", "day in the life", "morning", "weekend", "vibe", "viata", "zi cu mine"],
    "fashion": ["fashion", "outfit", "ootd", "style", "tinuta", "moda", "haine", "streetwear", "sneakers", "brand", "lookbook"],
    "beauty": ["beauty", "makeup", "machiaj", "skincare", "cosmetics", "frumusete", "parfum", "perfume", "hair", "glam"],
    "fitness": ["fitness", "gym", "sala", "workout", "antrenament", "protein", "run", "alergare", "marathon", "cardio", "health"],
    "sports": ["sports", "sport", "fotbal", "football", "soccer", "basket", "tennis", "match", "meci", "race", "championship", "stadium"],
    "food": ["food", "mancare", "restaurant", "recipe", "reteta", "cafe", "coffee", "cafea", "drink", "bautura", "energy drink", "taste", "gust", "burger", "pizza", "street food"],
    "travel": ["travel", "calatorie", "vacanta", "vacation", "trip", "roadtrip", "hotel", "beach", "plaja", "munte", "city break", "flight"],
    "tech": ["tech", "tehnologie", "gadget", "phone", "telefon", "app", "aplicatie", "ai", "software", "laptop", "camera", "review"],
    "gaming": ["gaming", "game", "joc", "jocuri", "esports", "stream", "twitch", "console", "playstation", "pc", "valorant", "cs2"],
    "comedy": ["comedy", "comedie", "funny", "amuzant", "meme", "gluma", "sketch", "standup", "prank", "lol", "humor"],
    "students": ["students", "studenti", "student", "campus", "universitate", "university", "facultate", "erasmus", "dorm", "camin"],
    "family": ["family", "familie", "kids", "copii", "parents", "parinti", "home", "acasa", "weekend cu familia"],
}


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def suggest_tags_keyword(
    title: str,
    description: str,
    target_audience: Optional[str] = None,
    max_tags: int = 5,
) -> List[Tag]:
    """Deterministically rank valid TAGS from title, description, and targetAudience."""
    corpus = _normalize(" ".join(filter(None, [title, description, target_audience])))
    scores: List[tuple[int, int, str]] = []
    for idx, tag in enumerate(TAGS):
        keywords = _TAG_KEYWORDS.get(tag, [tag])
        hits = sum(1 for kw in keywords if _normalize(kw) in corpus)
        if _normalize(tag) in corpus:
            hits += 2
        if hits > 0:
            scores.append((hits, -idx, tag))

    scores.sort(reverse=True)
    selected: List[Tag] = [tag for _, _, tag in scores[:max_tags]]  # type: ignore[misc]
    if not selected:
        return ["festival", "music"]
    return selected


async def suggest_tags(
    title: str,
    description: str,
    target_audience: Optional[str] = None,
) -> List[Tag]:
    """Suggest campaign tags from contracts.schemas.TAGS (LLM when enabled, keyword fallback)."""
    settings = config.get_settings()
    if settings.mock_ai or not settings.gemini_api_key:
        return suggest_tags_keyword(title, description, target_audience)

    try:
        from adapters.gemini_adapter import suggest_tags_llm

        llm_tags = await suggest_tags_llm(
            title=title,
            description=description,
            target_audience=target_audience,
        )
        valid: List[Tag] = []
        for tag in llm_tags:
            if tag in TAGS and tag not in valid:
                valid.append(tag)  # type: ignore[arg-type]
        if valid:
            return valid[:5]
    except Exception as exc:
        logger.warning("Gemini suggest_tags failed, falling back to keywords: %s", exc)

    return suggest_tags_keyword(title, description, target_audience)
