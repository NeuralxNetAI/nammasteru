"""Authentication, PIN hashing, signed session tokens, and RBAC."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from enum import StrEnum

from pydantic import BaseModel


class Role(StrEnum):
    """Supported roles for local-only RBAC."""

    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


class TokenPayload(BaseModel):
    """Signed session token claims."""

    sub: str
    role: Role
    exp: int


def hash_pin(pin: str, salt: bytes | None = None) -> str:
    """Hash a teacher/parent PIN using PBKDF2-HMAC-SHA256."""
    actual_salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), actual_salt, 200_000)
    return f"{base64.urlsafe_b64encode(actual_salt).decode()}.{base64.urlsafe_b64encode(digest).decode()}"


def verify_pin(pin: str, stored_hash: str) -> bool:
    """Constant-time verification of a PIN against a stored PBKDF2 hash."""
    try:
        salt_b64, digest_b64 = stored_hash.split(".", 1)
        salt = base64.urlsafe_b64decode(salt_b64.encode())
        expected = base64.urlsafe_b64decode(digest_b64.encode())
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, 200_000)
    return hmac.compare_digest(actual, expected)


def create_session_token(sub: str, role: Role, secret_key: str, ttl_seconds: int = 3600) -> str:
    """Create a signed HMAC-SHA256 bearer token."""
    payload = TokenPayload(sub=sub, role=role, exp=int(time.time()) + ttl_seconds)
    payload_bytes = payload.model_dump_json().encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii")
    sig = hmac.new(secret_key.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii")
    return f"{payload_b64}.{sig_b64}"


def verify_session_token(token: str, secret_key: str) -> TokenPayload | None:
    """Verify signature and expiry of a session token."""
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            secret_key.encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        provided_sig = base64.urlsafe_b64decode(sig_b64.encode("ascii"))
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = TokenPayload.model_validate_json(base64.urlsafe_b64decode(payload_b64.encode("ascii")))
        if payload.exp < int(time.time()):
            return None
        return payload
    except (ValueError, Exception):
        return None
