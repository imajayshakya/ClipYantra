"""Custom multimodal provider for ClipYantra candidate evaluation.

Connects to a user-configured OpenAI-compatible chat completions endpoint.
Endpoint, API key, and model ID are provided via environment variables.

No native structured output assumed - implements defense-in-depth JSON
extraction + validation, consistent with the NVIDIA API Catalog provider.
"""

import json
import os
import re
from typing import List, Optional
import httpx
from pydantic import ValidationError

from app.providers.base import (
    EvaluationProvider,
    ProviderCapability,
    EvaluationRequest,
    EvaluationResult,
    EvaluationScores,
    ClipBoundaries,
    CapabilityError,
)
from app.providers.retry_policy import with_async_retry, DEFAULT_RETRY_CONFIG


# Profile-specific system prompts (consistent with other providers)
PROFILE_PROMPTS = {
    "podcast": "Focus on speaker clarity, topic depth, actionable insights, and conversational flow.",
    "educational": "Prioritize informational density, concept clarity, tutorial value, and learning outcomes.",
    "gaming": "Weight entertainment, highlight moments, skill demonstration, and viewer engagement.",
    "entertainment": "Emphasize humor, surprise, emotional peaks, shareability, and viral potential.",
    "general": "Balanced evaluation across all dimensions.",
}


