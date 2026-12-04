import os

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
AUDIO_DIR = os.path.join(DATA_DIR, "audio")
PERSONA_PATH = os.path.join(BASE_DIR, "persona.json")
MEMORY_DB_PATH = os.path.join(DATA_DIR, "memory.db")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)

# Any OpenAI-compatible endpoint works: Mistral, OpenAI, OpenRouter,
# or a local Ollama server (http://localhost:11434/v1).
LLM_BASE_URL = os.getenv("PIXIE_LLM_BASE_URL", "https://api.mistral.ai/v1")
LLM_API_KEY = os.getenv("PIXIE_LLM_API_KEY", "")
LLM_MODEL = os.getenv("PIXIE_LLM_MODEL", "mistral-small-latest")

WHISPER_MODEL = os.getenv("PIXIE_WHISPER_MODEL", "small")
PIPER_BIN = os.getenv("PIXIE_PIPER_BIN", "piper")
PIPER_VOICE_DIR = os.getenv("PIXIE_PIPER_VOICE_DIR", os.path.join(DATA_DIR, "voices"))

# Folder PIXIE's file tools may touch. Set this to e.g. C:\Users\you\Desktop
# to let PIXIE manage your desktop files. It can never escape this folder.
WORKSPACE_DIR = os.getenv("PIXIE_WORKSPACE_DIR", os.path.join(DATA_DIR, "workspace"))

# Business email (Phase 1: SMTP — Gmail app password, Outlook, etc.)
SMTP_HOST = os.getenv("PIXIE_SMTP_HOST", "")
SMTP_PORT = int(os.getenv("PIXIE_SMTP_PORT", "587"))
SMTP_USER = os.getenv("PIXIE_SMTP_USER", "")
SMTP_PASS = os.getenv("PIXIE_SMTP_PASS", "")

HISTORY_LIMIT = 20
MAX_TOOL_ROUNDS = 3
