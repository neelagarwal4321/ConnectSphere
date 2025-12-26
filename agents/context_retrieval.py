"""
Context Retrieval Agent - collects lightweight context for outreach.
"""

import logging
from dataclasses import dataclass
from typing import List, Dict, Optional, Any
from datetime import datetime

from .models import Contact as AgentContact, AgentState

logger = logging.getLogger(__name__)


@dataclass
class UserProfile:
    user_id: str
    name: str
    headline: Optional[str] = None
    interests: List[str] = None
    skills: List[str] = None
    location: Optional[str] = None

    def __post_init__(self):
        self.interests = self.interests or []
        self.skills = self.skills or []


@dataclass
class ContactContext:
    contact_id: str
    name: str
    company: Optional[str] = None
    headline: Optional[str] = None
    notes: Optional[str] = None


@dataclass
class RetrievedContext:
    user_profile: UserProfile
    contact_context: ContactContext
    goal_text: str
    evidence_snippets: List[str]


class ContextRetrievalAgent:
    """
    Retrieves relevant context for outreach message generation.
    """

    def __init__(self, contact_store=None, interaction_store=None, graph_client=None, activity_store=None):
        self.contact_store = contact_store
        self.interaction_store = interaction_store
        self.graph_client = graph_client
        self.activity_store = activity_store

    def retrieve(self, user_id: str, contact_id: str, goal_text: str) -> RetrievedContext:
        """
        Lightweight retrieval used by the FastAPI endpoint.
        """
        # Pull user + contact info from the provided store if available.
        user_profile_data = self.contact_store.get_user_profile(int(user_id)) if self.contact_store else {}
        contact_data = self.contact_store.get_contact(int(contact_id)) if self.contact_store else {}

        user_profile = UserProfile(
            user_id=str(user_profile_data.get("id", user_id)),
            name=user_profile_data.get("name", "User"),
            headline=user_profile_data.get("headline"),
            interests=user_profile_data.get("interests", []),
            skills=user_profile_data.get("skills", []),
            location=user_profile_data.get("location"),
        )

        contact_ctx = ContactContext(
            contact_id=str(contact_data.get("id", contact_id)),
            name=contact_data.get("name", "Contact"),
            company=contact_data.get("company"),
            headline=contact_data.get("headline"),
            notes=contact_data.get("notes"),
        )

        evidence = []
        if contact_ctx.company:
            evidence.append(f"Works at {contact_ctx.company}")
        if contact_ctx.headline:
            evidence.append(contact_ctx.headline)
        if goal_text:
            evidence.append(f"Goal: {goal_text}")

        return RetrievedContext(
            user_profile=user_profile,
            contact_context=contact_ctx,
            goal_text=goal_text,
            evidence_snippets=evidence,
        )

    def __call__(self, state: AgentState) -> AgentState:
        """Retained for compatibility with orchestrator."""
        logger.info("Context Retrieval Agent: Starting...")
        try:
            selected_contact_id = state.get("selected_contact_id")
            if not selected_contact_id:
                return {**state, "next_action": "generate_outreach"}

            contact = next((c for c in state["contacts"] if c.id == selected_contact_id), None)
            if not contact:
                raise ValueError(f"Contact {selected_contact_id} not found")

            user_profile = {
                "name": "User",
                "skills": [],
                "interests": [],
                "headline": "",
                "location": None,
            }

            context = {
                "contact": contact,
                "mutual_connections": [],
                "shared_projects": [],
                "common_interests": [],
                "recent_activity": [],
                "user_profile": user_profile,
            }

            return {
                **state,
                "retrieved_context": {**state.get("retrieved_context", {}), "outreach_context": context},
                "next_action": "generate_outreach",
            }
        except Exception as e:
            logger.error(f"Context Retrieval Agent failed: {e}")
            return {
                **state,
                "next_action": "error",
                "errors": state.get("errors", []) + [f"ContextRetrievalAgent: {str(e)}"],
            }
