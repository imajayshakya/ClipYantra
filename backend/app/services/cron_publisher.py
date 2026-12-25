"""PUB-003 Cron Publisher.

Cron-based scheduler worker that evaluates due publishing schedules and
triggers publishes. Includes a lightweight cron next-run calculator (no
external croniter dependency).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import calendar
import re
from typing import Any

from app.db.models import PublishingSchedule
from app.repositories.publishing_repository import PublishingRepository
from app.services.publishing_service import PublishingService, PublishingServiceError


class CronPublisher:
    """Worker that evaluates due cron schedules and triggers publishes."""

    def __init__(
        self,
        repository: PublishingRepository,
        publishing_service: PublishingService,
    ) -> None:
        self.repository = repository
        self.publishing_service = publishing_service

    # --- Cron next-run calculation ---

    @staticmethod
    def parse_cron_field(
        expression: str, min_value: int, max_value: int
    ) -> set[int]:
        """Parse a single cron field into a set of valid integer values."""
        values: set[int] = set()
        for part in expression.split(","):
            if "/" in part:
                range_part, step_str = part.split("/", 1)
                step = int(step_str)
                if range_part == "*":
                    start, end = min_value, max_value
                elif "-" in range_part:
                    lo, hi = range_part.split("-", 1)
                    start, end = int(lo), int(hi)
                else:
                    start = int(range_part)
                    end = max_value
                for v in range(start, end + 1, step):
                    values.add(v)
            elif "-" in part:
                lo, hi = part.split("-", 1)
                values.update(range(int(lo), int(hi) + 1))
            elif part == "*":
                values.update(range(min_value, max_value + 1))
            else:
                values.add(int(part))
        return values

    @classmethod
    def parse_cron(cls, cron_expression: str) -> dict[str, set[int]]:
        """Parse a standard 5-field cron expression."""
        fields = cron_expression.strip().split()
        if len(fields) != 5:
            raise ValueError(f"Invalid cron expression (expected 5 fields): {cron_expression}")
        minute, hour, dom, month, dow = fields
        return {
            "minute": cls.parse_cron_field(minute, 0, 59),
            "hour": cls.parse_cron_field(hour, 0, 23),
            "dom": cls.parse_cron_field(dom, 1, 31),
            "month": cls.parse_cron_field(month, 1, 12),
            "dow": cls.parse_cron_field(dow, 0, 6),  # 0 = Sunday
        }

    @classmethod
    def next_run_at(
        cls, cron_expression: str, after: datetime
    ) -> datetime:
        """Calculate the next run time strictly after `after`."""
        parsed = cls.parse_cron(cron_expression)
        # Start from the next minute
        candidate = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
        # Search up to ~4 years to avoid infinite loops
        max_iterations = 525600  # minutes in a year
        for _ in range(max_iterations):
            if (
                candidate.minute in parsed["minute"]
                and candidate.hour in parsed["hour"]
                and candidate.day in parsed["dom"]
                and candidate.month in parsed["month"]
                # Python weekday(): Monday=0..Sunday=6; cron dow: Sunday=0..Saturday=6
                # Convert: cron_dow = (python_weekday + 1) % 7
                and ((candidate.weekday() + 1) % 7) in parsed["dow"]
            ):
                return candidate
            candidate += timedelta(minutes=1)
        raise ValueError(f"Could not find next run for cron: {cron_expression}")

    # --- Schedule evaluation ---

    def get_due_schedules(self, now: datetime | None = None) -> list[PublishingSchedule]:
        """Return schedules due for execution."""
        if now is None:
            now = datetime.now(UTC)
        return self.repository.list_due_schedules(now=now)

    def compute_next_run(
        self, schedule: PublishingSchedule
    ) -> datetime | None:
        """Compute the next run time for a schedule, accounting for recurrence count."""
        if schedule.state != "active":
            return None
        if schedule.recurrence_count is not None and schedule.recurrence_count <= 0:
            return None
        if not schedule.cron_expression:
            return None
        base = schedule.next_run_at or datetime.now(UTC)
        return self.next_run_at(schedule.cron_expression, base)

    def advance_schedule(
        self, schedule: PublishingSchedule
    ) -> PublishingSchedule | None:
        """Advance a schedule to its next run; returns None if schedule is complete/expired."""
        if schedule.state != "active":
            return schedule

        remaining = schedule.recurrence_count
        if remaining is not None:
            if remaining <= 1:
                # This is the last run
                return self.repository.update_publishing_schedule(
                    schedule.id,
                    workspace_id=schedule.workspace_id,
                    state="completed",
                    next_run_at=None,
                )
            remaining -= 1

        next_run = self.compute_next_run(schedule)
        if next_run is None:
            return self.repository.update_publishing_schedule(
                schedule.id,
                workspace_id=schedule.workspace_id,
                state="expired",
                next_run_at=None,
            )

        return self.repository.update_publishing_schedule(
            schedule.id,
            workspace_id=schedule.workspace_id,
            recurrence_count=remaining,
            next_run_at=next_run,
        )

    def trigger_due_schedules(
        self,
        *,
        now: datetime | None = None,
        video_url: str = "https://example.com/clip.mp4",
        caption: str = "",
        title: str = "",
        description: str = "",
    ) -> dict[str, Any]:
        """Evaluate all due schedules and trigger publishes for each.

        Returns a summary dict with counts and per-schedule results.
        """
        if now is None:
            now = datetime.now(UTC)

        due = self.get_due_schedules(now=now)
        results: list[dict[str, Any]] = []
        triggered = 0
        skipped = 0
        errors = 0

        for schedule in due:
            try:
                # Idempotency / duplicate prevention handled by publishing_service
                post = self.publishing_service.schedule_post(
                    workspace_id=schedule.workspace_id,
                    social_account_id=schedule.social_account_id,
                    category=schedule.category,
                    due_at=now,
                    clip_version_id=schedule.clip_version_id,
                    metadata=schedule.metadata,
                )
                # Attempt immediate publish (the service handles state machine)
                # We schedule as draft; the worker could also attempt publish directly.
                # For cron-triggered, we create a scheduled post linked to recurrence.
                post = self.repository.update_publishing_schedule  # noqa: F841 (placeholder)

                # Link scheduled post to recurrence via repository update
                self.repository.update_scheduled_post(
                    post.id,
                    workspace_id=schedule.workspace_id,
                    recurrence_id=schedule.id,
                )

                triggered += 1
                results.append(
                    {
                        "schedule_id": schedule.id,
                        "scheduled_post_id": post.id,
                        "state": "scheduled",
                    }
                )
            except PublishingServiceError as exc:
                errors += 1
                results.append(
                    {
                        "schedule_id": schedule.id,
                        "error": str(exc),
                        "code": exc.code,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                errors += 1
                results.append(
                    {
                        "schedule_id": schedule.id,
                        "error": str(exc),
                    }
                )

            # Advance the schedule regardless of trigger outcome
            try:
                self.advance_schedule(schedule)
            except Exception:  # noqa: BLE001
                pass

        return {
            "evaluated": len(due),
            "triggered": triggered,
            "skipped": skipped,
            "errors": errors,
            "results": results,
        }