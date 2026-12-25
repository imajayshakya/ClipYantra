"""PROC-001 Deterministic candidate proposer using transcript segments and scene boundaries."""

from dataclasses import dataclass

from app.db.models import Scene, Transcript, TranscriptSegment

# Profiles parameterize deterministic windows only; no semantic analysis is implied.
PROFILE_CATEGORIES = {
    "podcast_interview": ["transcript_window"],
    "educational_technical": ["transcript_window"],
    "entertainment_funny": ["transcript_window"],
    "gaming": ["transcript_window"],
}

MIN_WINDOW_MS = {
    "podcast_interview": 15000,
    "educational_technical": 15000,
    "entertainment_funny": 10000,
    "gaming": 5000,
}

MAX_WINDOW_MS = {
    "podcast_interview": 180000,
    "educational_technical": 180000,
    "entertainment_funny": 120000,
    "gaming": 60000,
}


@dataclass
class ProposalCandidate:
    """Candidate window proposed by the proposer."""
    start_source_ms: int
    end_source_ms: int
    category: str
    rationale: str
    transcript_excerpt: str
    score_breakdown: dict
    candidate_id: str = None  # Set after DB insert for evaluation linking


class CandidateProposer:
    """
    Deterministic candidate proposer.

    Creates clip candidates by windowing transcript segments and aligning
    with scene boundaries based on content profile.
    """

    def __init__(
        self,
        content_profile: str,
        min_duration_ms: int | None = None,
        max_duration_ms: int | None = None,
        max_candidates: int | None = None,
    ):
        if content_profile not in PROFILE_CATEGORIES:
            raise ValueError(f"Unknown content profile: {content_profile}")

        self.content_profile = content_profile
        self.categories = PROFILE_CATEGORIES[content_profile]
        self.min_duration_ms = min_duration_ms or MIN_WINDOW_MS[content_profile]
        self.max_duration_ms = max_duration_ms or MAX_WINDOW_MS[content_profile]
        self.max_candidates = max_candidates

    def propose(
        self,
        transcript: Transcript,
        segments: list[TranscriptSegment],
        scenes: list[Scene],
        source_duration_ms: int,
    ) -> list[ProposalCandidate]:
        """
        Generate candidate proposals from transcript and scenes.

        Algorithm:
        1. Create initial windows from transcript segments
        2. Align windows to scene boundaries
        3. Validate bounds (min/max duration, source duration)
        4. Deduplicate overlapping windows
        5. Assign categories round-robin from profile
        6. Limit to max_candidates
        """
        if not segments:
            return []

        # Step 1: Create initial windows from transcript segments
        windows = self._create_segment_windows(segments, source_duration_ms)

        # Step 2: Align to scene boundaries
        windows = self._align_to_scenes(windows, scenes, source_duration_ms)

        # Step 3: Validate bounds
        windows = self._validate_bounds(windows, source_duration_ms)

        # Step 4: Deduplicate overlaps
        windows = self._deduplicate_overlaps(windows)

        # Step 5: Assign categories and create proposals
        proposals = self._assign_categories(windows, segments)

        # Step 6: Limit to max_candidates
        if self.max_candidates and len(proposals) > self.max_candidates:
            proposals = proposals[:self.max_candidates]

        return proposals

    def _create_segment_windows(
        self,
        segments: list[TranscriptSegment],
        source_duration_ms: int,
    ) -> list[tuple[int, int, str]]:
        """
        Create initial windows by grouping consecutive segments.

        Returns list of (start_ms, end_ms, combined_text).
        """
        if not segments:
            return []

        windows = []
        current_start = segments[0].start_ms
        current_end = segments[0].end_ms
        current_text = segments[0].text

        for i in range(1, len(segments)):
            seg = segments[i]
            gap = seg.start_ms - current_end

            # If gap is small (< 3s) or window would exceed max, continue current window
            if gap <= 3000 and (seg.end_ms - current_start) <= self.max_duration_ms:
                current_end = seg.end_ms
                current_text += " " + seg.text
            else:
                # Finalize current window
                if (current_end - current_start) >= self.min_duration_ms:
                    windows.append((current_start, current_end, current_text))

                # Start new window
                current_start = seg.start_ms
                current_end = seg.end_ms
                current_text = seg.text

        # Add last window
        if (current_end - current_start) >= self.min_duration_ms:
            # Enforce max duration
            if current_end - current_start > self.max_duration_ms:
                current_end = current_start + self.max_duration_ms
            windows.append((current_start, current_end, current_text))

        # Also check individual segments that might be long enough
        for seg in segments:
            duration = seg.end_ms - seg.start_ms
            if self.min_duration_ms <= duration <= self.max_duration_ms:
                # Check if not already covered by a window
                covered = any(w[0] <= seg.start_ms and w[1] >= seg.end_ms for w in windows)
                if not covered:
                    windows.append((seg.start_ms, seg.end_ms, seg.text))
            elif duration > self.max_duration_ms:
                # Segment exceeds max - clip it
                start = seg.start_ms
                end = seg.start_ms + self.max_duration_ms
                covered = any(w[0] <= start and w[1] >= end for w in windows)
                if not covered:
                    windows.append((start, end, seg.text[:500]))

        # Sort and deduplicate
        windows.sort(key=lambda w: (w[0], w[1]))

        # Merge overlapping/adjacent
        merged = []
        for start, end, text in windows:
            if not merged:
                merged.append([start, end, text])
            else:
                last = merged[-1]
                if start <= last[1] + 1000:  # 1s tolerance for adjacency
                    last[1] = max(last[1], end)
                    if text not in last[2]:
                        last[2] += " " + text
                else:
                    merged.append([start, end, text])

        return [(w[0], w[1], w[2]) for w in merged]

    def _align_to_scenes(
        self,
        windows: list[tuple[int, int, str]],
        scenes: list[Scene],
        source_duration_ms: int,
    ) -> list[tuple[int, int, str]]:
        """
        Align window boundaries to scene boundaries.

        Expands/shrinks windows to align with nearby scene boundaries
        within a tolerance to avoid micro-adjustments.
        """
        if not scenes:
            return windows

        # Extract scene boundaries
        scene_starts = [s.start_ms for s in scenes]
        scene_ends = [s.end_ms for s in scenes]
        all_boundaries = sorted(set(scene_starts + scene_ends))

        aligned = []
        for start, end, text in windows:
            # Find nearest boundaries within tolerance
            TOLERANCE_MS = 5000  # 5 seconds tolerance

            # Align start
            aligned_start = start
            for boundary in all_boundaries:
                if abs(boundary - start) <= TOLERANCE_MS and boundary <= end - self.min_duration_ms:
                    aligned_start = boundary
                    break

            # Align end
            aligned_end = end
            for boundary in all_boundaries:
                if (
                    abs(boundary - end) <= TOLERANCE_MS
                    and boundary >= aligned_start + self.min_duration_ms
                ):
                    aligned_end = boundary
                    break

            # Ensure bounds are valid
            aligned_start = max(
                0, min(aligned_start, source_duration_ms - self.min_duration_ms)
            )
            aligned_end = min(
                source_duration_ms, max(aligned_end, aligned_start + self.min_duration_ms)
            )

            # Re-validate duration
            if aligned_end - aligned_start >= self.min_duration_ms:
                aligned.append((aligned_start, aligned_end, text))

        return aligned

    def _validate_bounds(
        self,
        windows: list[tuple[int, int, str]],
        source_duration_ms: int,
    ) -> list[tuple[int, int, str]]:
        """Validate and clamp windows to source bounds and duration limits."""
        validated = []
        for start, end, text in windows:
            # Clamp to source bounds
            start = max(0, min(start, source_duration_ms))
            end = max(0, min(end, source_duration_ms))

            # Ensure valid range
            if start >= end:
                continue

            duration = end - start

            # Expand if too short
            if duration < self.min_duration_ms:
                expand = self.min_duration_ms - duration
                # Try to expand backward first, then forward
                new_start = max(0, start - expand // 2)
                new_end = min(source_duration_ms, end + expand - (start - new_start))

                if new_end - new_start < self.min_duration_ms:
                    # Can't expand enough, skip
                    continue
                start, end = new_start, new_end

            # Shrink if too long
            if duration > self.max_duration_ms:
                # Center the window
                center = (start + end) // 2
                half = self.max_duration_ms // 2
                start = max(0, center - half)
                end = min(source_duration_ms, center + half)

            validated.append((start, end, text))

        return validated

    def _deduplicate_overlaps(
        self,
        windows: list[tuple[int, int, str]],
    ) -> list[tuple[int, int, str]]:
        """
        Remove overlapping windows, keeping the longer/better one.

        Two windows overlap if they share > 50% of the shorter window's duration.
        """
        if not windows:
            return []

        # Sort by start time, then by duration descending (prefer longer)
        windows.sort(key=lambda w: (w[0], -(w[1] - w[0])))

        result = [windows[0]]
        for start, end, text in windows[1:]:
            last_start, last_end, last_text = result[-1]

            overlap = min(end, last_end) - max(start, last_start)
            if overlap <= 0:
                # No overlap
                result.append((start, end, text))
                continue

            # Calculate overlap ratios
            dur1 = end - start
            dur2 = last_end - last_start
            shorter_dur = min(dur1, dur2)

            if overlap / shorter_dur > 0.5:
                # Significant overlap - keep the longer one
                if dur1 > dur2:
                    result[-1] = (start, end, text)
                # else keep the existing one
            else:
                # Minimal overlap, keep both
                result.append((start, end, text))

        return result

    def _assign_categories(
        self,
        windows: list[tuple[int, int, str]],
        segments: list[TranscriptSegment],
    ) -> list[ProposalCandidate]:
        """Assign categories round-robin and create proposal objects."""
        proposals = []
        category_idx = 0

        # Create a map of segment text by time for excerpt extraction
        segment_map = {seg.start_ms: seg for seg in segments}

        for start, end, text in windows:
            category = self.categories[category_idx % len(self.categories)]
            category_idx += 1

            # Extract transcript excerpt (up to 500 chars)
            excerpt = text[:500] + ("..." if len(text) > 500 else "")

            rationale = "Deterministic transcript window; editorial evaluation not performed."

            # Null scores explicitly record that no provider evaluation occurred.
            score_breakdown = {
                "standalone": None,
                "context": None,
                "payoff": None,
            }

            proposals.append(ProposalCandidate(
                start_source_ms=start,
                end_source_ms=end,
                category=category,
                rationale=rationale,
                transcript_excerpt=excerpt,
                score_breakdown=score_breakdown,
            ))

        return proposals

    @staticmethod
    def validate_proposal(
        candidate: ProposalCandidate,
        source_duration_ms: int,
    ) -> tuple[bool, str | None]:
        """
        Validate a proposal candidate.

        Returns (is_valid, error_message).
        """
        if candidate.start_source_ms < 0:
            return False, "Start time cannot be negative"
        if candidate.end_source_ms > source_duration_ms:
            return False, "End time exceeds source duration"
        if candidate.end_source_ms <= candidate.start_source_ms:
            return False, "End time must be after start time"
        if candidate.end_source_ms - candidate.start_source_ms < 1000:
            return False, "Duration too short (minimum 1 second)"
        if not candidate.category:
            return False, "Category is required"
        if not candidate.rationale:
            return False, "Rationale is required"
        return True, None


def create_candidate_proposer(
    content_profile: str,
    min_duration_ms: int | None = None,
    max_duration_ms: int | None = None,
    max_candidates: int | None = None,
) -> CandidateProposer:
    """Factory function to create a candidate proposer."""
    return CandidateProposer(
        content_profile=content_profile,
        min_duration_ms=min_duration_ms,
        max_duration_ms=max_duration_ms,
        max_candidates=max_candidates,
    )
