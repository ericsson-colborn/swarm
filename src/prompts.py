"""Prompt loading utilities."""

from pathlib import Path

PROMPTS_DIR = Path(__file__).parent.parent / "agent_prompts"


def load_prompt(filename: str) -> str:
    """Load agent prompt from markdown file."""
    path = PROMPTS_DIR / filename
    if path.exists():
        return path.read_text()
    raise FileNotFoundError(f"Prompt file not found: {path}")
