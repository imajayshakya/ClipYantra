"""Unit tests for PUB-003 PolicyEvaluator (AC-PUB-003-003, -004, -008)."""

import pytest

from app.db.models import PublishingPolicy
from app.repositories.publishing_repository import PublishingRepository
from app.services.policy_evaluator import PolicyEvaluator


class FakeRepository:
    """Minimal fake repository exposing only what PolicyEvaluator uses."""

    def __init__(self) -> None:
        self.attempts: list[dict] = []

    def get_publishing_attempt_by_idempotency_key(self, idempotency_key: str):
        return None


def _make_policy(
    *,
    mode="automatic",
    auto_publish_enabled=True,
    limits=None,
    thresholds=None,
    account_id="acc-1",
    category="reels",
):
    limits = limits or {"max_posts_per_day": 10}
    thresholds = thresholds or {"min_confidence": 0.0}
    return PublishingPolicy(
        id="policy-1",
        workspace_id="ws-1",
        account_id=account_id,
        category=category,
        mode=mode,
        auto_publish_enabled=auto_publish_enabled,
        limits=limits,
        thresholds=thresholds,
    )


def _make_rule(condition_type, condition_value, action, priority=0):
    from app.db.models import PublishingPolicyRule

    return PublishingPolicyRule(
        id="rule-1",
        policy_id="policy-1",
        condition_type=condition_type,
        condition_value=condition_value,
        action=action,
        priority=priority,
    )


def test_automatic_policy_category_match_auto_publish():
    """AC-PUB-003-003: Automatic policy with matching category rule -> auto_publish."""
    repo = FakeRepository()
    evaluator = PolicyEvaluator(repo)
    policy = _make_policy(mode="automatic")
    rules = [_make_rule("category", "reels", "auto_publish")]
    context = {"category": "reels", "account_id": "acc-1"}

    result = evaluator.evaluate(policy, rules, context)

    assert result["action"] == "auto_publish"
    assert result["matched_rule"] is not None


def test_hybrid_policy_require_approval_rule():
    """AC-PUB-003-004: Hybrid policy with require_approval rule -> require_approval."""
    repo = FakeRepository()
    evaluator = PolicyEvaluator(repo)
    policy = _make_policy(mode="hybrid")
    # Hybrid policies use require_approval rules, not auto_publish
    rules = [_make_rule("category", "reels", "require_approval")]
    context = {"category": "reels", "account_id": "acc-1"}

    result = evaluator.evaluate(policy, rules, context)

    assert result["action"] == "require_approval"
    assert result["matched_rule"] is not None


def test_hybrid_policy_no_match_require_approval():
    """AC-PUB-003-004: Hybrid policy with no matching rule -> require_approval (default)."""
    repo = FakeRepository()
    evaluator = PolicyEvaluator(repo)
    policy = _make_policy(mode="hybrid")
    rules = [_make_rule("category", "shorts", "auto_publish")]
    context = {"category": "reels", "account_id": "acc-1"}

    result = evaluator.evaluate(policy, rules, context)

    assert result["action"] == "require_approval"


def test_automatic_policy_no_match_auto_publish():
    """AC-PUB-003-003: Automatic policy with no matching rule -> auto_publish (default)."""
    repo = FakeRepository()
    evaluator = PolicyEvaluator(repo)
    policy = _make_policy(mode="automatic")
    rules = [_make_rule("category", "shorts", "auto_publish")]
    context = {"category": "reels", "account_id": "acc-1"}

    result = evaluator.evaluate(policy, rules, context)

    assert result["action"] == "auto_publish"
    assert result["matched_rule"] is None


def test_check_limits_and_thresholds_max_posts_per_day():
    """AC-PUB-003-008: max_posts_per_day limit enforced."""
    repo = FakeRepository()
    evaluator = PolicyEvaluator(repo)
    policy = _make_policy(limits={"max_posts_per_day": 1})

    allowed, reason = evaluator.check_limits_and_thresholds(policy, {}, current_count=1)
    assert allowed is False
    assert "Daily limit reached" in reason

    allowed, reason = evaluator.check_limits_and_thresholds(policy, {}, current_count=0)
    assert allowed is True


def test_check_limits_and_thresholds_min_confidence():
    """AC-PUB-003-008: min_confidence threshold enforced."""
    repo = FakeRepository()
    evaluator = PolicyEvaluator(repo)
    policy = _make_policy(thresholds={"min_confidence": 0.8})

    allowed, reason = evaluator.check_limits_and_thresholds(
        policy, {"confidence": 0.5}, current_count=0
    )
    assert allowed is False
    assert "Confidence 0.5 below threshold 0.8" in reason

    allowed, reason = evaluator.check_limits_and_thresholds(
        policy, {"confidence": 0.9}, current_count=0
    )
    assert allowed is True


def test_rule_priority_higher_wins():
    """Higher priority rule evaluated first and wins."""
    repo = FakeRepository()
    evaluator = PolicyEvaluator(repo)
    policy = _make_policy(mode="automatic")
    # Rules sorted by priority descending (highest first)
    rules = [
        _make_rule("category", "reels", "auto_publish", priority=10),
        _make_rule("category", "reels", "skip", priority=0),
    ]
    context = {"category": "reels", "account_id": "acc-1"}

    result = evaluator.evaluate(policy, rules, context)

    assert result["action"] == "auto_publish"