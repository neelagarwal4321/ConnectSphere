from dataclasses import dataclass
from typing import Dict, Any, List
from datetime import datetime
import math


@dataclass
class NetworkMetrics:
    total_contacts: int
    strong_ties: int
    weak_ties: int
    outreach_sent: int
    outreach_replied: int
    response_rate: float
    average_response_latency_hours: float


@dataclass
class CampaignMetrics:
    campaign_id: str
    sent: int
    replied: int
    response_rate: float
    next_step_conversions: int
    conversion_rate: float


class AnalyticsAgent:
    """
    Aggregates stats and provides simple metrics used by dashboard & experiments.
    """

    def __init__(self, contact_store, outreach_store, event_store):
        """
        Args:
            contact_store: exposes get_contacts(user_id)
            outreach_store: exposes list_outreach_events(user_id) with status, timestamps
            event_store: exposes list_event_engagement(user_id)
        """
        self.contact_store = contact_store
        self.outreach_store = outreach_store
        self.event_store = event_store

    def compute_network_metrics(self, user_id: str) -> NetworkMetrics:
        contacts = self.contact_store.get_contacts(user_id)

        strong = sum(1 for c in contacts if c.get("strength_score", 0) >= 0.7)
        weak = len(contacts) - strong

        outreach_events = self.outreach_store.list_outreach_events(user_id=user_id)

        sent = sum(1 for e in outreach_events if e["type"] == "sent")
        replied_events = [e for e in outreach_events if e["type"] == "reply"]

        replied = len(replied_events)

        response_rate = (replied / sent) if sent > 0 else 0.0

        latencies: List[float] = []
        for e in replied_events:
            if e.get("replied_at") and e.get("sent_at"):
                delta = e["replied_at"] - e["sent_at"]
                latencies.append(delta.total_seconds() / 3600.0)

        avg_latency = float(sum(latencies) / len(latencies)) if latencies else math.nan

        return NetworkMetrics(
            total_contacts=len(contacts),
            strong_ties=strong,
            weak_ties=weak,
            outreach_sent=sent,
            outreach_replied=replied,
            response_rate=response_rate,
            average_response_latency_hours=avg_latency,
        )

    def compute_campaign_metrics(self, campaign_id: str) -> CampaignMetrics:
        events = self.outreach_store.list_campaign_events(campaign_id=campaign_id)

        sent = sum(1 for e in events if e["type"] == "sent")
        replied = sum(1 for e in events if e["type"] == "reply")
        response_rate = (replied / sent) if sent > 0 else 0.0

        next_step_conversions = sum(
            1 for e in events if e["type"] == "next_step"
        )
        conversion_rate = (
            (next_step_conversions / sent) if sent > 0 else 0.0
        )

        return CampaignMetrics(
            campaign_id=campaign_id,
            sent=sent,
            replied=replied,
            response_rate=response_rate,
            next_step_conversions=next_step_conversions,
            conversion_rate=conversion_rate,
        )

    def summarize_user(self, user_id: str) -> Dict[str, Any]:
        """
        Convenience method to pack metrics in a dashboard-friendly dict.
        """
        net = self.compute_network_metrics(user_id)
        return {
            "total_contacts": net.total_contacts,
            "strong_ties": net.strong_ties,
            "weak_ties": net.weak_ties,
            "outreach_sent": net.outreach_sent,
            "outreach_replied": net.outreach_replied,
            "response_rate": net.response_rate,
            "average_response_latency_hours": net.average_response_latency_hours,
        }
    