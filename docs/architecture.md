# Nammasteru Architecture & Stage Roadmap

## Stage 1 (Current): Content, Modular Scripting & Security Foundation
- **Curriculum Ingestion Agent:** Parses textbook PDFs/text/markdown, extracts LaTeX math formulas and diagram bounding-box metadata, sanitizes inputs, and indexes chunks into ChromaDB.
- **Pedagogical Scripting Agent:** Generates age-appropriate (Ages 5–10) mascot dialogues, comedic hooks, syllabus analogies, and 30-second exam summaries across three pacing tiers:
  - **Tier A (Analogy):** Extra storytelling, concrete everyday analogies, gentle pacing.
  - **Tier B (Standard):** Balanced explanation, clear step-by-step concept flow.
  - **Tier C (Quick Revision):** Concise recap, key takeaways, 30-second summary focus.
- **Self-Correction & Child-Safety Gate:** Validates JSON schema, LaTeX syntax balance, age-appropriateness, and absence of unsafe/PII content.
- **Human-In-The-Loop (HITL) Validation Gate:** Teacher/Parent reviews, optionally edits, and approves or rejects scripts before any rendering occurs.
- **Student Profile Engine & Mastery Matrix:** Tracks anonymized mastery scores per topic and routes the next lesson to Tier A, B, or C.

## Stage 2 (Planned): Visuals, Lip-Sync, Audio & Render Pipeline
- Scientific Visuals (Manim CE) Agent
- Character & Lip-Sync (Rhubarb CLI) Agent
- Voice & Audio (Kokoro TTS / F5-TTS) Agent
- Compositing & Rendering (Motion Canvas / Revideo / FFmpeg) Agent

## Stage 3 (Planned): Layer 1 Interactive Student Canvas & Teacher Portal
- Next.js (React 19, Tailwind CSS) Student Canvas with Rive WebGL mascot runtime
- Teacher/Admin Portal for curriculum upload & HITL script approval