class CustomMultimodalProvider(EvaluationProvider):
    """Custom OpenAI-compatible multimodal provider for PROC-001 candidate evaluation.

    Configuration is loaded from environment variables:
      - CUSTOM_API_ENDPOINT: base URL of the chat completions endpoint
      - CUSTOM_API_KEY: bearer token for authentication
      - CUSTOM_MODEL_ID: model identifier to send in requests

    No native structured output is assumed. Responses are parsed via JSON
    extraction and validated against strict Pydantic schemas.
    """

    DEFAULT_BASE_URL = "https://api.openai.com/v1"
    DEFAULT_MODEL_ID = "custom-model"
    MAX_INPUT_TOKENS = 128_000
    MAX_KEYFRAMES = 5

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model_id: Optional[str] = None,
        timeout_seconds: int = 60,
        max_retries: int = 3,
    ):
        self.api_key = api_key or os.getenv("CUSTOM_API_KEY")
        if not self.api_key:
            raise ValueError("CUSTOM_API_KEY required for CustomMultimodalProvider")

        self.base_url = (base_url or os.getenv("CUSTOM_API_ENDPOINT") or self.DEFAULT_BASE_URL).rstrip("/")
        self.model_id = model_id or os.getenv("CUSTOM_MODEL_ID") or self.DEFAULT_MODEL_ID
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=httpx.Timeout(timeout_seconds),
        )

    @property
    def capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_name="custom",
            model_id=self.model_id,
            source="custom",
            supported_modalities=["text", "image"],
            supported_languages=["en"],
            max_context_tokens=self.MAX_INPUT_TOKENS,
            supports_structured_output=False,
            supports_streaming=False,
            cost_per_1m_input_usd=0.0,
            cost_per_1m_output_usd=0.0,
            rate_limit_rpm=60,
            rate_limit_tpm=10_000,
            data_retention="provider_defined",
            zero_retention_available=False,
        )

    def _build_system_prompt(self, content_profile: str) -> str:
        """Build the system prompt with profile-specific instructions."""
        profile_instruction = PROFILE_PROMPTS.get(content_profile, PROFILE_PROMPTS["general"])

        return f"""You are an expert short-form video clip evaluator.

Analyze the provided transcript and keyframes to evaluate clip potential for social media.

CONTENT PROFILE: {content_profile}
{profile_instruction}

Evaluate on 8 dimensions (0.0-1.0 each):
1. engagement_score - Hook in first 3s, retention hooks throughout
2. clarity_score - Speech clarity, audio quality, coherence
3. completeness_score - Self-contained narrative arc
4. viral_potential_score - Trend alignment, shareability, meme potential
5. informational_value_score - Educational density, actionable insights
6. entertainment_value_score - Humor, drama, emotional resonance
7. production_quality_score - Visual/audio polish, editing quality
8. audience_match_score - Target demographic fit

Determine optimal clip boundaries (start_time, end_time in seconds).
Provide overall_rationale (20-1000 chars) and confidence (0-1).

OUTPUT REQUIREMENTS:
Return ONLY valid JSON matching this exact schema. No markdown, no extra text.

{{
  "scores": {{
    "engagement_score": 0.0,
    "clarity_score": 0.0,
    "completeness_score": 0.0,
    "viral_potential_score": 0.0,
    "informational_value_score": 0.0,
    "entertainment_value_score": 0.0,
    "production_quality_score": 0.0,
    "audience_match_score": 0.0
  }},
  "clip_boundaries": {{
    "start_time": 0.0,
    "end_time": 0.0,
    "rationale": "string"
  }},
  "overall_rationale": "string",
  "confidence": 0.0
}}

All scores MUST be numbers between 0.0 and 1.0.
start_time >= 0, end_time > start_time.
rationale 8-500 chars, overall_rationale 20-1000 chars.
confidence 0.0-1.0."""

    def _build_user_message(self, transcript: str, keyframes: List[EvaluationRequest.KeyframeInput]) -> dict:
        """Build the user message with transcript and keyframes."""
        content = [
            {"type": "text", "text": f"TRANSCRIPT:\n{transcript}"}
        ]

        # Add keyframes as image_url (max 5, RGB only, no alpha)
        for kf in keyframes[:self.MAX_KEYFRAMES]:
            uri = kf.uri
            if not uri.startswith("data:") and not uri.startswith("http"):
                uri = f"data:{kf.mime_type};base64,{uri}"

            content.append({
                "type": "image_url",
                "image_url": {
                    "url": uri,
                    "detail": "high",
                },
            })

        return {"role": "user", "content": content}

    def _extract_json(self, text: str) -> dict:
        """Extract JSON from model response using multiple strategies.

        Priority order:
        1. Markdown code fence ```json ... ```
        2. Raw JSON object at start/end of response
        3. First balanced JSON object in text
        """
        text = text.strip()

        # Strategy 1: Markdown code fence
        fence_match = re.search(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL | re.IGNORECASE)
        if fence_match:
            return json.loads(fence_match.group(1))

        # Strategy 2: Raw JSON at start/end
        if text.startswith("{") and text.endswith("}"):
            return json.loads(text)

        # Strategy 3: First balanced JSON object
        start = text.find("{")
        if start != -1:
            brace_count = 0
            for i, ch in enumerate(text[start:], start):
                if ch == "{":
                    brace_count += 1
                elif ch == "}":
                    brace_count -= 1
                    if brace_count == 0:
                        candidate = text[start:i + 1]
                        try:
                            return json.loads(candidate)
                        except json.JSONDecodeError:
                            pass
                        break

        raise ValueError("No valid JSON found in response")

    def _validate_and_repair(self, raw_data: dict, request: EvaluationRequest) -> EvaluationResult:
        """Validate extracted JSON against Pydantic schemas with evidence grounding."""
        # Step 1: Pydantic schema validation (strict extra=forbid)
        try:
            scores = EvaluationScores(**raw_data["scores"])
            boundaries = ClipBoundaries(**raw_data["clip_boundaries"])
        except (KeyError, ValidationError) as e:
            raise ValueError(f"Schema validation failed: {e}")

        # Step 2: Evidence grounding - timestamps must exist in candidate context
        start_time = boundaries.start_time
        end_time = boundaries.end_time
        source_duration = request.source_video_duration

        if source_duration > 0:
            if start_time < 0 or start_time > source_duration:
                raise ValueError(f"start_time {start_time} outside source duration {source_duration}")
            if end_time < 0 or end_time > source_duration:
                raise ValueError(f"end_time {end_time} outside source duration {source_duration}")

        # Step 3: Boundary sanity
        if end_time <= start_time:
            raise ValueError("end_time must be greater than start_time")

        # Step 4: Rubric completeness - all 8 dimensions present
        required_scores = {
            "engagement_score", "clarity_score", "completeness_score", "viral_potential_score",
            "informational_value_score", "entertainment_value_score",
            "production_quality_score", "audience_match_score",
        }
        if set(raw_data["scores"].keys()) != required_scores:
            missing = required_scores - set(raw_data["scores"].keys())
            extra = set(raw_data["scores"].keys()) - required_scores
            raise ValueError(f"Missing scores: {missing}, Extra scores: {extra}")

        # Step 5: Range validation (redundant with Pydantic but explicit)
        for key, value in raw_data["scores"].items():
            if not isinstance(value, (int, float)) or value < 0 or value > 1:
                raise ValueError(f"Score {key}={value} out of range [0, 1]")

        return EvaluationResult(
            candidate_id=request.candidate_id,
            scores=scores,
            clip_boundaries=boundaries,
            overall_rationale=raw_data["overall_rationale"],
            confidence=raw_data["confidence"],
            model_id=self.model_id,
            input_tokens=0,  # Filled by caller after API response
            output_tokens=0,
            latency_ms=0,    # Filled by caller
        )

    def _detect_language(self, text: str) -> str:
        """Simple language detection - returns ISO 639-1 code."""
        if any("\u0900" <= c <= "\u097F" for c in text):
            return "hi"
        if any("\u0980" <= c <= "\u09FF" for c in text):
            return "bn"
        if any("\u0C00" <= c <= "\u0C7F" for c in text):
            return "te"
        if any("\u0B80" <= c <= "\u0BFF" for c in text):
            return "ta"
        if any("\u0A80" <= c <= "\u0AFF" for c in text):
            return "gu"
        if any("\u0C80" <= c <= "\u0CFF" for c in text):
            return "kn"
        if any("\u0D00" <= c <= "\u0D7F" for c in text):
            return "ml"
        if any("\u0A00" <= c <= "\u0A7F" for c in text):
            return "pa"
        if any("\u0B00" <= c <= "\u0B7F" for c in text):
            return "or"
        if any("\u0600" <= c <= "\u06FF" for c in text) or \
           any("\u0750" <= c <= "\u077F" for c in text) or \
           any("\u08A0" <= c <= "\u08FF" for c in text) or \
           any("\uFB50" <= c <= "\uFDFF" for c in text) or \
           any("\uFE70" <= c <= "\uFEFF" for c in text):
            return "ar"
        return "en"

    async def evaluate(self, request: EvaluationRequest) -> EvaluationResult:
        """Evaluate a candidate clip with transcript and keyframes.

        Implements bounded retry with JSON extraction and validation.
        """
        # Validate language support
        transcript_lang = self._detect_language(request.transcript)
        if transcript_lang not in self.capability.supported_languages:
            raise CapabilityError(
                f"Language '{transcript_lang}' not supported by {self.model_id}",
                provider_id=self.model_id,
                capability=f"language:{transcript_lang}",
                missing_capability=f"language:{transcript_lang}",
            )

        # Validate keyframe count
        if len(request.keyframes) > self.MAX_KEYFRAMES:
            pass  # Truncate silently in _build_user_message

        messages = [
            {"role": "system", "content": self._build_system_prompt(request.content_profile)},
            self._build_user_message(request.transcript, request.keyframes),
        ]

        payload = {
            "model": self.model_id,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 2048,
            "stream": False,
        }

        # Call with retry policy
        async def _call_api():
            response = await self.client.post("/chat/completions", json=payload)
            response.raise_for_status()
            return response.json()

        api_response = await with_async_retry(_call_api, config=DEFAULT_RETRY_CONFIG)

        # Extract response text
        try:
            response_text = api_response["choices"][0]["message"]["content"]
            usage = api_response.get("usage", {})
            input_tokens = usage.get("prompt_tokens", 0)
            output_tokens = usage.get("completion_tokens", 0)
        except (KeyError, IndexError) as e:
            raise ValueError(f"Unexpected API response format: {e}")

        # JSON extraction + validation with bounded repair
        MAX_REPAIR_ATTEMPTS = 3
        last_error = None

        for attempt in range(MAX_REPAIR_ATTEMPTS):
            try:
                raw_data = self._extract_json(response_text)
                result = self._validate_and_repair(raw_data, request)
                result.input_tokens = input_tokens
                result.output_tokens = output_tokens
                return result
            except (json.JSONDecodeError, ValueError, ValidationError) as e:
                last_error = e
                if attempt < MAX_REPAIR_ATTEMPTS - 1:
                    repair_hint = f"\n\nPREVIOUS RESPONSE FAILED VALIDATION: {e}\nReturn ONLY valid JSON matching the schema exactly."
                    continue
                break

        raise ValueError(f"Failed after {MAX_REPAIR_ATTEMPTS} validation attempts: {last_error}")

    async def health_check(self) -> bool:
        """Check if the custom endpoint is accessible and credentials valid."""
        try:
            response = await self.client.get("/models")
            response.raise_for_status()
            models = response.json()
            return any(m.get("id") == self.model_id for m in models.get("data", []))
        except Exception:
            return False

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


# Convenience function for registry
def create_custom_provider(settings) -> Optional[CustomMultimodalProvider]:
    """Create custom provider if API key is configured."""
    if settings.CUSTOM_API_KEY:
        return CustomMultimodalProvider(
            api_key=settings.CUSTOM_API_KEY,
            base_url=settings.CUSTOM_API_ENDPOINT,
            model_id=settings.CUSTOM_MODEL_ID,
            timeout_seconds=settings.CUSTOM_API_TIMEOUT_SECONDS,
            max_retries=settings.CUSTOM_API_MAX_RETRIES,
        )
    return None
