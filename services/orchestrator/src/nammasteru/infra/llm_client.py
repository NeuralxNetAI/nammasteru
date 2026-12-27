"""Layer 3: Local Model Server client (Ollama + deterministic offline mock)."""

from __future__ import annotations

import json
from typing import Protocol
from urllib.parse import urlparse

import httpx

from nammasteru.domain.curriculum import GradeBand
from nammasteru.domain.scripting import ScriptTier


class LLMClient(Protocol):
    """Protocol for local script generation models."""

    def generate_script_json(
        self,
        *,
        topic_id: str,
        title: str,
        grade_band: GradeBand,
        tier: ScriptTier,
        context_chunks: list[str],
        latex_formulas: list[str],
        feedback: str | None = None,
    ) -> dict: ...


class MockLocalLLMClient:
    """Deterministic offline script generator for local dev and automated testing."""

    def generate_script_json(
        self,
        *,
        topic_id: str,
        title: str,
        grade_band: GradeBand,
        tier: ScriptTier,
        context_chunks: list[str],
        latex_formulas: list[str],
        feedback: str | None = None,
    ) -> dict:
        snippet = (context_chunks[0][:140] if context_chunks else title).strip()
        if tier == ScriptTier.TIER_A_ANALOGY:
            hook = f"Pip the Owl tried to count {title} using jellybeans and dropped the jar!"
            analogy = f"Think of {title} like sharing pizza slices equally with your friends."
            pacing_note = "Slow, playful story pace with a concrete everyday analogy."
        elif tier == ScriptTier.TIER_C_QUICK_REVISION:
            hook = f"30-second lightning challenge: Can you beat Pip the Owl on {title}?"
            analogy = f"Remember the golden shortcut for {title}: spot the pattern first!"
            pacing_note = "Fast recap with punchy visual cues."
        else:
            hook = f"Guess what? {title} hides inside your favorite playground games!"
            analogy = f"{title} works just like building blocks stacked step by step."
            pacing_note = "Balanced step-by-step explanation."

        return {
            "comedic_hook": hook,
            "syllabus_analogy": analogy,
            "exam_summary_30s": f"Key takeaway for {title}: {snippet}. Practice one step at a time!",
            "scenes": [
                {
                    "scene_number": 1,
                    "heading": f"Meet Pip: {title}",
                    "duration_sec": 25,
                    "visual_cue": f"Pip the Owl waves beside a colorful chalkboard showing {title}. {pacing_note}",
                    "latex_expressions": latex_formulas[:2],
                    "dialogue": [
                        {
                            "speaker": "Pip the Owl",
                            "text": hook,
                            "emotion": "excited",
                        },
                        {
                            "speaker": "Pip the Owl",
                            "text": analogy,
                            "emotion": "curious",
                        },
                    ],
                },
                {
                    "scene_number": 2,
                    "heading": "Let's Try It Together!",
                    "duration_sec": 35,
                    "visual_cue": f"Animated step-by-step diagram illustrating {title} for {grade_band.value}.",
                    "latex_expressions": latex_formulas[:2],
                    "dialogue": [
                        {
                            "speaker": "Pip the Owl",
                            "text": f"Look closely! {snippet}. You are doing great!",
                            "emotion": "encouraging",
                        },
                        {
                            "speaker": "Pip the Owl",
                            "text": "Hooray! Let's do a quick 30-second recap before our quiz.",
                            "emotion": "celebrating",
                        },
                    ],
                },
            ],
        }


class OllamaLLMClient:
    """Local Ollama client restricted strictly to loopback addresses."""

    def __init__(self, base_url: str = "http://127.0.0.1:11434", model: str = "qwen2.5-coder:7b") -> None:
        parsed = urlparse(base_url)
        if parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Offline security policy requires Ollama base_url to be localhost/loopback.")
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate_script_json(
        self,
        *,
        topic_id: str,
        title: str,
        grade_band: GradeBand,
        tier: ScriptTier,
        context_chunks: list[str],
        latex_formulas: list[str],
        feedback: str | None = None,
    ) -> dict:
        prompt = (
            f"Create a child-friendly (ages 5-10, {grade_band.value}) lesson script for '{title}' "
            f"(topic_id={topic_id}, tier={tier.value}). "
            f"Context: {' '.join(context_chunks[:3])}. "
            f"LaTeX formulas: {latex_formulas}. "
            f"{f'Fix these issues: {feedback}' if feedback else ''} "
            "Return valid JSON with keys: comedic_hook, syllabus_analogy, exam_summary_30s, scenes."
        )
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "format": "json",
                    "stream": False,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a gentle primary-school teacher and mascot scriptwriter. Output JSON only.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                },
            )
            resp.raise_for_status()
            content = resp.json()["message"]["content"]
            return json.loads(content)
