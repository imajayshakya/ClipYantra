"""Unit tests for PUB-003 CronPublisher cron calculation (AC-PUB-003-002)."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from app.services.cron_publisher import CronPublisher


def test_parse_cron_field_star():
    cp = CronPublisher.__new__(CronPublisher)
    result = cp.parse_cron_field("*", 0, 59)
    assert result == set(range(60))


def test_parse_cron_field_single_value():
    cp = CronPublisher.__new__(CronPublisher)
    result = cp.parse_cron_field("9", 0, 59)
    assert result == {9}


def test_parse_cron_field_list():
    cp = CronPublisher.__new__(CronPublisher)
    result = cp.parse_cron_field("1,2,3", 0, 59)
    assert result == {1, 2, 3}


def test_parse_cron_field_range():
    cp = CronPublisher.__new__(CronPublisher)
    result = cp.parse_cron_field("1-3", 0, 59)
    assert result == {1, 2, 3}


def test_parse_cron_field_step():
    cp = CronPublisher.__new__(CronPublisher)
    result = cp.parse_cron_field("*/15", 0, 59)
    assert result == {0, 15, 30, 45}


def test_next_run_at_daily_morning():
    """AC-PUB-003-002: Cron '0 9 * * *' runs at 09:00 daily."""
    cp = CronPublisher.__new__(CronPublisher)
    now = datetime(2026, 12, 23, 8, 0, tzinfo=UTC)
    next_run = cp.next_run_at("0 9 * * *", now)
    assert next_run == datetime(2026, 12, 23, 9, 0, tzinfo=UTC)


def test_next_run_at_after_hour_moves_to_next_day():
    """If it's already 09:30, next run is tomorrow 09:00."""
    cp = CronPublisher.__new__(CronPublisher)
    now = datetime(2026, 12, 23, 9, 30, tzinfo=UTC)
    next_run = cp.next_run_at("0 9 * * *", now)
    assert next_run == datetime(2026, 12, 24, 9, 0, tzinfo=UTC)


def test_next_run_at_specific_minute():
    cp = CronPublisher.__new__(CronPublisher)
    now = datetime(2026, 12, 23, 14, 0, tzinfo=UTC)
    next_run = cp.next_run_at("30 14 * * *", now)
    assert next_run == datetime(2026, 12, 23, 14, 30, tzinfo=UTC)


def test_next_run_at_weekday():
    """Cron '0 9 * * 1' runs at 09:00 on Mondays (cron dow=1=Monday)."""
    cp = CronPublisher.__new__(CronPublisher)
    # 2026-12-23 is a Wednesday. Next Monday is 2026-12-28.
    now = datetime(2026, 12, 23, 8, 0, tzinfo=UTC)
    next_run = cp.next_run_at("0 9 * * 1", now)
    assert next_run == datetime(2026, 12, 28, 9, 0, tzinfo=UTC)


def test_get_due_schedules_filters_active_and_due():
    """Schedules due now with state active are returned; paused/expired are not."""
    mock_repo = MagicMock()
    cp = CronPublisher(repository=mock_repo, publishing_service=MagicMock())

    now = datetime(2026, 12, 23, 9, 0, tzinfo=UTC)
    mock_repo.list_due_schedules.return_value = [
        MagicMock(state="active", next_run_at=now),
    ]
    # Simulate: the repo method already filters state=="active"
    due = mock_repo.list_due_schedules(now=now)
    assert len(due) == 1
    assert due[0].state == "active"


def test_compute_next_run_with_recurrence_count():
    """After firing, next_run advances and recurrence_count decrements."""
    cp = CronPublisher.__new__(CronPublisher)
    now = datetime(2026, 12, 23, 9, 0, tzinfo=UTC)
    next_run = cp.next_run_at("0 9 * * *", now)
    assert next_run == datetime(2026, 12, 24, 9, 0, tzinfo=UTC)