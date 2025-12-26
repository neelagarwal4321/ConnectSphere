from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ComplianceIssue:
    code: str
    message: str
    severity: str  # "low", "medium", "high"


@dataclass
class ComplianceCheckResult:
    is_compliant: bool
    issues: List[ComplianceIssue] = field(default_factory=list)
    sanitized_text: Optional[str] = None


class PrivacyComplianceAgent:
    """
    Guardrail for outbound outreach:
    - Flags spammy language.
    - Flags potential misrepresentation.
    - Optionally sanitizes text by redacting problematic phrases.
    """

    SPAM_PHRASES = [
        "buy now",
        "act fast",
        "limited time offer",
        "guaranteed results",
    ]

    MISREPRESENTATION_PHRASES = [
        "I work at your company",
        "as a close colleague",
        "we recently worked together",
    ]

    MAX_LINKS = 3

    def check(self, text: str) -> ComplianceCheckResult:
        issues: List[ComplianceIssue] = []
        lower = text.lower()

        # Spam-like phrases
        for phrase in self.SPAM_PHRASES:
            if phrase in lower:
                issues.append(
                    ComplianceIssue(
                        code="spam_phrase",
                        message=f"Contains spam-like phrase: '{phrase}'",
                        severity="medium",
                    )
                )

        # Misrepresentation
        for phrase in self.MISREPRESENTATION_PHRASES:
            if phrase.lower() in lower:
                issues.append(
                    ComplianceIssue(
                        code="misrepresentation",
                        message=f"Potential misrepresentation: '{phrase}'",
                        severity="high",
                    )
                )

        # Too many links
        links_count = text.count("http://") + text.count("https://")
        if links_count > self.MAX_LINKS:
            issues.append(
                ComplianceIssue(
                    code="too_many_links",
                    message=f"Contains {links_count} links (max allowed {self.MAX_LINKS}).",
                    severity="medium",
                )
            )

        high_severity = any(i.severity == "high" for i in issues)
        is_compliant = not high_severity

        sanitized = text
        if high_severity:
            # Simple redaction strategy.
            for phrase in self.MISREPRESENTATION_PHRASES:
                sanitized = sanitized.replace(phrase, "[REDACTED]")
                sanitized = sanitized.replace(phrase.lower(), "[redacted]")

        if sanitized == text:
            sanitized = None

        return ComplianceCheckResult(
            is_compliant=is_compliant,
            issues=issues,
            sanitized_text=sanitized,
        )
