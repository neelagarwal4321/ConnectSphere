from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Protocol
from datetime import datetime, timedelta

from .context_retrieval import RetrievedContext


class LLMClient(Protocol):
    """
    Minimal protocol so you can plug in OpenAI, Anthropic, local models, etc.
    """

    def generate(self, prompt: str, max_tokens: int = 512) -> str:
        ...


@dataclass
class OutreachVariant:
    subject: str
    body: str
    style: str  # e.g. "concise", "detailed"


@dataclass
class FollowupStep:
    offset_days: int
    description: str
    suggested_send_time: Optional[datetime] = None


@dataclass
class OutreachPlan:
    primary_variant: OutreachVariant
    alternate_variant: OutreachVariant
    followup_cadence: List[FollowupStep]
    confidence: float
    raw_prompt: str
    raw_model_output: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class OutreachGenerationAgent:
    """
    Takes RetrievedContext and creates:
    - 2 outreach message variants (short + longer)
    - Follow-up cadence (e.g. 7d / 14d)
    """

    def __init__(self, llm_client: LLMClient, default_tone: str = "friendly"):
        self.llm = llm_client
        self.default_tone = default_tone

    def _build_prompt(self, ctx: RetrievedContext, tone: Optional[str]) -> str:
        tone = tone or self.default_tone

        user = ctx.user_profile
        contact = ctx.contact_context

        evidence_lines = "\n".join(f"- {e}" for e in ctx.evidence_snippets)

        prompt = f"""
You are an assistant that writes concise, non-deceptive professional networking emails.

User:
- Name: {user.name}
- Headline: {user.headline}
- Skills: {", ".join(user.skills)}
- Interests: {", ".join(user.interests)}

Contact:
- Name: {contact.name}
- Company: {contact.company}
- Headline: {contact.headline}

Goal:
- {ctx.goal_text}

Evidence:
{evidence_lines}

Tone: {tone}

Instructions:
1. Write TWO variants of an outreach message.
2. Variant 1: One-liner subject + short, 2-3 sentence body.
3. Variant 2: Subject + 5-7 sentence body with clearer context and a single specific ask.
4. Do NOT exaggerate or make up experience. Be honest about the relationship.
5. At the end, output JSON with the following keys:
   {{
      "variant_short": {{"subject": "...", "body": "..."}},
      "variant_long":  {{"subject": "...", "body": "..."}},
      "confidence": 0.0 to 1.0
   }}
        """.strip()
        return prompt

    def _parse_model_output(self, raw: str) -> Dict[str, Any]:
        """
        Very simple parser; for robustness, you can:
        - Use a JSON parser with try/except
        - Fallback to regex or heuristic extraction if needed
        """
        import json

        try:
            data = json.loads(raw)
            return data
        except Exception:
            # Extremely naive fallback: wrap entire text as 'body'
            return {
                "variant_short": {
                    "subject": "Quick hello",
                    "body": raw.strip(),
                },
                "variant_long": {
                    "subject": "Quick hello",
                    "body": raw.strip(),
                },
                "confidence": 0.5,
            }

    def _build_followup_cadence(self, base_time: Optional[datetime]) -> List[FollowupStep]:
        now = base_time or datetime.utcnow()
        steps = [
            FollowupStep(
                offset_days=7,
                description="First follow-up: polite nudge and reiterate interest.",
                suggested_send_time=now + timedelta(days=7),
            ),
            FollowupStep(
                offset_days=14,
                description="Second follow-up: final gentle check-in and offer to stay connected.",
                suggested_send_time=now + timedelta(days=14),
            ),
        ]
        return steps

    def generate_outreach(
        self,
        ctx: RetrievedContext,
        tone: Optional[str] = None,
        base_time: Optional[datetime] = None,
    ) -> OutreachPlan:
        prompt = self._build_prompt(ctx, tone)
        raw_output = self.llm.generate(prompt, max_tokens=700)

        parsed = self._parse_model_output(raw_output)

        v_short = parsed.get("variant_short", {})
        v_long = parsed.get("variant_long", {})
        confidence = float(parsed.get("confidence", 0.7))

        variant_short = OutreachVariant(
            subject=v_short.get("subject", "Quick hello"),
            body=v_short.get("body", "").strip(),
            style="concise",
        )
        variant_long = OutreachVariant(
            subject=v_long.get("subject", "Quick hello (longer)"),
            body=v_long.get("body", "").strip(),
            style="detailed",
        )

        cadence = self._build_followup_cadence(base_time)

        metadata = {
            "contact_id": ctx.contact_context.contact_id,
            "user_id": ctx.user_profile.user_id,
            "evidence_used": ctx.evidence_snippets,
        }

        return OutreachPlan(
            primary_variant=variant_short,
            alternate_variant=variant_long,
            followup_cadence=cadence,
            confidence=confidence,
            raw_prompt=prompt,
            raw_model_output=raw_output,
            metadata=metadata,
        )
