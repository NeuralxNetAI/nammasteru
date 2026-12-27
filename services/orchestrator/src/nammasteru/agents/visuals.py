"""Stage 2: Scientific Visuals (Manim CE + Pillow 1280x720) Agent."""

from __future__ import annotations

import ast
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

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
    """Generates Manim CE scene scripts and renders 1280x720 visual frames."""

    def __init__(self, assets_dir: Path) -> None:
        self.assets_dir = assets_dir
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
        """Write Manim .py script and render a 1280x720 PNG scene card for FFmpeg."""
        scene_dir = self.assets_dir / script.script_id
        scene_dir.mkdir(parents=True, exist_ok=True)

        manim_path = scene_dir / f"scene_{scene.scene_number}.py"
        manim_code = self.build_manim_script(script, scene)
        manim_path.write_text(manim_code, encoding="utf-8")

        img_path = scene_dir / f"scene_{scene.scene_number}.png"
        self._draw_scene_card(script, scene, img_path)
        return manim_path, img_path

    def _draw_scene_card(self, script: LessonScript, scene: SceneBlock, out_path: Path) -> None:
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

        # Mascot Pip the Owl card (left)
        draw.rounded_rectangle([40, 140, 380, 560], radius=24, fill=(255, 247, 237), outline=(251, 146, 60), width=4)
        draw.ellipse([130, 190, 290, 350], fill=(249, 115, 22))  # Owl body
        draw.ellipse([160, 225, 200, 265], fill=(255, 255, 255))  # Left eye
        draw.ellipse([220, 225, 260, 265], fill=(255, 255, 255))  # Right eye
        draw.ellipse([173, 238, 190, 255], fill=(17, 24, 39))
        draw.ellipse([233, 238, 250, 255], fill=(17, 24, 39))
        draw.polygon([(200, 268), (220, 268), (210, 288)], fill=(250, 204, 21))  # Beak
        emotion = scene.dialogue[0].emotion.value if scene.dialogue else "happy"
        draw.text((115, 385), f"Pip the Owl ({emotion})", fill=(154, 52, 18), font=font_md)

        # Main lesson board (right)
        draw.rounded_rectangle([420, 180, 1240, 560], radius=24, fill=(255, 255, 255), outline=(147, 197, 253), width=3)
        y_cursor = 210
        wrapped_cue = textwrap.wrap(f"Visual: {scene.visual_cue}", width=58)
        for line in wrapped_cue[:3]:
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

        # Footer 30s exam summary bar
        draw.rectangle([0, 620, width, height], fill=(241, 245, 249))
        summary_short = textwrap.shorten(f"30s Recap: {script.exam_summary_30s}", width=95, placeholder="...")
        draw.text((40, 655), summary_short, fill=(30, 41, 59), font=font_sm)

        img.save(out_path, format="PNG")
