from fastapi import Depends
from sqlmodel import Session, select

from .database import get_session, User, Contact
from agents.opportunity_detection import OpportunityDetectionAgent
from agents.context_retrieval import ContextRetrievalAgent
from agents.outreach_generation import OutreachGenerationAgent
from agents.privacy_compliance import PrivacyComplianceAgent
from agents.event_recommender import EventRecommenderAgent


class InMemoryContactStore:
    """Simple DB-backed contact store for demo/testing."""

    def __init__(self, session: Session):
        self.session = session

    def get_user_profile(self, user_id: int):
        user = self.session.get(User, user_id)
        return {
            "id": user.id,
            "name": user.name,
            "headline": user.headline,
            "interests": [],
            "skills": [],
            "goals": [],
            "location": None,
        }

    def get_contact(self, contact_id: int):
        c = self.session.get(Contact, contact_id)
        return {
            "id": c.id,
            "name": c.name,
            "email": c.email,
            "headline": c.headline,
            "company": c.company,
            "location": c.location,
            "notes": c.notes,
        }

    def list_contacts_for_user(self, user_id: int):
        return self.session.exec(select(Contact).where(Contact.user_id == user_id)).all()


class DummyInteractionStore:
    def get_recent_interactions(self, user_id: int, contact_id: int, limit: int = 10):
        return []

    def list_contacts_with_last_interaction(self, user_id: int):
        return []


class DummyGraphClient:
    def get_mutual_connections(self, user_id: int, contact_id: int):
        return []

    def get_shared_projects(self, user_id: int, contact_id: int):
        return []


class DummyActivityStore:
    def get_recent_public_activity(self, contact):
        return []


class SimpleEmbeddingClient:
    """Deterministic lightweight embedding stub for local tests."""

    def embed(self, texts):
        # Return small numeric vectors based on string length to keep scoring deterministic.
        return [[len(t) % 10, (len(t) // 10) % 10] for t in texts]


class DummyLLMClient:
    def generate(self, prompt: str, max_tokens: int = 512) -> str:
        # Very naive fallback - replace with real LLM later.
        import json

        return json.dumps(
            {
                "variant_short": {
                    "subject": "Quick hello",
                    "body": "Hi, just wanted to quickly connect based on our shared interests.",
                },
                "variant_long": {
                    "subject": "Connecting about opportunities",
                    "body": "Hi, I've been following your work and would love to connect and learn more about your experience.",
                },
                "confidence": 0.7,
            }
        )


class DummyEventStore:
    def list_events(self, location, date_range, limit=100):
        return []


def get_contact_store(session: Session = Depends(get_session)):
    return InMemoryContactStore(session)


def get_interaction_store():
    return DummyInteractionStore()


def get_graph_client():
    return DummyGraphClient()


def get_activity_store():
    return DummyActivityStore()


def get_embedding_client():
    return SimpleEmbeddingClient()


def get_llm_client():
    return DummyLLMClient()


def get_event_store():
    return DummyEventStore()


def get_opportunity_agent(
    embedding_client=Depends(get_embedding_client),
    contact_store=Depends(get_contact_store),
):
    return OpportunityDetectionAgent(embedding_client=embedding_client, contact_store=contact_store)


def get_context_agent(
    contact_store=Depends(get_contact_store),
    interaction_store=Depends(get_interaction_store),
    graph_client=Depends(get_graph_client),
    activity_store=Depends(get_activity_store),
):
    return ContextRetrievalAgent(
        contact_store=contact_store,
        interaction_store=interaction_store,
        graph_client=graph_client,
        activity_store=activity_store,
    )


def get_outreach_agent(llm_client=Depends(get_llm_client)):
    return OutreachGenerationAgent(llm_client=llm_client)


def get_compliance_agent():
    return PrivacyComplianceAgent()


def get_event_recommender(
    embedding_client=Depends(get_embedding_client),
    event_store=Depends(get_event_store),
):
    return EventRecommenderAgent(embedding_client=embedding_client, event_store=event_store)
