"""Stage 2: Character & Lip-Sync (Rhubarb CLI + deterministic phoneme mapper) Agent."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from nammasteru.domain.rendering import MouthShape, PhonemeCue
from nammasteru.domain.scripting import EmotionTag, LessonScript, SceneBlock

VOWEL_TO_MOUTH = {
    "a": MouthShape.D,
    "e": MouthShape.C,
    "i": MouthShape.C,
    "o": MouthShape.E,
    "u": MouthShape.F,
    "m": MouthShape.A,
    "b": MouthShape.A,
    "p": MouthShape.A,
}


class CharacterLipSyncAgent:
    """Produces Rhubarb-compatible phoneme sync cues for Rive mascot rigs."""

    def __init__(self, assets_dir: Path) -> None:
        self.assets_dir = assets_dir
        self._rhubarb_bin = shutil.which("rhubarb")

    def generate_scene_lipsync(
        self,
        script: LessonScript,
        scene: SceneBlock,
        audio_path: Path,
        duration_sec: float,
    ) -> list[PhonemeCue]:
        """Generate timed PhonemeCue list and persist lipsync JSON."""
        scene_dir = self.assets_dir / script.script_id
        scene_dir.mkdir(parents=True, exist_ok=True)
        out_json = scene_dir / f"scene_{scene.scene_number}_lipsync.json"

        if self._rhubarb_bin:
            subprocess.run(
                [self._rhubarb_bin, "-f", "json", "-o", str(out_json), str(audio_path)],
                check=True,
                capture_output=True,
            )
            raw = json.loads(out_json.read_text(encoding="utf-8"))
            emotion = scene.dialogue[0].emotion if scene.dialogue else EmotionTag.HAPPY
            return [
                PhonemeCue(
                    start_sec=c["start"],
                    end_sec=c["end"],
                    mouth_shape=MouthShape(c["value"]),
                    emotion=emotion,
                )
                for c in raw.get("mouthCues", [])
            ]

        cues = self._map_dialogue_phonemes(scene, duration_sec)
        out_json.write_text(
            json.dumps([c.model_dump(mode="json") for c in cues], indent=2),
            encoding="utf-8",
        )
        return cues

    def _map_dialogue_phonemes(self, scene: SceneBlock, duration_sec: float) -> list[PhonemeCue]:
        words: list[tuple[str, EmotionTag]] = []
        for line in scene.dialogue:
            for w in line.text.split():
                words.append((w.lower(), line.emotion))

        if not words:
            return [PhonemeCue(start_sec=0.0, end_sec=duration_sec, mouth_shape=MouthShape.X)]

        step = duration_sec / len(words)
        cues: list[PhonemeCue] = []
        for idx, (word, emotion) in enumerate(words):
            shape = MouthShape.B
            for ch in word:
                if ch in VOWEL_TO_MOUTH:
                    shape = VOWEL_TO_MOUTH[ch]
                    break
            cues.append(
                PhonemeCue(
                    start_sec=round(idx * step, 3),
                    end_sec=round((idx + 1) * step, 3),
                    mouth_shape=shape,
                    emotion=emotion,
                )
            )
        return cues
