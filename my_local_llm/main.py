from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from ollama import ResponseError
from .agent import LocalAgent
from .config import HOST, PORT, OLLAMA_MODEL, ALLOWED_DIRS

app = FastAPI(title="My Local LLM", version="0.1.0", description="Local Ollama agent with web and filesystem tools.")
agent = LocalAgent()
STATIC = Path(__file__).parent / "static"

class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    history: list[dict] = Field(default_factory=list)

@app.get("/", response_class=HTMLResponse)
def index():
    return (STATIC / "index.html").read_text(encoding="utf-8")

@app.get("/api/health")
def health():
    try:
        tags = agent.client.list()
        models = [m.model for m in tags.models]
        return {"status": "ok", "ollama_host": "configured", "model": OLLAMA_MODEL,
                "model_available": OLLAMA_MODEL in models, "available_models": models,
                "allowed_directories": [str(p) for p in ALLOWED_DIRS]}
    except Exception as exc:
        return {"status": "error", "model": OLLAMA_MODEL, "detail": str(exc)}

@app.post("/api/chat")
def chat(request: ChatRequest):
    try:
        return agent.chat(request.prompt, request.history)
    except ResponseError as exc:
        raise HTTPException(status_code=502, detail=f"Ollama error: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Could not contact Ollama: {exc}") from exc

def run():
    import uvicorn
    uvicorn.run("my_local_llm.main:app", host=HOST, port=PORT, reload=False)

if __name__ == "__main__":
    run()
