from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "finance.db"

CATEGORIES = [
    "Food",
    "Transport",
    "Load",
    "School",
    "Misc",
    "Skill Fund",
    "Income",
]

EXPENSE_CATEGORIES = [
    "Food",
    "Transport",
    "Load",
    "School",
    "Misc",
    "Skill Fund",
]

TRANSACTION_TYPES = ["income", "expense"]
DEFAULT_USER_EMAIL = "owner@local"
DEFAULT_USER_NAME = "Primary User"
