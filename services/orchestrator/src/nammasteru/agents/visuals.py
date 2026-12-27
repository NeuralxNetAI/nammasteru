"""Stage 2.5: Scientific Visuals (Manim CE + Animated 10fps Mascot & Lip-Sync Frames) Agent."""

from __future__ import annotations

import ast
import math
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from nammasteru.domain.rendering import MouthShape, PhonemeCue
from nammasteru.domain.scripting import LessonScript, SceneBlock

FORBIDDEN_AST_CALLS = {"eval", "exec", "open", "compile", "__import__", "system", "popen"}


def verify_manim_code_safety(code: str) -> bool:
    """AST-verify generated Manim Python code has no unsafe system/IO calls."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in {"manim"}:
                    return False
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in {"manim"}:
                return False
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_AST_CALLS:
                return False
    return True


class ScientificVisualsAgent:
    """Generates Manim CE scene scripts and animated 1280x720 frame sequences."""

    def __init__(self, assets_dir: Path, fps: int = 10) -> None:
        self.assets_dir = assets_dir
        self.fps = fps
        self.assets_dir.mkdir(parents=True, exist_ok=True)

    def build_manim_script(self, script: LessonScript, scene: SceneBlock) -> str:
        """Generate a safe Manim CE Python scene script."""
        safe_heading = scene.heading.replace('"', "'")
        latex_line = scene.latex_expressions[0].replace('"', "'") if scene.latex_expressions else ""
        code = textwrap.dedent(
            f'''from manim import Scene, Text, MathTex, FadeIn, Write, VGroup, DOWN

class LessonScene{scene.scene_number}(Scene):
    def construct(self):
        title = Text("{safe_heading}", font_size=40)
        self.play(FadeIn(title))
        {"math_obj = MathTex(r\"" + latex_line + "\").next_to(title, DOWN); self.play(Write(math_obj))" if latex_line else ""}
        self.wait(2)
'''
        )
        if not verify_manim_code_safety(code):
            raise ValueError("Generated Manim script failed AST safety verification.")
        return code

    def render_scene_visual(self, script: LessonScript, scene: SceneBlock) -> tuple[Path, Path]:
        """Write Manim .py script and render a primary 1280x720 PNG scene card."""
        scene_dir = self.assets_dir / script.script_id
        scene_dir.mkdir(parents=True, exist_ok=True)

        manim_path = scene_dir / f"scene_{scene.scene_number}.py"
        manim_path.write_text(self.build_manim_script(script, scene), encoding="utf-8")

        img_path = scene_dir / f"scene_{scene.scene_number}.png"
        self._draw_frame(script, scene, img_path, t_sec=0.0, duration_sec=1.0, mouth_shape=MouthShape.X)
        return manim_path, img_path

    def render_animated_frames(
        self,
        script: LessonScript,
        scene: SceneBlock,
        duration_sec: float,
        phoneme_cues: list[PhonemeCue],
    ) -> Path:
        """Render lip-synced animated PNG frames (frame_0001.png, ...) for FFmpeg."""
        frames_dir = self.assets_dir / script.script_id / f"frames_s{scene.scene_number}"
        frames_dir.mkdir(parents=True, exist_ok=True)

        total_frames = max(1, int(math.ceil(duration_sec * self.fps)))
        for idx in range(total_frames):
            t_sec = idx / self.fps
            mouth = self._mouth_at_time(phoneme_cues, t_sec)
            frame_path = frames_dir / f"frame_{idx + 1:04d}.png"
            self._draw_frame(
                script,
                scene,
                frame_path,
                t_sec=t_sec,
                duration_sec=duration_sec,
                mouth_shape=mouth,
            )
        return frames_dir

    def _mouth_at_time(self, cues: list[PhonemeCue], t_sec: float) -> MouthShape:
        for cue in cues:
            if cue.start_sec <= t_sec <= cue.end_sec:
                return cue.mouth_shape
        return MouthShape.X

    def _draw_frame(
        self,
        script: LessonScript,
        scene: SceneBlock,
        out_path: Path,
        *,
        t_sec: float,
        duration_sec: float,
        mouth_shape: MouthShape,
    ) -> None:
        width, height = 1280, 720
        img = Image.new("RGB", (width, height), color=(244, 249, 255))
        draw = ImageDraw.Draw(img)
        font_lg = ImageFont.load_default(size=36)
        font_md = ImageFont.load_default(size=24)
        font_sm = ImageFont.load_default(size=20)

        # Header banner
        draw.rectangle([0, 0, width, 96], fill=(37, 99, 235))
        draw.text((40, 28), f"{script.title}  |  Scene {scene.scene_number}: {scene.heading}", fill=(255, 255, 255), font=font_lg)

        # Tier badge
        draw.rounded_rectangle([width - 300, 118, width - 36, 162], radius=12, fill=(219, 234, 254))
        draw.text((width - 282, 128), f"Tier: {script.tier.value}", fill=(30, 64, 175), font=font_sm)

        # Gentle mascot bounce + periodic blink
        bounce_y = int(round(6 * math.sin(2 * math.pi * 1.2 * t_sec)))
        blinking = (int(t_sec * 10) % 30) in {28, 29}

        draw.rounded_rectangle([40, 140, 380, 560], radius=24, fill=(255, 247, 237), outline=(251, 146, 60), width=4)
        draw.ellipse([130, 190 + bounce_y, 290, 350 + bounce_y], fill=(249, 115, 22))
        if blinking:
            draw.line([(160, 245 + bounce_y), (200, 245 + bounce_y)], fill=(17, 24, 39), width=4)
            draw.line([(220, 245 + bounce_y), (260, 245 + bounce_y)], fill=(17, 24, 39), width=4)
        else:
            draw.ellipse([160, 225 + bounce_y, 200, 265 + bounce_y], fill=(255, 255, 255))
            draw.ellipse([220, 225 + bounce_y, 260, 265 + bounce_y], fill=(255, 255, 255))
            draw.ellipse([173, 238 + bounce_y, 190, 255 + bounce_y], fill=(17, 24, 39))
            draw.ellipse([233, 238 + bounce_y, 250, 255 + bounce_y], fill=(17, 24, 39))

        # Lip-synced beak opening based on PhonemeCue mouth_shape
        mouth_open = {
            MouthShape.X: 0,
            MouthShape.A: 2,
            MouthShape.B: 6,
            MouthShape.C: 10,
            MouthShape.D: 14,
            MouthShape.E: 10,
            MouthShape.F: 8,
        }.get(mouth_shape, 4)
        draw.polygon([(198, 268 + bounce_y), (222, 268 + bounce_y), (210, 284 + bounce_y)], fill=(250, 204, 21))
        if mouth_open > 0:
            draw.ellipse(
                [202, 276 + bounce_y, 218, 276 + mouth_open + bounce_y],
                fill=(153, 27, 27),
            )

        emotion = scene.dialogue[0].emotion.value if scene.dialogue else "happy"
        draw.text((115, 385), f"Pip the Owl ({emotion})", fill=(154, 52, 18), font=font_md)

        # Main lesson board
        draw.rounded_rectangle([420, 180, 1240, 560], radius=24, fill=(255, 255, 255), outline=(147, 197, 253), width=3)
        y_cursor = 210
        for line in textwrap.wrap(f"Visual: {scene.visual_cue}", width=58)[:3]:
            draw.text((455, y_cursor), line, fill=(55, 65, 81), font=font_sm)
            y_cursor += 30

        if scene.latex_expressions:
            y_cursor += 16
            draw.rounded_rectangle([455, y_cursor, 1200, y_cursor + 64], radius=12, fill=(239, 246, 255))
            draw.text((475, y_cursor + 18), f"Math: {'   '.join(scene.latex_expressions[:2])}", fill=(30, 58, 138), font=font_md)
            y_cursor += 84

        y_cursor += 12
        for line in scene.dialogue[:2]:
            for sub in textwrap.wrap(f"{line.speaker}: {line.text}", width=56)[:2]:
                draw.text((455, y_cursor), sub, fill=(17, 24, 39), font=font_md)
                y_cursor += 32

        # Footer & animated progress bar
        draw.rectangle([0, 620, width, height], fill=(241, 245, 249))
        progress = min(1.0, max(0.0, t_sec / max(0.1, duration_sec)))
        draw.rectangle([0, 620, int(width * progress), 628], fill=(37, 99, 235))
        summary_short = textwrap.shorten(f"30s Recap: {script.exam_summary_30s}", width=95, placeholder="...")
        draw.text((40, 655), summary_short, fill=(30, 41, 59), font=font_sm)

        img.save(out_path, format="PNG")
