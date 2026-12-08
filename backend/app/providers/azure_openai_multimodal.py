"""Azure OpenAI multimodal provider for PROC-001 candidate evaluation.

Uses Azure OpenAI Service with Entra ID (DefaultAzureCredential) or API key authentication.
Same model capabilities as OpenAI direct, but with Azure-specific deployment names and endpoints.
"""

import base64
import json
import os
from pathlib import Path
from typing import List, Optional
from openai import AsyncAzureOpenAI
from azure.identity.aio import DefaultAzureCredential, get_bearer_token_provider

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


# Profile-specific system prompts (same as OpenAI direct)
PROFILE_PROMPTS = {
    "podcast": "Focus on speaker clarity, topic depth, actionable insights, and conversational flow.",
    "educational": "Prioritize informational density, concept clarity, tutorial value, and learning outcomes.",
    "gaming": "Weight entertainment, highlight moments, skill demonstration, and viewer engagement.",
    "entertainment": "Emphasize humor, surprise, emotional peaks, shareability, and viral potential.",
    "general": "Balanced evaluation across all dimensions.",
}


class AzureOpenAIMultimodalProvider(EvaluationProvider):
    """Azure OpenAI adapter for PROC-001 candidate evaluation.

    Uses Azure OpenAI Service with the Responses API for structured output.
    Requires: endpoint, deployment_name, and either api_key or Entra ID credentials.
    """

    MODEL_ID = "gpt-4o-mini"  # Logical model name; maps to Azure deployment
    MAX_INPUT_TOKENS = 128_000
    MAX_OUTPUT_TOKENS = 16_384
    MAX_KEYFRAMES = 5

    def __init__(
        self,
        endpoint: str,
        deployment_name: str,
        api_key: Optional[str] = None,
        api_version: str = "2024-12-01-preview",
    ):
        self.endpoint = endpoint.rstrip("/")
        self.deployment_name = deployment_name
        self.api_version = api_version

        # Build client with appropriate authentication
        if api_key:
            # API key authentication
            self.client = AsyncAzureOpenAI(
                azure_endpoint=self.endpoint,
                api_key=api_key,
                api_version=self.api_version,
            )
        else:
            # Entra ID / DefaultAzureCredential (managed identity, Azure CLI, etc.)
            credential = DefaultAzureCredential()
            token_provider = get_bearer_token_provider(
                credential, "https://cognitiveservices.azure.com/.default"
            )
            self.client = AsyncAzureOpenAI(
                azure_endpoint=self.endpoint,
                azure_ad_token_provider=token_provider,
                api_version=self.api_version,
            )

        # JSON schema for structured output (same as OpenAI direct)
        self._response_schema = self._build_response_schema()

    @property
    def capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_name="azure_openai",
            model_id=self.MODEL_ID,
            source="azure",
            supported_modalities=["text", "image"],  # No native video
            supported_languages=[
                "en", "hi", "bn", "te", "ta", "mr", "gu", "kn", "ml", "pa", "or", "as", "ur",
                "es", "fr", "de", "zh", "ja", "ko", "pt", "ru", "ar", "it", "nl", "pl", "tr",
                "vi", "th", "id", "ms", "tl", "sw", "am", "zu", "af", "sq", "eu", "ca", "cy",
                "da", "et", "fi", "gl", "ka", "ht", "hu", "is", "ga", "lv", "lt", "mk", "mt",
                "no", "ro", "sr", "sk", "sl", "sv"
            ],
            max_context_tokens=self.MAX_INPUT_TOKENS,
            supports_structured_output=True,  # Via Responses API with json_schema
            supports_streaming=True,
            cost_per_1m_input_usd=0.15,  # Same as OpenAI direct (Azure pricing varies by region)
            cost_per_1m_output_usd=0.60,
            rate_limit_rpm=500,  # Depends on Azure deployment quota
            rate_limit_tpm=200_000,
            data_retention="30_days_default_zero_retention_enterprise",
            zero_retention_available=True,
        )

    def _build_response_schema(self) -> dict:
        """Build the JSON schema for structured output validation (same as OpenAI direct)."""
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
                                "rationale": {"type": "string", "minLength": 10, "maxLength": 500},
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

    def _prepare_content(self, keyframes: List[EvaluationRequest.KeyframeInput]) -> List[dict]:
        """Prepare keyframe content for Azure OpenAI API (frames only, base64 or URL)."""
        content = []
        for kf in keyframes[:self.MAX_KEYFRAMES]:
            if kf.uri.startswith("data:"):
                # Base64 data URI
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": kf.uri,
                        "detail": "high",
                    }
                })
            elif kf.uri.startswith("http"):
                # HTTPS URL
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": kf.uri,
                        "detail": "high",
                    }
                })
            else:
                # Local file - read and encode as base64
                path = Path(kf.uri)
                if path.exists():
                    with open(path, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode()
                    mime = kf.mime_type or "image/jpeg"
                    content.append({
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime};base64,{b64}",
                            "detail": "high",
                        }
                    })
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

        # Build messages
        prompt = self._build_prompt(request.transcript, request.content_profile)
        keyframe_content = self._prepare_content(request.keyframes)

        messages = [
            {"role": "system", "content": "You are an expert short-form video content evaluator. Return only valid JSON matching the provided schema."},
            {"role": "user", "content": [
                {"type": "text", "text": prompt},
                *keyframe_content,
            ]},
        ]

        # Call with retry policy using Responses API for structured output
        async def _call_api():
            return await self.client.responses.create(
                model=self.deployment_name,  # Azure uses deployment name
                input=messages,
                text={
                    "format": self._response_schema,
                },
                temperature=0.1,
                max_output_tokens=2048,
            )

        response = await with_async_retry(_call_api, config=DEFAULT_RETRY_CONFIG)

        # Parse validated response
        return self._parse_response(response, request.candidate_id)

    def _parse_response(self, response, candidate_id: str) -> EvaluationResult:
        """Parse and validate the structured response."""
        try:
            output_text = response.output_text
            if not output_text:
                raise ValueError("Empty response from Azure OpenAI")

            data = json.loads(output_text)

            # Extract usage
            usage = response.usage
            input_tokens = usage.input_tokens if usage else 0
            output_tokens = usage.output_tokens if usage else 0

            # Build result
            scores = EvaluationScores(**data["scores"])
            boundaries = ClipBoundaries(**data["clip_boundaries"])

            return EvaluationResult(
                candidate_id=candidate_id,
                scores=scores,
                clip_boundaries=boundaries,
                overall_rationale=data["overall_rationale"],
                confidence=data["confidence"],
                model_id=f"azure/{self.MODEL_ID}",
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=0,  # Will be filled by caller
            )

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            raise ValueError(f"Failed to parse Azure OpenAI response: {e}")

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
        """Check if Azure OpenAI endpoint is accessible and credentials valid."""
        try:
            # Simple models list call to verify auth
            models = await self.client.models.list()
            # Azure returns deployments; check if our deployment exists
            return any(m.id == self.deployment_name for m in models)
        except Exception:
            return False