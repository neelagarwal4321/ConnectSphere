from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta


@dataclass
class FollowupReminder:
    contact_id: str
    user_id: str
    due_at: datetime
    reason: str
    suggested_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class FollowupLifecycleAgent:
    """
    Maintains relationships:
    - Identifies stale contacts
    - Generates reminders and suggested messages
    """

    def __init__(
        self,
        interaction_store,
        outreach_store,
        content_suggester,
        default_inactive_days: int = 90,
    ):
        """
        Args:
            interaction_store: exposes list_contacts_with_last_interaction(user_id)
            outreach_store: exposes get_open_outreach_threads(user_id)
            content_suggester: exposes suggest_content(user_profile, contact_profile)
        """
        self.interaction_store = interaction_store
        self.outreach_store = outreach_store
        self.content_suggester = content_suggester
        self.default_inactive_days = default_inactive_days

    def _is_stale(self, last_interaction: Optional[datetime]) -> bool:
        if last_interaction is None:
            return True
        delta = datetime.utcnow() - last_interaction
        return delta.days >= self.default_inactive_days

    def generate_reminders(
        self,
        user_profile: Dict[str, Any],
        now: Optional[datetime] = None,
    ) -> List[FollowupReminder]:
        now = now or datetime.utcnow()

        contacts = self.interaction_store.list_contacts_with_last_interaction(
            user_id=user_profile["id"]
        )

        open_threads = self.outreach_store.get_open_outreach_threads(
            user_id=user_profile["id"]
        )
        open_thread_map = {t["contact_id"]: t for t in open_threads}

        reminders: List[FollowupReminder] = []

        for c in contacts:
            contact_id = c["contact_id"]
            last_interaction = c.get("last_interaction")

            if not self._is_stale(last_interaction):
                continue

            if contact_id in open_thread_map:
                reason = "Pending conversation; consider a gentle follow-up."
            else:
                reason = "No recent interaction; consider a light-touch check-in."

            suggested = self.content_suggester.suggest_content(
                user_profile=user_profile,
                contact_profile=c.get("contact_profile", {}),
            )

            reminder = FollowupReminder(
                contact_id=contact_id,
                user_id=user_profile["id"],
                due_at=now + timedelta(days=1),
                reason=reason,
                suggested_message=suggested,
                metadata={
                    "last_interaction": last_interaction,
                    "open_thread": contact_id in open_thread_map,
                },
            )
            reminders.append(reminder)

        reminders.sort(key=lambda r: r.due_at)
        return reminders
