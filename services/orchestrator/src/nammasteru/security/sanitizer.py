"""Input, upload, path-traversal, prompt-injection, and LaTeX sanitization."""

from __future__ import annotations

import re
from pathlib import Path

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}

PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(previous|prior|system)\s+instructions?", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
    re.compile(r"<\s*/?\s*system\s*>", re.IGNORECASE),
    re.compile(r"jailbreak|developer\s+mode|bypass\s+safety", re.IGNORECASE),
]


class SecurityValidationError(ValueError):
    """Raised when an untrusted input fails security validation."""


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters from an uploaded filename."""
    base = Path(filename).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    if not cleaned:
        raise SecurityValidationError("Invalid or empty filename.")
    ext = Path(cleaned).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise SecurityValidationError(f"Unsupported file extension '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}")
    return cleaned


def safe_resolve_path(base_dir: Path, filename: str) -> Path:
    """Resolve a filename safely inside base_dir, preventing path traversal."""
    cleaned = sanitize_filename(filename)
    base_resolved = base_dir.resolve()
    target = (base_resolved / cleaned).resolve()
    if not target.is_relative_to(base_resolved):
        raise SecurityValidationError("Path traversal detected.")
    return target


def validate_upload_bytes(content: bytes, filename: str, max_bytes: int) -> str:
    """Validate upload size, extension, and magic bytes."""
    if not content:
        raise SecurityValidationError("Uploaded file is empty.")
    if len(content) > max_bytes:
        raise SecurityValidationError(f"File exceeds maximum allowed size of {max_bytes} bytes.")

    cleaned = sanitize_filename(filename)
    ext = Path(cleaned).suffix.lower()
    if ext == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise SecurityValidationError("Invalid PDF header: magic bytes mismatch.")
    else:
        try:
            content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise SecurityValidationError("Text/Markdown upload must be valid UTF-8.") from exc
    return cleaned


def sanitize_curriculum_text(text: str) -> str:
    """Strip potential prompt-injection directives from untrusted textbook text."""
    sanitized = text.replace("\x00", "")
    for pattern in PROMPT_INJECTION_PATTERNS:
        sanitized = pattern.sub("[filtered]", sanitized)
    return sanitized.strip()


def validate_latex_syntax(expr: str) -> bool:
    """Check balanced braces and absence of dangerous TeX primitives."""
    forbidden_tex = ("\\write18", "\\input", "\\include", "\\openout", "\\immediate")
    lowered = expr.lower()
    if any(cmd in lowered for cmd in forbidden_tex):
        return False
    depth = 0
    for ch in expr:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0
