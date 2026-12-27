# Nammasteru — Offline Syllabus Animation Platform

A modular, 100% offline-first agentic AI learning platform designed for young children (**Ages 5–10 / Grades 1–5**), turning syllabus textbooks into interactive, mascot-led animated lessons.

## Architecture Overview

Nammasteru follows a strict 3-layer modular architecture plus a continuous Student Profiling & Feedback Loop:

1. **Layer 1: Frontend & Interactive Student Canvas (`apps/web`)**
   - Next.js (React 19, TypeScript, Tailwind CSS)
   - Interactive Rive/WebGL Canvas Player, Mascot Selector (hot-swapping), Student Chat/Quiz UI, Telemetry, Teacher/Admin Portal.
2. **Layer 2: Agentic AI Framework & Orchestration (`services/orchestrator`)**
   - Python 3.12+ with **FastAPI** and **LangGraph** DAG state coordination.
   - **Stage 1 (Implemented):** Curriculum Ingestion Agent, Pedagogical Scripting Agent (Tier A/B/C), Child-Safety & Self-Correction Gate, Human-In-The-Loop (HITL) Validation Gate, and Student Profile/Mastery Matrix Pacing Controller.
   - **Stage 2+ (Clean Interfaces Defined):** Scientific Visuals (Manim CE), Character & Lip-Sync (Rhubarb), Voice & Audio (Kokoro/F5-TTS), Compositing & Rendering (Motion Canvas / Revideo / FFmpeg), Adaptive Assessment.
3. **Layer 3: Local Infrastructure & Execution Runtime**
   - **100% Offline:** Ollama (Qwen-2.5-Coder / DeepSeek-R1-Distill) + Local Embeddings, SQLite (Profiles & Mastery Matrix), ChromaDB (Curriculum RAG), Local Asset Store.

## Security & Child-Safety First

- **Zero External Telemetry:** Local-only execution; no cloud calls or child PII leaves the device.
- **RBAC & Teacher/Parent PIN:** Student endpoints are isolated from Teacher/Admin curriculum upload and HITL approval gates using PBKDF2-HMAC-SHA256 + signed HMAC-SHA256 session tokens.
- **Input & Upload Hardening:** Strict file size limits, PDF/text magic-byte verification, path-traversal protection, and prompt-injection sanitization.
- **Ages 5–10 Safety Guardrails:** Automated content safety, readability, and LaTeX/script validation before any script reaches the HITL gate.

## Quick Start (Stage 1: Orchestrator)

```bash
cd services/orchestrator
uv sync
uv run pytest
uv run uvicorn nammasteru.api.main:app --reload --host 127.0.0.1 --port 8000
```

See [docs/architecture.md](docs/architecture.md) for full details.
