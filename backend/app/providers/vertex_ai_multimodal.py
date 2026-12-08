"""Google Cloud Vertex AI Gemini multimodal provider for PROC-001 candidate evaluation.

Uses Vertex AI with Application Default Credentials (ADC) or service account JSON.
Same model capabilities as Google AI Studio, but with Vertex AI endpoint and project-based auth.
"""

import base64
import json
import os
from pathlib import Path
from typing import List, Optional
import vertexai
from vertexai.generative_models import GenerativeModel, Part
from google.auth import default as google_auth_default
from google.auth.exceptions import DefaultCredentialsError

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


# Profile-specific system prompts (same as Google AI Studio)
PROFILE_PROMPTS = {
    "podcast": "Focus on speaker clarity, topic depth, actionable insights, and conversational flow.",
    "educational": "Prioritize informational density, concept clarity, tutorial value, and learning outcomes.",
    "gaming": "Weight entertainment, highlight moments, skill demonstration, and viewer engagement.",
    "entertainment": "Emphasize humor, surprise, emotional peaks, shareability, and viral potential.",
    "general": "Balanced evaluation across all dimensions.",
}


class VertexAIMultimodalProvider(EvaluationProvider):
    """Vertex AI Gemini adapter for PROC-001 candidate evaluation.

    Uses Google Cloud Vertex AI with ADC or service account authentication.
    Supports native video via Vertex AI File API.
    """

    MODEL_ID = "gemini-4-hydrogen"  # Logical model name
    MAX_INPUT_TOKENS = 1_000_000
    MAX_OUTPUT_TOKENS = 64_000
    MAX_KEYFRAMES = 5

    def __init__(
        self,
        project: str,
        location: str = "us-central1",
        credentials_path: Optional[str] = None,
    ):
        self.project = project
        self.location = location
        self.credentials_path = credentials_path

        # Initialize Vertex AI with credentials
        if credentials_path and os.path.exists(credentials_path):
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = credentials_path
            credentials, _ = google_auth_default()
        else:
            # Use ADC (Application Default Credentials)
            try:
                credentials, _ = google_auth_default()
            except DefaultCredentialsError as e:
                raise ValueError(
                    "No Google Cloud credentials found. Set GOOGLE_APPLICATION_CREDENTIALS "
                    "or run 'gcloud auth application-default login'"
                ) from e

        # Initialize Vertex AI SDK
        vertexai.init(project=self.project, location=self.location, credentials=credentials)

        # Create model instance
        self.model = GenerativeModel(self.MODEL_ID)

        # Build response schema for structured output
        self._response_schema = self._build_response_schema()

    @property
    def capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_name="vertex_ai_gemini",
            model_id=self.MODEL_ID,
            source="vertex_ai",
            supported_modalities=["text", "image", "video"],  # Native video support
            supported_languages=[
                "en", "hi", "bn", "te", "ta", "mr", "gu", "kn", "ml", "pa", "or", "as", "ur",
                "es", "fr", "de", "zh", "ja", "ko", "pt", "ru", "ar", "it", "nl", "pl", "tr",
                "vi", "th", "id", "ms", "tl", "sw", "am", "zu", "af", "sq", "eu", "ca", "cy",
                "da", "et", "fi", "gl", "ka", "ht", "hu", "is", "ga", "lv", "lt", "mk", "mt",
                "no", "ro", "sr", "sk", "sl", "sv"
            ],
            max_context_tokens=self.MAX_INPUT_TOKENS,
            supports_structured_output=True,  # Via response_schema
            supports_streaming=True,
            cost_per_1m_input_usd=0.35,  # Vertex AI pricing (varies by region)
            cost_per_1m_output_usd=1.05,
            rate_limit_rpm=1000,  # Project-level quota
            rate_limit_tpm=250_000,
            data_retention="none_on_paid_tier",
            zero_retention_available=True,
        )

    def _build_response_schema(self) -> dict:
        """Build the JSON schema for structured output validation (same as Gemini direct)."""
        return {
            "type": "object",
            "properties": {
                "scores": {
                    "type": "object",
                    "properties": {
                        "engagement_score": {"type": "number", "minimum": 0, "maximum": 1},
                        "clarity_score": {"type": "number", "minimum": 0, "maximum": 1},
                        "completeness_score": {"type": "number", "minimum": 0, "maximum": 1},
                        "viral_potential_score": {"type": "number", "minimum": 0, "maximum": 1},
                        "informational_value_score": {"type": "number", "minimum": 0, "maximum": 1},
                        "entertainment_value_score": {"type": "number", "minimum": 0, "maximum": 1},
                        "production_quality_score": {"type": "number", "minimum": 0, "maximum": 1},
                        "audience_match_score": {"type": "number", "minimum": 0, "maximum": 1},
                    },
                    "required": [
                        "engagement_score", "clarity_score", "completeness_score",
                        "viral_potential_score", "informational_value_score",
                        "entertainment_value_score", "production_quality_score",
                        "audience_match_score"
                    ],
                    "additionalProperties": False,
                },
                "clip_boundaries": {
                    "type": "object",
                    "properties": {
                        "start_time": {"type": "number", "minimum": 0},
                        "end_time": {"type": "number", "minimum": 0},
                        "rationale": {"type": "string", "minLength": 8, "maxLength": 500},
                    },
                    "required": ["start_time", "end_time", "rationale"],
                    "additionalProperties": False,
                },
                "overall_rationale": {"type": "string", "minLength": 20, "maxLength": 1000},
                "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            },
            "required": ["scores", "clip_boundaries", "overall_rationale", "confidence"],
            "additionalProperties": False,
        }

    def _prepare_content(self, keyframes: List[EvaluationRequest.KeyframeInput]) -> List[Part]:
        """Prepare keyframe content for Vertex AI as Part objects."""
        content = []
        for kf in keyframes[:self.MAX_KEYFRAMES]:
            if kf.uri.startswith("data:"):
                # Base64 data URI
                b64_data = kf.uri.split(",")[1] if "," in kf.uri else kf.uri
                # Add padding if needed for base64
                padding = 4 - len(b64_data) % 4
                if padding != 4:
                    b64_data += "=" * padding
                content.append(Part.from_data(
                    data=base64.b64decode(b64_data),
                    mime_type=kf.mime_type
                ))
            elif kf.uri.startswith("gs://"):
                # GCS URI - Vertex AI can fetch directly
                content.append(Part.from_uri(
                    uri=kf.uri,
                    mime_type=kf.mime_type
                ))
            elif kf.uri.startswith("http"):
                # Public HTTPS - download and convert to base64
                import httpx
                try:
                    resp = httpx.get(kf.uri, timeout=30.0)
                    resp.raise_for_status()
                    content.append(Part.from_data(
                        data=resp.content,
                        mime_type=kf.mime_type or "image/jpeg"
                    ))
                except Exception as e:
                    raise ValueError(f"Failed to fetch keyframe from {kf.uri}: {e}")
            else:
                # Local file - read and convert to base64
                path = Path(kf.uri)
                if path.exists():
                    with open(path, "rb") as f:
                        data = f.read()
                    content.append(Part.from_data(
                        data=data,
                        mime_type=kf.mime_type or "image/jpeg"
                    ))
                else:
                    raise ValueError(f"Keyframe file not found: {kf.uri}")
        return content

    def _build_prompt(self, transcript: str, content_profile: str) -> str:
        """Build the evaluation prompt with profile-specific instructions."""
        profile_instruction = PROFILE_PROMPTS.get(content_profile, PROFILE_PROMPTS["general"])

        return f"""Analyze this candidate clip for short-form video potential.

TRANSCRIPT:
{transcript}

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

Return JSON matching the provided schema exactly."""

    async def evaluate(self, request: EvaluationRequest) -> EvaluationResult:
        """Evaluate a candidate clip with transcript and keyframes."""
        # Validate language support
        transcript_lang = self._detect_language(request.transcript)
        if transcript_lang not in self.capability.supported_languages:
            raise CapabilityError(
                f"Language '{transcript_lang}' not supported by {self.MODEL_ID}",
                provider_id=self.MODEL_ID,
                capability=f"language:{transcript_lang}",
                missing_capability=f"language:{transcript_lang}"
            )

        # Build the prompt
        prompt = self._build_prompt(request.transcript, request.content_profile)
        keyframe_content = self._prepare_content(request.keyframes)

        # Prepare content for Vertex AI
        contents = [
            Part.from_text(prompt),
            *keyframe_content,
        ]

        # Call with retry policy
        async def _call_api():
            # Vertex AI generate_content is sync, run in executor
            import asyncio
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None,
                lambda: self.model.generate_content(
                    contents=contents,
                    generation_config={
                        "response_mime_type": "application/json",
                        "response_schema": self._response_schema,
                        "temperature": 0.1,
                        "max_output_tokens": 2048,
                    }
                )
            )

        response = await with_async_retry(_call_api, config=DEFAULT_RETRY_CONFIG)

        # Parse validated response
        return self._parse_response(response, request.candidate_id)

    def _parse_response(self, response, candidate_id: str) -> EvaluationResult:
        """Parse and validate the structured response."""
        try:
            output_text = response.text
            if not output_text:
                raise ValueError("Empty response from Vertex AI Gemini")

            # Parse JSON
            data = json.loads(output_text)

            # Extract usage if available
            usage = getattr(response, 'usage_metadata', None)
            input_tokens = usage.prompt_token_count if usage else 0
            output_tokens = usage.candidates_token_count if usage else 0

            # Build result
            scores = EvaluationScores(**data["scores"])
            boundaries = ClipBoundaries(**data["clip_boundaries"])

            return EvaluationResult(
                candidate_id=candidate_id,
                scores=scores,
                clip_boundaries=boundaries,
                overall_rationale=data["overall_rationale"],
                confidence=data["confidence"],
                model_id=f"vertex_ai/{self.MODEL_ID}",
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=0,  # Will be filled by caller
            )

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            raise ValueError(f"Failed to parse Vertex AI response: {e}")

    def _detect_language(self, text: str) -> str:
        """Simple language detection - returns ISO 639-1 code."""
        # Check for Devanagari script (Hindi, Marathi, etc.)
        if any('\u0900' <= c <= '\u097F' for c in text):
            return "hi"
        # Check for Bengali script
        if any('\u0980' <= c <= '\u09FF' for c in text):
            return "bn"
        # Check for Telugu script
        if any('\u0C00' <= c <= '\u0C7F' for c in text):
            return "te"
        # Check for Tamil script
        if any('\u0B80' <= c <= '\u0BFF' for c in text):
            return "ta"
        # Check for Gujarati script
        if any('\u0A80' <= c <= '\u0AFF' for c in text):
            return "gu"
        # Check for Kannada script
        if any('\u0C80' <= c <= '\u0CFF' for c in text):
            return "kn"
        # Check for Malayalam script
        if any('\u0D00' <= c <= '\u0D7F' for c in text):
            return "ml"
        # Check for Gurmukhi script (Punjabi)
        if any('\u0A00' <= c <= '\u0A7F' for c in text):
            return "pa"
        # Check for Odia script
        if any('\u0B00' <= c <= '\u0B7F' for c in text):
            return "or"
        # Default to English
        return "en"

    async def health_check(self) -> bool:
        """Check if Vertex AI endpoint is accessible and credentials valid."""
        try:
            # Simple test call
            import asyncio
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.model.generate_content(
                    contents=[Part.from_text("test")],
                    generation_config={"max_output_tokens": 10}
                )
            )
            return response.text is not None
        except Exception:
            return False