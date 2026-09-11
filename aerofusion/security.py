"""
AEROFUSION AI — lightweight CSRF helpers (no extra library required).
"""

import secrets
from flask import session


def generate_csrf_token() -> str:
    """Generate (or retrieve) a per-session CSRF token."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def validate_csrf(form_token: str) -> bool:
    """Return True if the submitted token matches the session token."""
    return bool(form_token and form_token == session.get("csrf_token"))
