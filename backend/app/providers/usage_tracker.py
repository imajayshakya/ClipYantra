"""Usage tracking for AI provider evaluations."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, func, text
from sqlalchemy.exc import ProgrammingError


@dataclass
class EvaluationUsage:
    """Usage record for a single evaluation."""

    model_id: str
    provider_name: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    candidate_count: int
    timestamp: datetime = field(default_factory=datetime.utcnow)
    cost_usd: float = 0.0
    request_id: Optional[str] = None
    success: bool = True
    error: Optional[str] = None

    def __post_init__(self):
        # Cost will be calculated by the tracker based on provider pricing
        pass


class UsageTracker:
    """Tracks and persists AI provider usage for cost monitoring.

    Falls back to in-memory storage if ModelUsage table doesn't exist.
    """

    def __init__(self, session_factory=None):
        self._buffer: List[EvaluationUsage] = []
        self._lock = asyncio.Lock()
        self._session_factory = session_factory
        self._pricing_cache: Dict[str, tuple[float, float]] = {}  # model_id -> (input_cost, output_cost) per 1M tokens
        self._model_usage_table_exists: Optional[bool] = None

    def set_pricing(self, model_id: str, cost_per_1m_input: float, cost_per_1m_output: float):
        """Set pricing for a model (per 1M tokens)."""
        self._pricing_cache[model_id] = (cost_per_1m_input, cost_per_1m_output)

    def calculate_cost(self, model_id: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost for given token usage."""
        if model_id in self._pricing_cache:
            input_cost, output_cost = self._pricing_cache[model_id]
            return (input_tokens * input_cost + output_tokens * output_cost) / 1_000_000
        return 0.0

    def record_evaluation(
        self,
        provider_id: str,
        model_id: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: int,
        success: bool = True,
        error: Optional[str] = None,
    ) -> EvaluationUsage:
        """Record an evaluation synchronously (for Celery worker compatibility)."""
        usage = EvaluationUsage(
            model_id=model_id,
            provider_name=provider_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            candidate_count=1,
            success=success,
            error=error,
        )
        if usage.cost_usd == 0.0:
            usage.cost_usd = self.calculate_cost(model_id, input_tokens, output_tokens)

        # Buffer the record (async flush will persist)
        self._buffer.append(usage)
        return usage

    async def flush(self, session: Optional[AsyncSession] = None):
        """Flush buffered usage to database if table exists."""
        async with self._lock:
            if not self._buffer:
                return
            records = self._buffer
            self._buffer = []

        if session is None and self._session_factory is None:
            # No session available, re-buffer
            async with self._lock:
                self._buffer = records + self._buffer
            return

        # Check if ModelUsage table exists
        if not await self._ensure_table_exists(session):
            # Table doesn't exist, keep in memory
            async with self._lock:
                self._buffer = records + self._buffer
            return

        # Use provided session or create new one
        if session is not None:
            await self._persist_records(session, records)
        elif self._session_factory is not None:
            async with self._session_factory() as new_session:
                await self._persist_records(new_session, records)
                await new_session.commit()

    async def _ensure_table_exists(self, session: Optional[AsyncSession]) -> bool:
        """Check if ModelUsage table exists in database."""
        if self._model_usage_table_exists is not None:
            return self._model_usage_table_exists

        if session is None and self._session_factory is not None:
            async with self._session_factory() as s:
                return await self._check_table_exists(s)
        elif session is not None:
            return await self._check_table_exists(session)
        return False

    async def _check_table_exists(self, session: AsyncSession) -> bool:
        """Check if model_usage table exists."""
        try:
            await session.execute(text("SELECT 1 FROM model_usage LIMIT 1"))
            self._model_usage_table_exists = True
            return True
        except (ProgrammingError, Exception):
            self._model_usage_table_exists = False
            return False

    async def _persist_records(self, session: AsyncSession, records: List[EvaluationUsage]):
        """Persist usage records to ModelUsage table."""
        for r in records:
            try:
                await session.execute(
                    text("""
                        INSERT INTO model_usage 
                        (model_id, provider_name, input_tokens, output_tokens, latency_ms, 
                         candidate_count, cost_usd, timestamp, request_id, success, error)
                        VALUES 
                        (:model_id, :provider_name, :input_tokens, :output_tokens, :latency_ms,
                         :candidate_count, :cost_usd, :timestamp, :request_id, :success, :error)
                    """),
                    {
                        "model_id": r.model_id,
                        "provider_name": r.provider_name,
                        "input_tokens": r.input_tokens,
                        "output_tokens": r.output_tokens,
                        "latency_ms": r.latency_ms,
                        "candidate_count": r.candidate_count,
                        "cost_usd": r.cost_usd,
                        "timestamp": r.timestamp,
                        "request_id": r.request_id,
                        "success": r.success,
                        "error": r.error,
                    }
                )
            except Exception:
                # If insert fails, re-buffer
                async with self._lock:
                    self._buffer.append(r)

    async def get_summary(self, session: AsyncSession, model_id: Optional[str] = None, hours: int = 24):
        """Get usage summary for monitoring."""
        from datetime import timedelta

        if not await self._ensure_table_exists(session):
            # Fallback to in-memory summary
            return self._get_memory_summary(model_id, hours)

        cutoff = datetime.utcnow() - timedelta(hours=hours)
        query = select(
            text("model_id"),
            text("provider_name"),
            func.sum(text("input_tokens")).label("total_input_tokens"),
            func.sum(text("output_tokens")).label("total_output_tokens"),
            func.sum(text("cost_usd")).label("total_cost_usd"),
            func.count(text("id")).label("evaluation_count"),
            func.avg(text("latency_ms")).label("avg_latency_ms"),
        ).select_from(text("model_usage")).where(text("timestamp >= :cutoff"))

        params = {"cutoff": cutoff}
        if model_id:
            query = query.where(text("model_id = :model_id"))
            params["model_id"] = model_id

        query = query.group_by(text("model_id"), text("provider_name"))
        result = await session.execute(query, params)
        return result.mappings().all()

    def _get_memory_summary(self, model_id: Optional[str] = None, hours: int = 24) -> List[Dict[str, Any]]:
        """Get summary from in-memory buffer."""
        from datetime import timedelta
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        filtered = [
            r for r in self._buffer
            if r.timestamp >= cutoff and (model_id is None or r.model_id == model_id)
        ]
        
        if not filtered:
            return []
        
        # Group by model_id, provider_name
        groups = {}
        for r in filtered:
            key = (r.model_id, r.provider_name)
            if key not in groups:
                groups[key] = {
                    "model_id": r.model_id,
                    "provider_name": r.provider_name,
                    "total_input_tokens": 0,
                    "total_output_tokens": 0,
                    "total_cost_usd": 0.0,
                    "evaluation_count": 0,
                    "avg_latency_ms": 0,
                }
            g = groups[key]
            g["total_input_tokens"] += r.input_tokens
            g["total_output_tokens"] += r.output_tokens
            g["total_cost_usd"] += r.cost_usd
            g["evaluation_count"] += 1
            g["avg_latency_ms"] = (g["avg_latency_ms"] * (g["evaluation_count"] - 1) + r.latency_ms) / g["evaluation_count"]
        
        return list(groups.values())

    def get_aggregated_usage(self) -> Dict[str, Dict[str, Any]]:
        """Get aggregated usage from in-memory buffer (for testing)."""
        stats = {}
        for r in self._buffer:
            key = f"{r.provider_name}:{r.model_id}"
            if key not in stats:
                stats[key] = {
                    "total_calls": 0,
                    "total_input_tokens": 0,
                    "total_output_tokens": 0,
                    "total_cost_usd": 0.0,
                    "total_latency_ms": 0,
                    "successful_calls": 0,
                    "failed_calls": 0,
                }
            s = stats[key]
            s["total_calls"] += 1
            s["total_input_tokens"] += r.input_tokens
            s["total_output_tokens"] += r.output_tokens
            s["total_cost_usd"] += r.cost_usd
            s["total_latency_ms"] += r.latency_ms
            if r.success:
                s["successful_calls"] += 1
            else:
                s["failed_calls"] += 1
        return stats


# Global instance (initialized in main.py or dependency injection)
usage_tracker = UsageTracker()


def get_usage_tracker() -> UsageTracker:
    """Get the global usage tracker instance."""
    return usage_tracker


def set_usage_tracker(tracker: UsageTracker):
    """Set the global usage tracker instance (for testing)."""
    global usage_tracker
    usage_tracker = tracker