"""Stage 2.5: Voice & Audio (Kokoro ONNX neural TTS + espeak-ng + offline PCM WAV) Agent."""

from __future__ import annotations

import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path

import soundfile as sf

from nammasteru.domain.scripting import LessonScript, SceneBlock


class VoiceAudioAgent:
    """Synthesizes offline .wav voiceover tracks using Kokoro ONNX, espeak-ng, or PCM fallback."""

    def __init__(self, assets_dir: Path, models_dir: Path | None = None, voice: str = "af_heart") -> None:
        self.assets_dir = assets_dir
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir = models_dir or (assets_dir.parent / "models")
        self.voice = voice
        self._espeak_bin = shutil.which("espeak-ng") or shutil.which("espeak")
        self._kokoro = self._try_load_kokoro()

    def _try_load_kokoro(self):
        model_path = self.models_dir / "kokoro" / "kokoro-v1.0.onnx"
        voices_path = self.models_dir / "kokoro" / "voices-v1.0.bin"
        if model_path.exists() and voices_path.exists():
            try:
                from kokoro_onnx import Kokoro

                return Kokoro(str(model_path), str(voices_path))
            except Exception:
                return None
        return None

    def synthesize_scene_audio(self, script: LessonScript, scene: SceneBlock) -> tuple[Path, float]:
        """Generate a .wav audio file for a scene and return (path, duration_sec)."""
        scene_dir = self.assets_dir / script.script_id
        scene_dir.mkdir(parents=True, exist_ok=True)
        wav_path = scene_dir / f"scene_{scene.scene_number}.wav"

        spoken_text = " ".join(line.text for line in scene.dialogue)

        if self._kokoro is not None:
            samples, sample_rate = self._kokoro.create(
                spoken_text,
                voice=self.voice,
                speed=0.95,
                lang="en-us",
            )
            sf.write(str(wav_path), samples, sample_rate)
            return wav_path, self._read_wav_duration(wav_path)

        if self._espeak_bin:
            subprocess.run(
                [self._espeak_bin, "-w", str(wav_path), spoken_text],
                check=True,
                capture_output=True,
            )
            return wav_path, self._read_wav_duration(wav_path)

        duration_sec = max(3.0, min(12.0, len(spoken_text.split()) * 0.28))
        self._synthesize_friendly_wav(wav_path, duration_sec=duration_sec)
        return wav_path, duration_sec

    def _synthesize_friendly_wav(self, out_path: Path, duration_sec: float, sample_rate: int = 22050) -> None:
        num_samples = int(duration_sec * sample_rate)
        notes = [523.25, 659.25, 783.99, 659.25]
        with wave.open(str(out_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            frames = bytearray()
            for i in range(num_samples):
                t = i / sample_rate
                note_idx = int(t * 2.0) % len(notes)
                freq = notes[note_idx]
                envelope = 0.25 * (0.5 + 0.5 * math.sin(2 * math.pi * 2.0 * t))
                sample = int(32767 * envelope * math.sin(2 * math.pi * freq * t))
                frames.extend(struct.pack("<h", max(-32768, min(32767, sample))))
            wf.writeframes(bytes(frames))

    def _read_wav_duration(self, wav_path: Path) -> float:
        with wave.open(str(wav_path), "rb") as wf:
            return wf.getnframes() / float(wf.getframerate())
