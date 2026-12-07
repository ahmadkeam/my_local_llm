from pathlib import Path
import csv
import re
from typing import Iterable
from pypdf import PdfReader
from docx import Document
from .config import ALLOWED_DIRS, MAX_FILE_BYTES

TEXT_EXTENSIONS = {".txt", ".md", ".py", ".json", ".yaml", ".yml", ".toml", ".ini", ".html", ".css", ".js", ".ts", ".sh", ".log", ".rst", ".xml", ".csv"}

def resolve_allowed(path_text: str) -> Path:
    candidate = Path(path_text).expanduser().resolve()
    for base in ALLOWED_DIRS:
        try:
            candidate.relative_to(base)
            return candidate
        except ValueError:
            continue
    raise PermissionError("Path is outside LOCAL_ALLOWED_DIRS.")

def read_file(path: Path) -> str:
    path = resolve_allowed(str(path))
    if not path.is_file():
        raise FileNotFoundError(str(path))
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"File exceeds MAX_FILE_BYTES ({MAX_FILE_BYTES}).")
    suffix = path.suffix.lower()
    if suffix in TEXT_EXTENSIONS:
        if suffix == ".csv":
            with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
                return "\n".join(",".join(row) for row in csv.reader(f))
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    if suffix == ".docx":
        return "\n".join(p.text for p in Document(str(path)).paragraphs)
    raise ValueError(f"Unsupported file type: {suffix}")

def chunks(text: str, size: int = 1100, overlap: int = 180) -> Iterable[str]:
    text = re.sub(r"\\s+", " ", text).strip()
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        yield text[start:end]
        if end == len(text):
            break
        start = max(start + 1, end - overlap)

def score(query: str, text: str) -> int:
    terms = {t.lower() for t in re.findall(r"[\\w'-]{3,}", query)}
    body = text.lower()
    return sum(body.count(term) for term in terms)

def search_local(query: str, path_text: str = "", limit: int = 6) -> str:
    if not ALLOWED_DIRS:
        return "No local directories are configured. Set LOCAL_ALLOWED_DIRS in .env."
    target = resolve_allowed(path_text) if path_text else None
    roots = [target] if target else ALLOWED_DIRS
    candidates = []
    for root in roots:
        if root.is_file():
            candidates.append(root)
        elif root.is_dir():
            for p in root.rglob("*"):
                if p.is_file() and p.suffix.lower() in TEXT_EXTENSIONS | {".pdf", ".docx"}:
                    candidates.append(p)
    ranked = []
    for p in candidates:
        try:
            for part in chunks(read_file(p)):
                value = score(query, part)
                if value:
                    ranked.append((value, p, part))
        except (OSError, ValueError, PermissionError):
            continue
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked:
        return "No matching local content found in the allowed directories."
    return "\n\n".join(f"[Source: {p}]\n{snippet}" for _, p, snippet in ranked[:limit])
