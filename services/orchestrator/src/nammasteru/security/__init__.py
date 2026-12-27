"""Security package exports."""

from nammasteru.security.auth import Role, TokenPayload, create_session_token, hash_pin, verify_pin, verify_session_token
from nammasteru.security.safety_guard import SafetyReport, check_child_safety
from nammasteru.security.sanitizer import (
    SecurityValidationError,
    safe_resolve_path,
    sanitize_curriculum_text,
    sanitize_filename,
    validate_latex_syntax,
    validate_upload_bytes,
)

__all__ = [
    "Role",
    "SafetyReport",
    "SecurityValidationError",
    "TokenPayload",
    "check_child_safety",
    "create_session_token",
    "hash_pin",
    "safe_resolve_path",
    "sanitize_curriculum_text",
    "sanitize_filename",
    "validate_latex_syntax",
    "validate_upload_bytes",
    "verify_pin",
    "verify_session_token",
]
