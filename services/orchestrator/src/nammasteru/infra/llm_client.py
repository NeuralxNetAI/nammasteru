"""Layer 3: Local Model Server client (Ollama + deterministic offline mock)."""

from __future__ import annotations

import json
import re
from typing import Protocol
from urllib.parse import urlparse

import httpx

from nammasteru.domain.curriculum import GradeBand
from nammasteru.domain.scripting import EmotionTag, ScriptTier

VALID_EMOTIONS = {e.value for e in EmotionTag}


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


def _extract_json_object(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    return json.loads(cleaned)


def _normalize_script_payload(data: dict, title: str, latex_formulas: list[str]) -> dict:
    """Normalize minor LLM schema variations into valid LessonScript fields."""
    scenes_in = data.get("scenes") or []
    normalized_scenes = []
    for idx, scene in enumerate(scenes_in, start=1):
        dialogue_in = scene.get("dialogue") or []
        norm_dialogue = []
        for line in dialogue_in:
            emo = str(line.get("emotion", "happy")).lower()
            if emo not in VALID_EMOTIONS:
                emo = "happy"
            text = str(line.get("text", "")).strip()
            if text:
                norm_dialogue.append(
                    {
                        "speaker": str(line.get("speaker", "Pip the Owl"))[:64],
                        "text": text[:500],
                        "emotion": emo,
                    }
                )
        if not norm_dialogue:
            norm_dialogue.append({"speaker": "Pip the Owl", "text": f"Let's explore {title}!", "emotion": "happy"})
        dur = int(scene.get("duration_sec", 25))
        dur = max(5, min(180, dur))
        normalized_scenes.append(
            {
                "scene_number": int(scene.get("scene_number") or idx),
                "heading": (str(scene.get("heading") or "").strip() or f"Scene {idx}: {title}")[:120],
                "duration_sec": dur,
                "visual_cue": (str(scene.get("visual_cue") or "").strip() or f"Pip the Owl illustrates {title}.")[:500],
                "latex_expressions": [str(x) for x in (scene.get("latex_expressions") or latex_formulas[:2])],
                "dialogue": norm_dialogue,
            }
        )
    if not normalized_scenes:
        normalized_scenes.append(
            {
                "scene_number": 1,
                "heading": f"Meet Pip: {title}",
                "duration_sec": 25,
                "visual_cue": f"Pip the Owl introduces {title}.",
                "latex_expressions": latex_formulas[:2],
                "dialogue": [{"speaker": "Pip the Owl", "text": f"Hi friends! Today we learn {title}!", "emotion": "excited"}],
            }
        )

    return {
        "comedic_hook": (str(data.get("comedic_hook") or "").strip() or f"Pip the Owl has a funny surprise about {title}!")[:400],
        "syllabus_analogy": (str(data.get("syllabus_analogy") or "").strip() or f"Think of {title} like sharing snacks with friends.")[:600],
        "exam_summary_30s": (str(data.get("exam_summary_30s") or "").strip() or f"Quick recap: {title} is easy when we go step by step!")[:500],
        "scenes": normalized_scenes,
    }


class OllamaLLMClient:
    """Local Ollama client restricted strictly to loopback addresses."""

    def __init__(self, base_url: str = "http://127.0.0.1:11434", model: str = "llama3.2:3b") -> None:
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
            f"Create a playful, kid-friendly (ages 5-10, {grade_band.value}) lesson script for '{title}' "
            f"(topic_id={topic_id}, tier={tier.value}).\n"
            f"Context: {' '.join(context_chunks[:3]) or title}\n"
            f"LaTeX formulas: {latex_formulas}\n"
            f"{f'Fix these safety/syntax issues: {feedback}' if feedback else ''}\n"
            "Return ONLY a JSON object with exact keys:\n"
            '- "comedic_hook": string\n'
            '- "syllabus_analogy": string\n'
            '- "exam_summary_30s": string\n'
            '- "scenes": list of 2 objects, each with keys: '
            '"scene_number" (int), "heading" (str), "duration_sec" (int 10-45), '
            '"visual_cue" (str), "latex_expressions" (list of str), '
            '"dialogue" (list of {speaker, text, emotion} where emotion is one of: '
            "happy, curious, excited, encouraging, thoughtful, celebrating)."
        )
        with httpx.Client(timeout=300.0) as client:
            resp = client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "format": "json",
                    "stream": False,
                    "options": {"num_predict": 700, "temperature": 0.4},
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are Pip the Owl, a warm primary-school teacher for ages 5-10. "
                                "Keep sentences short, cheerful, safe, and free of URLs or PII. Output valid JSON only."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                },
            )
            resp.raise_for_status()
            content = resp.json()["message"]["content"]
            parsed = _extract_json_object(content)
            return _normalize_script_payload(parsed, title=title, latex_formulas=latex_formulas)
