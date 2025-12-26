from dataclasses import dataclass, field
from typing import List, Dict, Any, Protocol, Optional
from datetime import datetime
import numpy as np


class EmbeddingClient(Protocol):
    """
    Minimal interface for any embedding backend (sentence-transformers,
    OpenAI embeddings, etc.).
    """

    def embed(self, texts: List[str]) -> List[List[float]]:
        ...


class EventStore(Protocol):
    """
    Persistence interface for events.
    """

    def list_events(
        self,
        location: Optional[str],
        date_range: Dict[str, datetime],
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Return raw event dicts with at least:
        - id, title, description, location
        - optional: attendance_quality_score (0–1)
        """
        ...


@dataclass
class Event:
    id: str
    title: str
    description: str
    location: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EventRecommendation:
    event: Event
    relevance_score: float
    attendance_quality_score: float
    expected_value: float
    reasons: List[str]


class EventRecommenderAgent:
    """
    Recommends events, meetups, conferences, etc. based on:
    - Embedding similarity between event description and user profile / goals
    - Attendance quality or organizer / crowd quality score
    """

    def __init__(self, embedding_client: EmbeddingClient, event_store: EventStore):
        self.embedding_client = embedding_client
        self.event_store = event_store

    @staticmethod
    def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        if a.size == 0 or b.size == 0:
            return 0.0
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        if denom == 0.0:
            return 0.0
        return float(np.dot(a, b) / denom)

    @staticmethod
    def _build_user_text(user_profile: Dict[str, Any]) -> str:
        parts = [
            user_profile.get("headline", ""),
            " ".join(user_profile.get("skills", [])),
            " ".join(user_profile.get("interests", [])),
            " ".join(user_profile.get("goals", [])),
        ]
        return " ".join(p for p in parts if p)

    def recommend(
        self,
        user_profile: Dict[str, Any],
        date_range: Dict[str, datetime],
        top_k: int = 10,
    ) -> List[EventRecommendation]:
        """
        Args:
            user_profile: dict with keys like 'headline', 'skills', 'interests',
                          'goals', 'location'
            date_range: {'start': datetime, 'end': datetime}
            top_k: max recommendations to return
        """
        raw_events = self.event_store.list_events(
            location=user_profile.get("location"),
            date_range=date_range,
            limit=200,
        )

        if not raw_events:
            return []

        events: List[Event] = [
            Event(
                id=e["id"],
                title=e["title"],
                description=e.get("description", ""),
                location=e.get("location", ""),
                metadata=e,
            )
            for e in raw_events
        ]

        user_text = self._build_user_text(user_profile)
        texts = [user_text] + [f"{ev.title}. {ev.description}" for ev in events]
        embeddings = self.embedding_client.embed(texts)

        user_emb = np.array(embeddings[0])
        event_embs = [np.array(vec) for vec in embeddings[1:]]

        recommendations: List[EventRecommendation] = []

        for ev, emb in zip(events, event_embs):
            relevance = self._cosine_similarity(user_emb, emb)
            attendance_quality = float(
                ev.metadata.get("attendance_quality_score", 0.5)
            )
            expected_value = relevance * attendance_quality

            reasons = [
                f"Relevance to your profile: {relevance:.2f}",
                f"Attendance quality score: {attendance_quality:.2f}",
            ]

            recommendations.append(
                EventRecommendation(
                    event=ev,
                    relevance_score=relevance,
                    attendance_quality_score=attendance_quality,
                    expected_value=expected_value,
                    reasons=reasons,
                )
            )

        recommendations.sort(key=lambda r: r.expected_value, reverse=True)
        return recommendations[:top_k]
