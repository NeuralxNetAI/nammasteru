"""Stage 2: Compositing & Rendering (FFmpeg) Agent."""

from __future__ import annotations

import shutil
import subprocess
import uuid
from pathlib import Path

import imageio_ffmpeg

from nammasteru.agents.lipsync import CharacterLipSyncAgent
from nammasteru.agents.visuals import ScientificVisualsAgent
from nammasteru.agents.voice import VoiceAudioAgent
from nammasteru.domain.rendering import RenderManifest, SceneRenderAsset
from nammasteru.domain.scripting import LessonScript, ScriptStatus


class CompositingRenderAgent:
    """Orchestrates Visuals + Voice + LipSync + FFmpeg into a browser-playable .mp4."""

    def __init__(self, assets_dir: Path, renders_dir: Path) -> None:
        self.assets_dir = assets_dir
        self.renders_dir = renders_dir
        self.renders_dir.mkdir(parents=True, exist_ok=True)
        self.visuals = ScientificVisualsAgent(assets_dir)
        self.voice = VoiceAudioAgent(assets_dir)
        self.lipsync = CharacterLipSyncAgent(assets_dir)
        self._ffmpeg_bin = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()

    def render_script(self, script: LessonScript) -> RenderManifest:
        """Render an HITL-approved LessonScript to an H.264 MP4 video."""
        if script.status != ScriptStatus.APPROVED:
            raise PermissionError("HITL Gate: Only APPROVED scripts may be rendered.")

        scene_assets: list[SceneRenderAsset] = []
        segment_paths: list[Path] = []
        total_duration = 0.0

        work_dir = self.assets_dir / script.script_id
        work_dir.mkdir(parents=True, exist_ok=True)

        for scene in script.scenes:
            manim_path, img_path = self.visuals.render_scene_visual(script, scene)
            wav_path, dur = self.voice.synthesize_scene_audio(script, scene)
            cues = self.lipsync.generate_scene_lipsync(script, scene, wav_path, dur)

            seg_mp4 = work_dir / f"segment_{scene.scene_number}.mp4"
            self._encode_scene_segment(img_path, wav_path, dur, seg_mp4)
            segment_paths.append(seg_mp4)
            total_duration += dur

            scene_assets.append(
                SceneRenderAsset(
                    scene_number=scene.scene_number,
                    manim_script_path=str(manim_path),
                    image_path=str(img_path),
                    audio_path=str(wav_path),
                    duration_sec=round(dur, 3),
                    phoneme_cues=cues,
                )
            )

        out_mp4 = self.renders_dir / f"{script.script_id}.mp4"
        self._concat_segments(work_dir, segment_paths, out_mp4)

        return RenderManifest(
            render_id=f"rnd-{uuid.uuid4().hex[:10]}",
            script_id=script.script_id,
            topic_id=script.topic_id,
            video_path=str(out_mp4),
            total_duration_sec=round(total_duration, 3),
            scenes=scene_assets,
        )

    def _encode_scene_segment(self, img_path: Path, wav_path: Path, duration_sec: float, out_mp4: Path) -> None:
        subprocess.run(
            [
                self._ffmpeg_bin,
                "-y",
                "-loop",
                "1",
                "-i",
                str(img_path),
                "-i",
                str(wav_path),
                "-c:v",
                "libx264",
                "-tune",
                "stillimage",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-t",
                f"{duration_sec:.3f}",
                "-shortest",
                str(out_mp4),
            ],
            check=True,
            capture_output=True,
        )

    def _concat_segments(self, work_dir: Path, segments: list[Path], out_mp4: Path) -> None:
        if len(segments) == 1:
            subprocess.run(
                [self._ffmpeg_bin, "-y", "-i", str(segments[0]), "-c", "copy", "-movflags", "+faststart", str(out_mp4)],
                check=True,
                capture_output=True,
            )
            return

        concat_file = work_dir / "concat.txt"
        concat_file.write_text(
            "\n".join(f"file '{seg.resolve()}'" for seg in segments),
            encoding="utf-8",
        )
        subprocess.run(
            [
                self._ffmpeg_bin,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(out_mp4),
            ],
            check=True,
            capture_output=True,
        )
