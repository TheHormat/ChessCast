"""
Configuration module for ChessCast bot.
Loads environment variables and provides configuration settings.
"""

import os
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Bot Configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
POSTGRES_URI = os.getenv("POSTGRES_URI")

# Logging Configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
LOG_FILE = "bot.log"

# Scheduler Configuration
DAILY_PUZZLE_TIME = os.getenv("DAILY_PUZZLE_TIME", "09:00")
DAILY_IMAGES_TIME = os.getenv("DAILY_IMAGES_TIME", "18:00")

# Supported Languages
SUPPORTED_LANGUAGES = ["az", "en", "ru", "tr"]
DEFAULT_LANGUAGE = "en"


def setup_logging():
    """Configure logging for the application."""
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format=LOG_FORMAT,
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler(),
        ],
    )

    # Suppress noisy loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    return logging.getLogger(__name__)
