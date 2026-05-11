"""Central config -- loads .env and provides typed settings for all modules."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# LLM
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
LLM_MODEL_NAME = "gemini-2.5-flash"
LLM_TEMPERATURE = 0.4

# Email / SMTP
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "finance@company.com")
SENDER_NAME = os.getenv("SENDER_NAME", "Finance Team")

# Agent behavior
DRY_RUN_MODE = os.getenv("DRY_RUN_MODE", "true").lower() == "true"
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))

# Paths
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "credit_records.db"
SAMPLE_CSV_PATH = DATA_DIR / "sample_invoices.csv"

LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)
AUDIT_LOG_PATH = LOGS_DIR / "email_audit.json"

# LangSmith (optional tracing)
LANGCHAIN_TRACING = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
if LANGCHAIN_TRACING:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = os.getenv("LANGCHAIN_API_KEY", "")
    os.environ["LANGCHAIN_PROJECT"] = os.getenv("LANGCHAIN_PROJECT", "finance-followup-agent")


def validate_config():
    """Check that critical config values are set. Returns list of issues."""
    issues = []
    if not GOOGLE_API_KEY or GOOGLE_API_KEY == "your_google_ai_studio_api_key_here":
        issues.append("GOOGLE_API_KEY is not set. Get one free at https://aistudio.google.com/")
    if not DRY_RUN_MODE and (not SMTP_USERNAME or not SMTP_PASSWORD):
        issues.append("SMTP credentials required when DRY_RUN_MODE is disabled.")
    return issues
