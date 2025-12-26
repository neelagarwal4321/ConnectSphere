from typing import List, Dict, Any

from .profile_parsing import ProfileParsingAgent
from .embedding_generator import EmbeddingGeneratorAgent
from .graph_builder import GraphBuilderAgent
from .opportunity_detection import OpportunityDetectionAgent
from .context_retrieval import ContextRetrievalAgent
from .outreach_generation import OutreachGenerationAgent
from .followup_lifecycle import FollowupLifecycleAgent
from .event_recommender import EventRecommenderAgent
from .analytics_agent import AnalyticsAgent


class Orchestrator:
    """
    High‑level orchestration over all agents.
    """

    def __init__(
        self,
        profile_parser: ProfileParsingAgent,
        embedding_generator: EmbeddingGeneratorAgent,
        graph_builder: GraphBuilderAgent,
        opportunity_agent: OpportunityDetectionAgent,
        context_agent: ContextRetrievalAgent,
        outreach_agent: OutreachGenerationAgent,
        followup_agent: FollowupLifecycleAgent,
        event_agent: EventRecommenderAgent,
        analytics_agent: AnalyticsAgent,
    ):
        self.profile_parser = profile_parser
        self.embedding_generator = embedding_generator
        self.graph_builder = graph_builder
        self.opportunity_agent = opportunity_agent
        self.context_agent = context_agent
        self.outreach_agent = outreach_agent
        self.followup_agent = followup_agent
        self.event_agent = event_agent
        self.analytics_agent = analytics_agent

    def run_contact_ingestion(self, user_id: str, raw_contacts: List[Dict[str, Any]]):
        enriched = self.profile_parser.parse_contacts(raw_contacts)
        self.graph_builder.update_graph(user_id=user_id, contacts=enriched)
        texts = [c["headline"] or "" for c in enriched]
        _ = self.embedding_generator.generate_embeddings(texts)
        return enriched

    def run_campaign_opportunity_scan(self, user_id: str, goal_text: str):
        return self.opportunity_agent.rank_for_goal(user_id=user_id, goal_text=goal_text)

    def run_generate_outreach(self, user_id: str, contact_id: str, goal_text: str):
        ctx = self.context_agent.retrieve(user_id=user_id, contact_id=contact_id, goal_text=goal_text)
        return self.outreach_agent.generate_outreach(ctx)

    def run_daily_followups(self, user_profile: Dict[str, Any]):
        return self.followup_agent.generate_reminders(user_profile=user_profile)

    def run_event_recommendations(self, user_profile: Dict[str, Any], date_range: Dict[str, Any]):
        return self.event_agent.recommend(user_profile=user_profile, date_range=date_range)

    def summarize_user(self, user_id: str):
        return self.analytics_agent.summarize_user(user_id)
