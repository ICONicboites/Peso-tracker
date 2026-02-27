from src.db import run_query
from src.config import DEFAULT_USER_EMAIL


def get_active_user_id() -> int:
    """Authentication placeholder for future multi-user login.

    Current behavior: returns the local default user.
    Future SaaS: replace with session-based authenticated user lookup.
    """
    rows = run_query("SELECT id FROM users WHERE email = ? LIMIT 1", (DEFAULT_USER_EMAIL,))
    if not rows:
        raise RuntimeError("Default user not found. Database may not be initialized.")
    return rows[0]["id"]
