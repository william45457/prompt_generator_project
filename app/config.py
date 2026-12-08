import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
except ImportError:
    pass

class Settings:
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    gemini_fallback_models: str = os.getenv(
        "GEMINI_FALLBACK_MODELS",
        "gemini-3-flash-preview,gemini-flash-lite-latest,gemini-3.5-flash-lite",
    )
    gemini_base_url: str = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta")
    api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    model: str = os.getenv("MODEL_NAME", "claude-sonnet-5-5")
    max_refine: int = int(os.getenv("MAX_REFINE_ITERATIONS", "2"))
    threshold: int = int(os.getenv("QUALITY_THRESHOLD", "85"))
    db_path: str = os.getenv("DB_PATH", "prompts.db")

settings = Settings()
