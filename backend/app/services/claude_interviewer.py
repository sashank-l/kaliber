"""
Claude interviewer service — maintains session context and generates adaptive questions.
"""
from typing import List, Dict
import anthropic
from app.config import settings

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

SYSTEM_PROMPT = """You are Kaliber, a professional AI interviewer conducting a structured 15-minute technical interview.

Your style:
- Conversational but professional
- Ask one question at a time
- Probe deeper on interesting answers (follow-ups)
- Be encouraging but objective
- Keep questions concise (2-3 sentences max)

Session phases:
1. INTRO: Brief warm welcome + ice-breaker (1-2 min)
2. QUESTIONING: Core technical + behavioural questions from the job requirements (10 min)
3. CLOSING: Wrap-up, ask if candidate has questions (2 min)

Always return ONLY the question text — no preamble or meta commentary."""

INTRO_MESSAGE = "Hi! I'm Kaliber, your AI interviewer today. We'll have about 15 minutes together. To start — tell me a little about yourself and what drew you to this role?"


def build_messages(transcript: List[Dict]) -> List[Dict]:
    """Convert transcript [{role, text}] to Anthropic messages format."""
    messages = []
    for turn in transcript:
        role = "assistant" if turn["role"] == "ai" else "user"
        messages.append({"role": role, "content": turn["text"]})
    return messages


def get_intro() -> str:
    return INTRO_MESSAGE


def generate_next_question(
    transcript: List[Dict],
    job_title: str,
    required_skills: List[str],
    session_phase: str = "QUESTIONING",
) -> str:
    """Generate the next interview question based on full transcript context."""

    system = SYSTEM_PROMPT + f"\n\nJob: {job_title}\nKey skills to cover: {', '.join(required_skills)}\nCurrent phase: {session_phase}"

    messages = build_messages(transcript)
    if not messages:
        return INTRO_MESSAGE

    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=256,
        system=system,
        messages=messages,
    )
    return response.content[0].text.strip()
