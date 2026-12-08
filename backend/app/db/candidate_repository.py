"""PROC-001 Candidate repository for scoped candidate operations."""

from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.db.models import ClipCandidate, ModelEvaluation


class CandidateRepository:
    """Repository for clip candidate operations."""

    def __init__(self, session: AsyncSession | Session):
        self.session = session
        self._is_async = isinstance(session, AsyncSession)

    async def create_candidate(
        self,
        source_video_id: str,
        start_source_ms: int,
        end_source_ms: int,
        category: str,
        rationale: str = "",
        transcript_excerpt: str = "",
        score_breakdown: dict | None = None,
        provider_evaluations: list[dict] | None = None,
        analysis_job_id: str | None = None,
        status: str = "discovered",
    ) -> ClipCandidate:
        """Create a new clip candidate."""
        candidate = ClipCandidate(
            candidate_id=str(uuid4()),
            source_video_id=source_video_id,
            start_source_ms=start_source_ms,
            end_source_ms=end_source_ms,
            category=category,
            status=status,
            rationale=rationale,
            transcript_excerpt=transcript_excerpt,
            score_breakdown=score_breakdown or {},
            provider_evaluations=provider_evaluations or [],
            analysis_job_id=analysis_job_id,
        )

        if self._is_async:
            self.session.add(candidate)
            await self.session.flush()
        else:
            self.session.add(candidate)
            self.session.flush()

        return candidate

    async def get_candidate(self, candidate_id: str) -> ClipCandidate | None:
        """Get candidate by ID."""
        if self._is_async:
            return await self.session.get(ClipCandidate, candidate_id)
        return self.session.get(ClipCandidate, candidate_id)

    async def list_candidates(
        self,
        source_video_id: str,
        cursor: str | None = None,
        limit: int = 21,
        status: str | None = None,
        category: str | None = None,
    ) -> tuple[list[ClipCandidate], int]:
        """
        List candidates for a source video with pagination.

        Returns (candidates, total_count).
        """
        # Build base query
        query = select(ClipCandidate).where(ClipCandidate.source_video_id == source_video_id)

        if status:
            query = query.where(ClipCandidate.status == status)
        if category:
            query = query.where(ClipCandidate.category == category)

        # Apply cursor (cursor is candidate_id for simple pagination)
        if cursor:
            query = query.where(ClipCandidate.candidate_id > cursor)

        # Order by creation time for stable pagination
        query = query.order_by(ClipCandidate.candidate_id).limit(limit)

        if self._is_async:
            result = await self.session.execute(query)
            candidates = result.scalars().all()
        else:
            candidates = self.session.execute(query).scalars().all()

        # Get total count
        count_query = select(func.count(ClipCandidate.candidate_id)).where(
            ClipCandidate.source_video_id == source_video_id
        )
        if status:
            count_query = count_query.where(ClipCandidate.status == status)
        if category:
            count_query = count_query.where(ClipCandidate.category == category)

        if self._is_async:
            total = (await self.session.execute(count_query)).scalar_one()
        else:
            total = self.session.execute(count_query).scalar_one()

        return list(candidates), total

    async def update_candidate_status(
        self,
        candidate_id: str,
        status: str,
        score_breakdown: dict | None = None,
        rationale: str | None = None,
        provider_evaluations: list[dict] | None = None,
    ) -> ClipCandidate | None:
        """Update candidate status and optional fields."""
        candidate = await self.get_candidate(candidate_id)
        if not candidate:
            return None

        candidate.status = status
        if score_breakdown is not None:
            candidate.score_breakdown = score_breakdown
        if rationale is not None:
            candidate.rationale = rationale
        if provider_evaluations is not None:
            candidate.provider_evaluations = provider_evaluations

        if self._is_async:
            await self.session.flush()
        else:
            self.session.flush()

        return candidate

    async def bulk_create_candidates(
        self,
        source_video_id: str,
        candidates_data: list[dict],
        analysis_job_id: str | None = None,
    ) -> list[ClipCandidate]:
        """Bulk create candidates from proposer output."""
        candidates = []
        for data in candidates_data:
            candidate = ClipCandidate(
                candidate_id=str(uuid4()),
                source_video_id=source_video_id,
                start_source_ms=data["start_source_ms"],
                end_source_ms=data["end_source_ms"],
                category=data["category"],
                status=data.get("status", "discovered"),
                rationale=data.get("rationale", ""),
                transcript_excerpt=data.get("transcript_excerpt", ""),
                score_breakdown=data.get("score_breakdown", {}),
                provider_evaluations=data.get("provider_evaluations", []),
                analysis_job_id=analysis_job_id,
            )
            candidates.append(candidate)

        if self._is_async:
            self.session.add_all(candidates)
            await self.session.flush()
        else:
            self.session.add_all(candidates)
            self.session.flush()

        return candidates

    async def add_model_evaluation(
        self,
        candidate_id: str,
        provider: str,
        model: str,
        prompt_version: str,
        rubric_scores: dict,
        latency_ms: int,
        raw_output_ref: str | None = None,
        cost_estimate_usd: float | None = None,
        tokens_input: int | None = None,
        tokens_output: int | None = None,
    ) -> ModelEvaluation:
        """Add a model evaluation for a candidate."""
        evaluation = ModelEvaluation(
            evaluation_id=str(uuid4()),
            candidate_id=candidate_id,
            provider=provider,
            model=model,
            prompt_version=prompt_version,
            rubric_scores=rubric_scores,
            raw_output_ref=raw_output_ref,
            latency_ms=latency_ms,
            cost_estimate_usd=cost_estimate_usd,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
        )

        if self._is_async:
            self.session.add(evaluation)
            await self.session.flush()
        else:
            self.session.add(evaluation)
            self.session.flush()

        return evaluation

    async def get_model_evaluations(self, candidate_id: str) -> list[ModelEvaluation]:
        """Get all model evaluations for a candidate."""
        query = select(ModelEvaluation).where(ModelEvaluation.candidate_id == candidate_id)

        if self._is_async:
            result = await self.session.execute(query)
            return list(result.scalars().all())
        return list(self.session.execute(query).scalars().all())

    async def get_candidates_by_job(self, analysis_job_id: str) -> list[ClipCandidate]:
        """Get all candidates created by a specific analysis job."""
        query = select(ClipCandidate).where(ClipCandidate.analysis_job_id == analysis_job_id)

        if self._is_async:
            result = await self.session.execute(query)
            return list(result.scalars().all())
        return list(self.session.execute(query).scalars().all())
