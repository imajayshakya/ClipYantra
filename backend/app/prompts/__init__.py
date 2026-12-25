"""ClipYantra Prompts Package."""

from pathlib import Path

PROMPTS_DIR = Path(__file__).parent / "story_generation"

PROMPT_FILES = {
    "base": "base.txt",
    "educational": "educational.txt",
    "entertainment": "entertainment.txt",
    "marketing": "marketing.txt",
    "documentary": "documentary.txt",
}


def load_prompt(profile: str = "base") -> str:
    """Load a prompt template by profile name."""
    filename = PROMPT_FILES.get(profile, PROMPT_FILES["base"])
    prompt_path = PROMPTS_DIR / filename
    if prompt_path.exists():
        return prompt_path.read_text(encoding="utf-8")
    return ""


def list_available_profiles() -> list[str]:
    """List available prompt profiles."""
    return list(PROMPT_FILES.keys())


__all__ = ["load_prompt", "list_available_profiles", "PROMPT_FILES", "PROMPTS_DIR"]