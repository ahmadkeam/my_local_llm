import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def _allowed_dirs():
    raw = os.getenv("LOCAL_ALLOWED_DIRS", "")
    return [Path(p.strip()).expanduser().resolve() for p in raw.split(",") if p.strip()]

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "lfm3-vl:latest")
# LFM3-VL-2B supports up to 128K tokens; 32K is a practical default.
OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "32768"))
MAX_HISTORY_MESSAGES = int(os.getenv("MAX_HISTORY_MESSAGES", "20"))
MAX_HISTORY_TOKENS = int(os.getenv("MAX_HISTORY_TOKENS", str(max(512, OLLAMA_NUM_CTX // 4))))
ALLOWED_DIRS = _allowed_dirs()
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
MAX_TOOL_ROUNDS = int(os.getenv("MAX_TOOL_ROUNDS", "6"))
MAX_FILE_BYTES = int(os.getenv("MAX_FILE_BYTES", "1000000"))
MAX_SEARCH_RESULTS = int(os.getenv("MAX_SEARCH_RESULTS", "5"))
