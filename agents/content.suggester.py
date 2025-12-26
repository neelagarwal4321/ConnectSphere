from typing import Dict, Any, List
from dataclasses import dataclass


@dataclass
class SuggestedContent:
    """
    Small helper object for internal use, if you want richer signals later.
    """
    message: str
    reason: str


class SimpleContentSuggester:
    """
    Very lightweight content suggestion:
    - Congratulatory notes on recent achievements.
    - Article / topic nudges based on shared interests.
    """

    def __init__(self, knowledge_source=None):
        """
        knowledge_source can be:
        - None (pure template-based)
        - An object that can retrieve a few relevant links/articles for a topic.
        """
        self.knowledge_source = knowledge_source

    def _build_from_interests(
        self, user_profile: Dict[str, Any], contact_profile: Dict[str, Any]
    ) -> SuggestedContent:
        user_interests: List[str] = user_profile.get("interests", [])
        contact_interests: List[str] = contact_profile.get("interests", [])

        shared = list(set(user_interests).intersection(contact_interests))
        topic = shared[0] if shared else (contact_interests[0] if contact_interests else None)

        if topic and self.knowledge_source:
            link = self.knowledge_source.get_article_link(topic)
            msg = (
                f"Hi, I came across this article about {topic} and thought you might find it interesting: {link}"
            )
            reason = "Shared interest with curated article link."
        elif topic:
            msg = (
                f"Hi, I found a recent piece on {topic} and it reminded me of our shared interest."
            )
            reason = "Shared interest topic, without external link."
        else:
            msg = (
                "Hi, just wanted to check in and see how things are going; "
                "I appreciated our past conversations and would love to stay in touch."
            )
            reason = "Generic relationship maintenance message."

        return SuggestedContent(message=msg, reason=reason)

    def suggest_content(
        self, user_profile: Dict[str, Any], contact_profile: Dict[str, Any]
    ) -> str:
        sc = self._build_from_interests(user_profile, contact_profile)
        return sc.message
