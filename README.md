# My Local LLM

A small Python package that runs a browser chat UI and REST API over a local Ollama model. The agent can call tools for public-web search, webpage extraction, and retrieval from explicitly allowlisted local folders.

**Default model:** `lfm3-vl:latest`

## Features
- Browser chat at `http://127.0.0.1:8000`
- FastAPI endpoints: `POST /api/chat` and `GET /api/health`
- Ollama Python SDK tool-calling loop
- DuckDuckGo web search and public webpage extraction
- Local file listing, reading, and keyword-ranked chunk retrieval
- TXT, Markdown, source code, JSON/YAML, CSV, PDF and DOCX support
- Filesystem allowlist; no shell-execution tool

## Prerequisites
- Python 3.10+
- Ollama installed and running
- Model available in Ollama:

```bash
ollama pull lfm3-vl:latest
ollama list
```

If the model tag differs in your Ollama installation, set `OLLAMA_MODEL` in `.env` to the exact installed name. Tool calling depends on the installed Ollama version and model template; validate it with your exact model build.

## Install

```bash
git clone -b feat/local-ollama-rag-agent https://github.com/ahmadkeam/my_local_llm.git
cd my_local_llm
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -e .
cp .env.example .env
```

Edit `.env` and set `LOCAL_ALLOWED_DIRS` to directories you explicitly want the assistant to read. Use absolute paths. An empty value disables local-file access.

```dotenv
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=lfm3-vl:latest
LOCAL_ALLOWED_DIRS=/home/alex/Documents,/home/alex/projects
HOST=127.0.0.1
PORT=8000
```

## Run

Ensure Ollama is running, then:

```bash
my-local-llm
```

Or:

```bash
uvicorn my_local_llm.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. API docs are at http://127.0.0.1:8000/docs.

Check status:

```bash
curl http://127.0.0.1:8000/api/health
```

## REST API

```bash
curl -X POST http://127.0.0.1:8000/api/chat \\
  -H 'Content-Type: application/json' \\
  -d '{"prompt":"Search the web for the latest Python release and summarize it."}'
```

The JSON response includes `response`, `model`, and a `tool_trace` array. Conversation history can be sent as `history: [{"role":"user","content":"..."},{"role":"assistant","content":"..."}]`.

## Tools

| Tool | Purpose |
|---|---|
| `web_search(query)` | Search the public internet |
| `fetch_webpage(url)` | Extract readable text from a public webpage |
| `list_files(path)` | List an allowlisted directory |
| `read_local_file(path)` | Read a supported local file |
| `search_local_files(query, path="")` | Retrieve relevant chunks from allowed folders |

The agent uses a bounded iterative tool-call loop controlled by `MAX_TOOL_ROUNDS`.

## Security

- The API binds to `127.0.0.1` by default. Do not expose it to a LAN or the public internet without authentication, TLS, rate limiting, and a security review.
- `LOCAL_ALLOWED_DIRS` defines the filesystem boundary. Avoid allowing your entire home directory or system root unless intended.
- The app has no shell, write-file, delete-file, or arbitrary-code execution tool.
- Web fetch validates public IP addresses and revalidates redirects. Network egress controls are recommended as additional SSRF defense for hardened deployments.
- Retrieved documents and web pages are untrusted input. Prompt instructions to ignore embedded instructions are defense in depth, not a guarantee.
- Retrieval is lightweight keyword-ranked chunk matching, not embeddings or a vector database.

## Model/tool-calling compatibility

Ollama's Python SDK supports Python functions as tools and iterative tool calling. The agent sends assistant tool-call messages and tool results back to Ollama. LFM3 model tool-call behavior must be validated with the exact Ollama build and model artifact in use. If the model does not return `tool_calls`, inspect the Ollama version/logs and model template. Normal chat may still work, but retrieval requires successful tool calls.

## Development

```bash
pip install -e '.[dev]'
ruff check .
```

## License

Add the license appropriate for your repository before publishing.
