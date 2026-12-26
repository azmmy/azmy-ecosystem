from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SocialUserAccount:
    user_id: str
    platform: str  # "instagram" | "youtube" | "tiktok" | "x" | "facebook" | "linkedin"
    actions_used: int = 0
    max_actions: int = 10
    enabled: bool = True


@dataclass(frozen=True)
class MultiUserEngagementBrief:
    campaign_name: str
    users: tuple[SocialUserAccount, ...]
    targets: tuple[str, ...]
    action: str = "like_and_comment"  # "like" | "comment" | "like_and_comment"
    comment_text: str = ""
    dry_run: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MultiUserCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class MultiUserDispatchPackage:
    status: str
    decision: str
    action: str
    active_users_count: int
    targets_count: int
    assignments: tuple[str, ...]
    dispatch_summary: str
    checks: tuple[MultiUserCheck, ...] = field(default_factory=tuple)


class RosterQuotaMultiUserGatePattern:
    """Reusable RosterTargets -> QuotaPolicy -> MultiUserGate pattern for multi-user engagement."""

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

    def plan_assignments(
        self, brief: MultiUserEngagementBrief, action: str
    ) -> tuple[int, int, tuple[str, ...], str, list[MultiUserCheck]]:
        checks: list[MultiUserCheck] = []
        campaign = " ".join(brief.campaign_name.split()).strip()
        comment = " ".join(brief.comment_text.split()).strip()

        clean_targets = [
            " ".join(t.split()).strip() for t in brief.targets if t and t.strip()
        ]
        if not clean_targets:
            checks.append(
                MultiUserCheck(
                    code="NO_TARGETS_PROVIDED",
                    severity="blocking",
                    message="At least one valid target reference is required.",
                )
            )

        if not brief.users:
            checks.append(
                MultiUserCheck(
                    code="NO_USERS_PROVIDED",
                    severity="blocking",
                    message="At least one social user account is required.",
                )
            )

        needs_comment = action in ("comment", "like_and_comment")
        if needs_comment and not comment:
            checks.append(
                MultiUserCheck(
                    code="EMPTY_COMMENT_TEXT",
                    severity="blocking",
                    message="comment_text is required for comment or like_and_comment actions.",
                )
            )

        if comment and any(phrase in comment.lower() for phrase in self.BLOCKED_PHRASES):
            checks.append(
                MultiUserCheck(
                    code="RESTRICTED_COMMENT_PHRASE",
                    severity="blocking",
                    message="Comment contains restricted promotional/spam phrasing.",
                )
            )

        active_users: list[tuple[str, str, int, int]] = []
        for user in brief.users:
            uid = " ".join(user.user_id.split()).strip()
            if not uid:
                raise ValueError("user_id cannot be empty")
            plat = self.normalize_platform(user.platform)
            if user.max_actions <= 0:
                raise ValueError(f"max_actions must be positive for user '{uid}'")
            if user.actions_used < 0:
                checks.append(
                    MultiUserCheck(
                        code="NEGATIVE_USER_QUOTA",
                        severity="blocking",
                        message=f"User '{uid}' has negative actions_used ({user.actions_used}).",
                    )
                )
                continue
            if not user.enabled:
                checks.append(
                    MultiUserCheck(
                        code="DISABLED_USER_SKIPPED",
                        severity="warning",
                        message=f"User '{uid}' on {plat} is disabled and skipped.",
                    )
                )
                continue
            remaining = user.max_actions - user.actions_used
            if remaining <= 0:
                checks.append(
                    MultiUserCheck(
                        code="USER_QUOTA_EXHAUSTED",
                        severity="warning",
                        message=(
                            f"User '{uid}' on {plat} reached quota ({user.actions_used}/{user.max_actions})."
                        ),
                    )
                )
                continue
            active_users.append((uid, plat, remaining, user.max_actions))

        if brief.users and not active_users:
            checks.append(
                MultiUserCheck(
                    code="NO_ACTIVE_USERS_WITH_QUOTA",
                    severity="blocking",
                    message="No enabled users have remaining action quota.",
                )
            )

        assignments: list[str] = []
        if active_users and clean_targets:
            for idx, target in enumerate(clean_targets):
                uid, plat, rem, max_act = active_users[idx % len(active_users)]
                assignments.append(
                    f"user={uid} | platform={plat} | target={target} | action={action} | quota_left={rem}/{max_act}"
                )

        if not brief.dry_run:
            checks.append(
                MultiUserCheck(
                    code="LIVE_MULTI_USER_REQUIRES_APPROVAL",
                    severity="warning",
                    message="Non-dry-run multi-user engagement requires explicit approval.",
                )
            )

        mode_label = "DRY_RUN" if brief.dry_run else "LIVE_QUEUE"
        summary = (
            f"[{action.upper()}:{mode_label}] Campaign={campaign} | "
            f"ActiveUsers={len(active_users)}/{len(brief.users)} | "
            f"Targets={len(clean_targets)} | Assignments={len(assignments)}"
        )
        return len(active_users), len(clean_targets), tuple(assignments), summary, checks

    def gate(
        self, checks: list[MultiUserCheck]
    ) -> tuple[str, str, list[MultiUserCheck]]:
        items = list(checks)
        if any(c.severity == "blocking" for c in items):
            return ("blocked", "BLOCK_DISPATCH", items)
        if items:
            return ("needs_review", "QUEUE_FOR_REVIEW", items)
        return ("ready", "APPROVE_DISPATCH", items)


class MultiUserSocialAgent:
    """Standalone specialist agent for running multiple users across social platforms on targets."""

    name: str = "multi_user_social_agent"

    def __init__(
        self, pattern: RosterQuotaMultiUserGatePattern | None = None
    ) -> None:
        self.pattern = pattern or RosterQuotaMultiUserGatePattern()

    def run(self, brief: MultiUserEngagementBrief) -> MultiUserDispatchPackage:
        if not brief.campaign_name or not brief.campaign_name.strip():
            raise ValueError("campaign_name cannot be empty")

        action = self.pattern.normalize_action(brief.action)
        active_count, target_count, assignments, summary, raw_checks = (
            self.pattern.plan_assignments(brief, action)
        )
        status, decision, all_checks = self.pattern.gate(raw_checks)

        return MultiUserDispatchPackage(
            status=status,
            decision=decision,
            action=action,
            active_users_count=active_count,
            targets_count=target_count,
            assignments=assignments,
            dispatch_summary=summary,
            checks=tuple(all_checks),
        )
