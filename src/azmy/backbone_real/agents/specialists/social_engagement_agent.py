from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class EngagementActionBrief:
    platform: str  # "instagram" | "youtube" | "tiktok" | "x" | "facebook" | "linkedin"
    target_ref: str
    action: str = "like_and_comment"  # "like" | "comment" | "like_and_comment"
    comment_text: str = ""
    actions_this_hour: int = 0
    max_actions_per_hour: int = 30
    dry_run: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EngagementCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class EngagementPlanPackage:
    status: str
    decision: str
    platform: str
    action: str
    execution_plan: str
    checks: tuple[EngagementCheck, ...] = field(default_factory=tuple)


class BriefPolicyEngagementGatePattern:
    """Reusable ActionBrief -> PolicyCheck -> EngagementGate pattern for social media actions."""

    SUPPORTED_PLATFORMS = (
        "instagram",
        "youtube",
        "tiktok",
        "x",
        "facebook",
        "linkedin",
    )
    SUPPORTED_ACTIONS = ("like", "comment", "like_and_comment")
    BLOCKED_PHRASES = ("spam", "click here", "free followers", "dm me")

    def normalize_platform(self, platform: str) -> str:
        norm = platform.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_PLATFORMS:
            raise ValueError(
                f"Unsupported platform '{platform}'. Expected one of {self.SUPPORTED_PLATFORMS}."
            )
        return norm

    def normalize_action(self, action: str) -> str:
        norm = action.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_ACTIONS:
            raise ValueError(
                f"Unsupported action '{action}'. Expected one of {self.SUPPORTED_ACTIONS}."
            )
        return norm

    def evaluate(
        self, brief: EngagementActionBrief, platform: str, action: str
    ) -> tuple[str, list[EngagementCheck]]:
        checks: list[EngagementCheck] = []
        target = " ".join(brief.target_ref.split()).strip()
        comment = " ".join(brief.comment_text.split()).strip()

        if brief.max_actions_per_hour <= 0:
            raise ValueError("max_actions_per_hour must be greater than zero")
        if brief.actions_this_hour < 0:
            checks.append(
                EngagementCheck(
                    code="INVALID_RATE_COUNTER",
                    severity="blocking",
                    message="actions_this_hour cannot be negative.",
                )
            )
        elif brief.actions_this_hour >= brief.max_actions_per_hour:
            checks.append(
                EngagementCheck(
                    code="HOURLY_RATE_LIMIT_REACHED",
                    severity="blocking",
                    message=(
                        f"Hourly limit reached ({brief.actions_this_hour}/{brief.max_actions_per_hour})."
                    ),
                )
            )

        needs_comment = action in ("comment", "like_and_comment")
        if needs_comment and not comment:
            checks.append(
                EngagementCheck(
                    code="EMPTY_COMMENT_TEXT",
                    severity="blocking",
                    message="comment_text is required for comment or like_and_comment actions.",
                )
            )

        if comment and any(phrase in comment.lower() for phrase in self.BLOCKED_PHRASES):
            checks.append(
                EngagementCheck(
                    code="RESTRICTED_COMMENT_PHRASE",
                    severity="blocking",
                    message="Comment contains restricted promotional/spam phrasing.",
                )
            )

        if not brief.dry_run:
            checks.append(
                EngagementCheck(
                    code="LIVE_EXECUTION_REQUIRES_APPROVAL",
                    severity="warning",
                    message="Non-dry-run social action requires explicit human/queue approval.",
                )
            )

        mode_label = "DRY_RUN" if brief.dry_run else "LIVE_QUEUE"
        plan = (
            f"[{platform.upper()}:{action.upper()}] Mode={mode_label} | Target={target} | "
            f"Rate={brief.actions_this_hour}/{brief.max_actions_per_hour}/h | "
            f"Comment={comment or 'n/a'}"
        )
        return plan, checks

    def gate(
        self, checks: list[EngagementCheck]
    ) -> tuple[str, str, list[EngagementCheck]]:
        items = list(checks)
        if any(c.severity == "blocking" for c in items):
            return ("blocked", "BLOCK_ACTION", items)
        if items:
            return ("needs_review", "QUEUE_FOR_REVIEW", items)
        return ("ready", "APPROVE_ACTION", items)


class SocialEngagementAgent:
    """Standalone specialist agent for like and comment workflows across social platforms."""

    name: str = "social_engagement_agent"

    def __init__(
        self, pattern: BriefPolicyEngagementGatePattern | None = None
    ) -> None:
        self.pattern = pattern or BriefPolicyEngagementGatePattern()

    def run(self, brief: EngagementActionBrief) -> EngagementPlanPackage:
        if not brief.target_ref or not brief.target_ref.strip():
            raise ValueError("target_ref cannot be empty")

        platform = self.pattern.normalize_platform(brief.platform)
        action = self.pattern.normalize_action(brief.action)
        plan, raw_checks = self.pattern.evaluate(brief, platform, action)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        return EngagementPlanPackage(
            status=status,
            decision=decision,
            platform=platform,
            action=action,
            execution_plan=plan,
            checks=tuple(all_checks),
        )
