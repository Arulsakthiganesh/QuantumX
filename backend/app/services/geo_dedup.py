"""
Reusable GPS + Semantic Issue Deduplication Service
---------------------------------------------------
1. Same Location (Haversine <= 100m) + Same Issue -> Group under Master Ticket & increment total_count.
2. Different Location (> 100m) + Same Issue -> Separate Master Tickets.
3. Same Location (<= 100m) + Different Issue -> Separate Master Tickets.
"""
import math
import re
from typing import Optional, Tuple, List, Dict, Any
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from app.services.ai_engine import ai_engine

EARTH_RADIUS_METERS = 6371000.0
DEFAULT_DISTANCE_THRESHOLD_METERS = 100.0
DEFAULT_ISSUE_SIMILARITY_THRESHOLD = 0.42


def haversine_distance_meters(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    """Calculate great-circle distance in meters between two GPS coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_METERS * c


def _token_jaccard(text1: str, text2: str) -> float:
    tokens1 = set(re.findall(r"[a-z0-9]+", text1.lower()))
    tokens2 = set(re.findall(r"[a-z0-9]+", text2.lower()))
    if not tokens1 or not tokens2:
        return 0.0
    return len(tokens1 & tokens2) / len(tokens1 | tokens2)


def compute_issue_similarity(text1: str, text2: str) -> float:
    """
    Compute semantic/text similarity between two petitions using the active
    AI embedding backend (SentenceTransformer or TF-IDF), with a lightweight
    token Jaccard fallback if embeddings are zeroed.
    """
    emb1 = ai_engine.compute_embedding(text1)
    emb2 = ai_engine.compute_embedding(text2)

    norm1 = float(np.linalg.norm(emb1))
    norm2 = float(np.linalg.norm(emb2))
    if norm1 > 0 and norm2 > 0:
        sim = float(cosine_similarity(emb1.reshape(1, -1), emb2.reshape(1, -1))[0][0])
        return max(0.0, min(1.0, sim))

    return _token_jaccard(text1, text2)


def find_matching_master_ticket(
    issue_text: str,
    latitude: Optional[float],
    longitude: Optional[float],
    master_candidates: List[Dict[str, Any]],
    distance_threshold_m: float = DEFAULT_DISTANCE_THRESHOLD_METERS,
    similarity_threshold: float = DEFAULT_ISSUE_SIMILARITY_THRESHOLD,
) -> Optional[Dict[str, Any]]:
    """
    Compare an incoming petition against existing Master Tickets.
    Returns the best matching master ticket dict with distance_meters and similarity_score
    only when BOTH GPS distance <= distance_threshold_m AND issue similarity >= similarity_threshold.
    """
    if latitude is None or longitude is None or not master_candidates:
        return None

    best_match: Optional[Dict[str, Any]] = None
    best_sim = -1.0

    for cand in master_candidates:
        c_lat = cand.get("latitude")
        c_lon = cand.get("longitude")
        if c_lat is None or c_lon is None:
            continue

        dist_m = haversine_distance_meters(latitude, longitude, c_lat, c_lon)
        if dist_m > distance_threshold_m:
            continue

        sim = compute_issue_similarity(issue_text, cand["text"])
        if sim >= similarity_threshold and sim > best_sim:
            best_sim = sim
            best_match = {
                "master_id": cand["id"],
                "petition_code": cand.get("petition_code"),
                "distance_meters": round(dist_m, 2),
                "similarity_score": round(sim, 4),
            }

    return best_match
