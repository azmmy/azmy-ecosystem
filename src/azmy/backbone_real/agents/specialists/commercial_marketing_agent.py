from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class MarketingBrief:
    offer_title: str
    summary: str
    vertical: str = "commerce"
    channel: str = "social"
    price: float | None = None
    currency: str = "EGP"
    location: str | None = None
    area_sqm: float | None = None
    sku: str | None = None
    cta: str = "Contact us for details"
    max_chars: int = 320
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CampaignCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class CampaignPackage:
    status: str
    decision: str
    vertical: str
    channel: str
    copy_text: str
    char_count: int
    checks: tuple[CampaignCheck, ...] = field(default_factory=tuple)


class BriefPositioningGatePattern:
    """Brief -> Positioning -> CampaignGate for commerce, product, and real estate."""

    SUPPORTED_VERTICALS = ("commerce", "product", "real_estate")

    def normalize_vertical(self, vertical: str) -> str:
        norm = vertical.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_VERTICALS:
            raise ValueError(
                f"Unsupported vertical '{vertical}'. Expected one of {self.SUPPORTED_VERTICALS}."
            )
        return norm

    def position(self, brief: MarketingBrief, vertical: str) -> tuple[str, list[CampaignCheck]]:
        checks: list[CampaignCheck] = []
        title = " ".join(brief.offer_title.split()).strip()
        summary = " ".join(brief.summary.split()).strip()
        cta = " ".join(brief.cta.split()).strip() or "Contact us"
        details: list[str] = []

        if brief.price is not None:
            if brief.price <= 0:
                checks.append(
                    CampaignCheck(
                        code="INVALID_PRICE",
                        severity="blocking",
                        message="Offer price must be greater than zero.",
                    )
                )
            else:
                details.append(f"Price: {brief.price:g} {brief.currency.strip().upper()}")
        else:
            checks.append(
                CampaignCheck(
                    code="MISSING_PRICE",
                    severity="warning",
                    message="Price is not specified in the marketing brief.",
                )
            )

        if vertical == "real_estate":
            loc = (brief.location or "").strip()
            if not loc:
                checks.append(
                    CampaignCheck(
                        code="MISSING_LOCATION",
                        severity="blocking",
                        message="Real estate campaign requires a location.",
                    )
                )
            else:
                details.append(f"Location: {loc}")

            if brief.area_sqm is not None and brief.area_sqm > 0:
                details.append(f"Area: {brief.area_sqm:g} sqm")
            elif brief.area_sqm is not None and brief.area_sqm <= 0:
                checks.append(
                    CampaignCheck(
                        code="INVALID_AREA",
                        severity="blocking",
                        message="Area (area_sqm) must be greater than zero.",
                    )
                )

        elif vertical == "product":
            sku = (brief.sku or "").strip()
            if not sku:
                checks.append(
                    CampaignCheck(
                        code="MISSING_SKU",
                        severity="warning",
                        message="Product SKU is missing; recommend adding catalog identifier.",
                    )
                )
            else:
                details.append(f"SKU: {sku}")

        details_str = f" ({' | '.join(details)})" if details else ""
        copy_text = f"[{vertical.upper()}] {title}{details_str} — {summary} | CTA: {cta}"
        return copy_text, checks

    def gate(
        self,
        copy_text: str,
        max_chars: int,
        positioning_checks: list[CampaignCheck],
    ) -> tuple[str, str, str, list[CampaignCheck]]:
        checks = list(positioning_checks)
        final_copy = copy_text.strip()

        if len(final_copy) > max_chars:
            checks.append(
                CampaignCheck(
                    code="CAMPAIGN_COPY_TOO_LONG",
                    severity="blocking",
                    message=f"Campaign copy length ({len(final_copy)}) exceeds max_chars ({max_chars}).",
                )
            )
            final_copy = final_copy[:max_chars].rstrip()

        if any(c.severity == "blocking" for c in checks):
            return ("blocked", "HOLD_CAMPAIGN", final_copy, checks)
        if checks:
            return ("needs_review", "REVIEW_OFFER", final_copy, checks)
        return ("ready", "APPROVE_CAMPAIGN", final_copy, checks)


class CommercialMarketingAgent:
    """Standalone specialist agent for commerce, product, and real estate campaigns."""

    name: str = "commercial_marketing_agent"

    def __init__(self, pattern: BriefPositioningGatePattern | None = None) -> None:
        self.pattern = pattern or BriefPositioningGatePattern()

    def run(self, brief: MarketingBrief) -> CampaignPackage:
        if not brief.offer_title or not brief.offer_title.strip():
            raise ValueError("offer_title cannot be empty")
        if not brief.summary or not brief.summary.strip():
            raise ValueError("summary cannot be empty")
        if brief.max_chars < 20:
            raise ValueError("max_chars must be at least 20")

        vertical = self.pattern.normalize_vertical(brief.vertical)
        draft_copy, pos_checks = self.pattern.position(brief, vertical)
        status, decision, final_copy, all_checks = self.pattern.gate(
            copy_text=draft_copy,
            max_chars=brief.max_chars,
            positioning_checks=pos_checks,
        )

        return CampaignPackage(
            status=status,
            decision=decision,
            vertical=vertical,
            channel=brief.channel,
            copy_text=final_copy,
            char_count=len(final_copy),
            checks=tuple(all_checks),
        )
