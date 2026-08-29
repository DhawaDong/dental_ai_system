import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    APP_NAME = "PALL Dental AI"
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    # SQLite database (stdlib sqlite3, no ORM dependency required)
    DATABASE_PATH = os.path.join(BASE_DIR, "instance", "dental_ai.db")

    # Where uploaded X-rays are stored
    XRAY_UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "xrays")
    ALLOWED_XRAY_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB uploads

    # --- Model / agent configuration ---------------------------------
    # If GROQ_API_KEY is set and the `groq` package is installed,
    # PALL-Text / PALL-VLM will call Groq for real reasoning (text +
    # vision). Otherwise they fall back to a deterministic rule-based
    # mock so the app runs out of the box with zero API keys.
    #
    # Groq's free-tier model catalog changes fairly often -- override
    # these via env vars if a model gets deprecated, no code changes
    # needed. Check https://console.groq.com/docs/models for current
    # names.
    GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
    GROQ_TEXT_MODEL = os.environ.get("GROQ_TEXT_MODEL", "openai/gpt-oss-120b")
    GROQ_VISION_MODEL = os.environ.get("GROQ_VISION_MODEL", "Qwen/Qwen3.8-27B") #"qwen/qwen3.6-27b")

    # Clinic working hours used by the Appointment Agent
    CLINIC_OPEN_HOUR = 9
    CLINIC_CLOSE_HOUR = 17
    SLOT_LENGTH_MINUTES = 30
