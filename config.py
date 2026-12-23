
import os
from pathlib import Path
from dotenv import load_dotenv

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# Application identity
APP_NAME = "NEXUS"
APP_VERSION = "0.1.0"
CODENAME = "Genesis"
DEVELOPER = "Piyush"

# NVIDIA configuration
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")

NVIDIA_MODEL = os.getenv(
    "NVIDIA_MODEL",
    "nvidia/nemotron-3.5-super-vl-120b-a12b"
)

NVIDIA_BASE_URL = os.getenv(
    "NVIDIA_BASE_URL",
    "https://integrate.api.nvidia.com/v1"
)

# Intelligence settings
TEMPERATURE = 0.7
MAX_TOKENS = 8192
MAX_HISTORY_TURNS = 15
REQUEST_TIMEOUT = 120

# Configuration validation
def validate_config():
    if not NVIDIA_API_KEY:
        raise ValueError(
            "NVIDIA API key not found. Check your .env file."
        )
