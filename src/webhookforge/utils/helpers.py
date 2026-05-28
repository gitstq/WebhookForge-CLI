"""
Utility functions for WebhookForge.
"""

import hashlib
import json
import random
import string
import time
from typing import Any, Dict


def generate_secret(length: int = 32) -> str:
    """Generate a cryptographically random secret string."""
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    return "".join(random.choices(chars, k=length))


def generate_id(prefix: str = "", length: int = 8) -> str:
    """Generate a short random ID with optional prefix."""
    chars = string.ascii_lowercase + string.digits
    suffix = "".join(random.choices(chars, k=length))
    return f"{prefix}{suffix}" if prefix else suffix


def format_bytes(size: int) -> str:
    """Format byte size to human-readable string."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def format_timestamp(ts: float) -> str:
    """Format a Unix timestamp to a readable string."""
    if not ts:
        return "N/A"
    from datetime import datetime
    dt = datetime.fromtimestamp(ts)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_duration(seconds: float) -> str:
    """Format duration in seconds to human-readable string."""
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}m {secs}s"


def truncate_str(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate a string to max_length with suffix."""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def safe_json_parse(text: str) -> Any:
    """Safely parse JSON string, returning None on failure."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None


def compute_signature(payload: str, secret: str) -> str:
    """Compute HMAC-SHA256 signature for payload verification."""
    return hmac.new(
        secret.encode(), payload.encode(), hashlib.sha256
    ).hexdigest()


def validate_url(url: str) -> bool:
    """Basic URL validation."""
    if not url:
        return False
    return url.startswith(("http://", "https://"))


def mask_secret(secret: str, visible_chars: int = 4) -> str:
    """Mask a secret string, showing only first few characters."""
    if len(secret) <= visible_chars:
        return "*" * len(secret)
    return secret[:visible_chars] + "*" * (len(secret) - visible_chars)
