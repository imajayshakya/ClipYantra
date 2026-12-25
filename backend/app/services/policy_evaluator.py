"""PUB-003 Policy Evaluator.

Evaluates automatic/hybrid publishing policies against configured rules to
decide whether a clip should be auto-published, require manual approval, or
be skipped.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.db.models import PublishingPolicy, PublishingPolicyRule
from app.repositories.publishing_repository import PublishingRepository


class PolicyEvaluator:
    """Evaluates publishing policy rules against a clip context."""

    def __init__(self, repository: PublishingRepository) -> None:
        self.repository = repository

    def evaluate(
        self,
        policy: PublishingPolicy,
        rules: list[PublishingPolicyRule],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Evaluate a policy's rules against the given context.

        Returns a dict with:
          - action: "auto_publish" | "require_approval" | "skip"
          - reason: human-readable explanation
          - matched_rule: the rule that determined the outcome (or None)
        """
        # Manual mode never auto-publishes
        if policy.mode == "manual":
            return {
                "action": "require_approval",
                "reason": "Policy mode is manual; auto-publish disabled",
                "matched_rule": None,
            }

        # Auto-publish must be enabled for automatic/hybrid to consider auto-publish
        if not policy.auto_publish_enabled:
            return {
                "action": "require_approval" if policy.mode == "hybrid" else "skip",
                "reason": "Auto-publish not enabled on policy",
                "matched_rule": None,
            }

        # Evaluate rules in priority order (highest priority first)
        for rule in rules:
            if self._matches_rule(rule, context):
                return {
                    "action": rule.action,
                    "reason": f"Matched rule {rule.id}: {rule.condition_type}={rule.condition_value} -> {rule.action}",
                    "matched_rule": {
                        "id": rule.id,
                        "condition_type": rule.condition_type,
                        "condition_value": rule.condition_value,
                        "action": rule.action,
                        "priority": rule.priority,
                    },
                }

        # No rule matched: default behavior by mode
        if policy.mode == "automatic":
            return {
                "action": "auto_publish",
                "reason": "No matching rule; automatic mode defaults to auto_publish",
                "matched_rule": None,
            }
        # hybrid -> require approval by default
        return {
            "action": "require_approval",
            "reason": "No matching rule; hybrid mode requires approval",
            "matched_rule": None,
        }

    def _matches_rule(
        self, rule: PublishingPolicyRule, context: dict[str, Any]
    ) -> bool:
        """Check whether a single rule matches the given context."""
        condition_type = rule.condition_type
        condition_value = rule.condition_value

        if condition_type == "category":
            return str(context.get("category", "")) == condition_value

        if condition_type == "platform":
            return str(context.get("platform", "")) == condition_value

        if condition_type == "account_id":
            return str(context.get("account_id", "")) == condition_value

        if condition_type == "time_of_day":
            # condition_value is "HH:MM" in UTC; match current hour:minute
            now = datetime.now(UTC)
            current = now.strftime("%H:%M")
            return current == condition_value

        if condition_type == "always":
            return True

        # Unknown condition types do not match
        return False

    def check_limits_and_thresholds(
        self,
        policy: PublishingPolicy,
        context: dict[str, Any],
        current_count: int,
    ) -> tuple[bool, str]:
        """Check whether publishing is allowed under policy limits/thresholds.

        Returns (allowed, reason).
        """
        limits = policy.limits or {}
        thresholds = policy.thresholds or {}

        # Max posts per day per account/category
        max_per_day = limits.get("max_posts_per_day")
        if max_per_day is not None and current_count >= int(max_per_day):
            return (
                False,
                f"Daily limit reached ({current_count}/{max_per_day})",
            )

        # Min confidence threshold
        min_confidence = thresholds.get("min_confidence")
        if min_confidence is not None:
            clip_confidence = context.get("confidence")
            if clip_confidence is not None and float(clip_confidence) < float(min_confidence):
                return (
                    False,
                    f"Confidence {clip_confidence} below threshold {min_confidence}",
                )

        return True, "Within limits and thresholds"
