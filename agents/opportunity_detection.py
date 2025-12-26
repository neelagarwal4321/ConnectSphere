"""
Opportunity Detection Agent - Ranks contacts by opportunity value.

This version includes a lightweight `rank_contacts` helper used by the FastAPI
endpoints for happy-path scoring of SQLModel Contact rows.
"""

import logging
from typing import Optional, Dict, List, Any
from datetime import datetime

from .models import Contact, OpportunityScore, AgentState

logger = logging.getLogger(__name__)


class OpportunityDetectionAgent:
    """
    Ranks contacts by opportunity value for a given goal.
    """

    def __init__(self, weights: Optional[Dict[str, float]] = None, embedding_client=None, contact_store=None):
        self.weights = weights or {
            "alpha": 0.4,  # Semantic relevance
            "beta": 0.3,   # Relationship strength
            "gamma": 0.2,  # Graph proximity
            "delta": 0.1,  # Recency
        }
        self.embedding_client = embedding_client
        self.contact_store = contact_store

    def compute_recency_score(self, last_interaction: Optional[datetime]) -> float:
        """Score based on recency of last interaction."""
        if not last_interaction:
            return 0.0
        days_ago = (datetime.now() - last_interaction).days
        if days_ago < 7:
            return 1.0
        if days_ago < 30:
            return 0.8
        if days_ago < 90:
            return 0.5
        if days_ago < 180:
            return 0.3
        return 0.1

    def rank_contacts(self, goal_text: str, contacts: List[Any]) -> List[OpportunityScore]:
        """
        Lightweight ranking helper for FastAPI endpoints.
        Accepts SQLModel Contact rows (or dict-like) and returns sorted OpportunityScore list.
        """
        goal_lower = (goal_text or "").lower()
        scored: List[OpportunityScore] = []

        for c in contacts:
            contact_id = getattr(c, "id", None) or getattr(c, "contact_id", "unknown")
            name = getattr(c, "name", str(contact_id))
            headline = getattr(c, "headline", "") or ""
            company = getattr(c, "company", "") or ""
            notes = getattr(c, "notes", "") or ""
            strength_score = float(getattr(c, "strength_score", 0.2) or 0.2)

            text_blob = " ".join([headline, company, notes]).lower()
            semantic_score = 0.8 if goal_lower and goal_lower.split()[0] in text_blob else 0.5
            graph_score = 0.3  # Placeholder until graph integration
            recency_score = self.compute_recency_score(getattr(c, "last_interaction", None))

            total_score = (
                self.weights["alpha"] * semantic_score
                + self.weights["beta"] * strength_score
                + self.weights["gamma"] * graph_score
                + self.weights["delta"] * recency_score
            )

            reasons = []
            if semantic_score > 0.6:
                reasons.append("Matches campaign keywords")
            if company:
                reasons.append(f"At {company}")
            if not reasons:
                reasons.append("General networking lead")

            scored.append(
                OpportunityScore(
                    contact_id=contact_id,
                    contact_name=name,
                    total_score=total_score,
                    semantic_score=semantic_score,
                    strength_score=strength_score,
                    graph_score=graph_score,
                    recency_score=recency_score,
                    explanation="; ".join(reasons),
                    evidence=[headline or company or "Profile match"],
                )
            )

        scored.sort(key=lambda s: s.total_score, reverse=True)
        return scored

    def __call__(self, state: AgentState) -> AgentState:
        """Original state-machine entry point retained for compatibility."""
        logger.info("Opportunity Detection Agent: Starting...")
        try:
            contacts = state["contacts"]
            goal = state.get("campaign_goal", "")
            ranked = self.rank_contacts(goal_text=goal, contacts=contacts)
            return {**state, "ranked_opportunities": ranked, "next_action": "await_selection"}
        except Exception as e:
            logger.error(f"Opportunity Detection Agent failed: {e}")
            return {
                **state,
                "ranked_opportunities": [],
                "next_action": "error",
                "errors": state.get("errors", []) + [f"OpportunityDetectionAgent: {str(e)}"],
            }
