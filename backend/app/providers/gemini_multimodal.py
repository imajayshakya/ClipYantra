"""Gemini 4 Hydrogen multimodal provider for PROC-001 candidate evaluation."""

import base64
import json
import os
from pathlib import Path
from typing import List, Optional
import httpx
from google import genai
from google.genai import types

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


# Profile-specific system prompts
PROFILE_PROMPTS = {
    "podcast": "Focus on speaker clarity, topic depth, actionable insights, and conversational flow.",
    "educational": "Prioritize informational density, concept clarity, tutorial value, and learning outcomes.",
    "gaming": "Weight entertainment, highlight moments, skill demonstration, and viewer engagement.",
    "entertainment": "Emphasize humor, surprise, emotional peaks, shareability, and viral potential.",
    "general": "Balanced evaluation across all dimensions.",
}


class GeminiMultimodalProvider(EvaluationProvider):
    """Gemini 4 Hydrogen adapter for PROC-001 candidate evaluation."""

    MODEL_ID = "gemini-4-hydrogen"
    MAX_INPUT_TOKENS = 1_000_000
    MAX_OUTPUT_TOKENS = 64_000
    MAX_KEYFRAMES = 5

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY required for GeminiMultimodalProvider")
        self.client = genai.Client(api_key=self.api_key)

        # Pre-compile schema for structured output
        self._response_schema = self._build_response_schema()

    @property
    def capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_name="gemini",
            model_id=self.MODEL_ID,
            source="google_ai_studio",
            supported_modalities=["text", "image", "video"],
            supported_languages=[
                "en", "hi", "bn", "te", "ta", "mr", "gu", "kn", "ml", "pa", "or", "as", "ur",
                "es", "fr", "de", "zh", "ja", "ko", "pt", "ru", "ar", "it", "nl", "pl", "tr",
                "vi", "th", "id", "ms", "tl", "sw", "am", "zu", "af", "sq", "eu", "ca", "cy",
                "da", "et", "fi", "gl", "ka", "ht", "hu", "is", "ga", "lv", "lt", "mk", "mt",
                "no", "ro", "sr", "sk", "sl", "sv"
            ],
            max_context_tokens=self.MAX_INPUT_TOKENS,
            supports_structured_output=True,
            supports_streaming=True,
            cost_per_1m_input_usd=0.35,  # Free tier pricing
            cost_per_1m_output_usd=1.05,
            rate_limit_rpm=1000,  # Tier 1 default
            rate_limit_tpm=250_000,
            data_retention="none_on_paid_tier",
            zero_retention_available=True,
        )

    def _build_response_schema(self) -> dict:
        """Build the JSON schema for structured output validation."""
        return {
            "type": "json_schema",
            "json_schema": {
                "name": "evaluation_result",
                "strict": True,
                "schema": {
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
            }
        }

    def _prepare_content(self, keyframes: List[EvaluationRequest.KeyframeInput]) -> List[types.Part]:
        """Prepare keyframe content for Gemini API as Part objects."""
        content = []
        for kf in keyframes[:self.MAX_KEYFRAMES]:
            # Handle different URI formats
            if kf.uri.startswith("data:"):
                # Base64 data URI
                b64_data = kf.uri.split(",")[1] if "," in kf.uri else kf.uri
                # Add padding if needed for base64
                padding = 4 - len(b64_data) % 4
                if padding != 4:
                    b64_data += "=" * padding
                content.append(types.Part.from_bytes(
                    data=base64.b64decode(b64_data),
                    mime_type=kf.mime_type
                ))
            elif kf.uri.startswith("http"):
                # HTTPS URL
                content.append(types.Part.from_uri(
                    file_uri=kf.uri,
                    mime_type=kf.mime_type
                ))
            else:
                # Assume File API URI or local path - upload if local
                if Path(kf.uri).exists():
                    uploaded = self.client.files.upload(file=kf.uri)
                    # Wait for ACTIVE state
                    while uploaded.state != "ACTIVE":
                        import time
                        time.sleep(0.5)
                        uploaded = self.client.files.get(name=uploaded.name)
                    content.append(types.Part.from_uri(
                        file_uri=uploaded.uri,
                        mime_type=uploaded.mime_type
                    ))
                elif kf.uri.startswith("file://") or kf.uri.startswith("gs://") or kf.uri.startswith("https://"):
                    # Known remote URI schemes
                    content.append(types.Part.from_uri(
                        file_uri=kf.uri,
                        mime_type=kf.mime_type
                    ))
                else:
                    # Looks like a local path but doesn't exist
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

        # Prepare content for Gemini
        # First user message with text prompt
        # Second user message with keyframes
        contents = [
            types.Content(role="user", parts=[types.Part(text=prompt)]),
            types.Content(role="user", parts=keyframe_content),
        ]

        # Call with retry policy
        async def _call_api():
            return await self.client.aio.models.generate_content(
                model=self.MODEL_ID,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=self._response_schema,
                    temperature=0.1,
                    max_output_tokens=2048,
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
                raise ValueError("Empty response from Gemini")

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
                model_id=self.MODEL_ID,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=0,  # Will be filled by caller
            )

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            raise ValueError(f"Failed to parse Gemini response: {e}")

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
        """Check if Gemini API is accessible and credentials valid."""
        try:
            # Simple model list call to verify auth
            models = self.client.models.list()
            return any(m.name == self.MODEL_ID for m in models)
        except Exception:
            return False