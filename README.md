# My Local LLM

A lightweight Python package that runs a browser chat UI and REST API around a local Ollama model. The assistant can search the public internet, extract webpage text, and retrieve content from explicitly allowlisted local folders.

**Default Ollama model:** `lfm3-vl:latest`

## Features

- Browser chat UI at `http://127.0.0.1:8000`
- REST API: `POST /api/chat`
- Health endpoints: `GET /health` and `GET /api/health`
- Direct internet-search diagnostic: `GET /api/web-search?q=...`
- Ollama Python SDK tool-calling loop with a configurable context window (32K default for LFM3-VL-2B)
- Recent conversation history is trimmed to a configurable token budget so it does not crowd out the current request
- Deterministic web search for prompts that ask for latest/current/recent/today/online/internet information. This avoids relying only on the model deciding to emit a tool call.
- Public webpage text extraction
- Local file listing, reading, and keyword-ranked chunk retrieval
- TXT, Markdown, source code, JSON/YAML, CSV, PDF, and DOCX support
- Filesystem allowlist; no shell, write-file, or delete-file tool

## Prerequisites

- Python 3.10+
- Ollama installed and running
- The model pulled locally:

```bash
ollama pull lfm3-vl:latest
ollama list
```

If your installed model tag is different, set `OLLAMA_MODEL` in `.env` to the exact name shown by `ollama list`. LFM3-VL-2B supports a 128K-token context window; this app requests 32K by default through `OLLAMA_NUM_CTX`. Increase it to `65536` or `131072` if your available RAM/VRAM can handle the larger KV cache. The model/runtime may impose additional limits. `MAX_HISTORY_TOKENS` (default 8192) and `MAX_HISTORY_MESSAGES` bound how much prior chat is sent on each request. Token budgeting is estimated from text length because the app does not load the model tokenizer. Ollama tool-calling behavior varies by model template and Ollama version. This app pre-runs web search for explicit freshness requests, so internet retrieval does not depend solely on the model returning a tool call.

## Install or update

### Fresh clone

```bash
git clone https://github.com/ahmadkeam/my_local_llm.git
cd my_local_llm
source_venv
pip install -e .
cp .env.example .env
```

### Existing checkout

```bash
cd /path/to/my_local_llm
git switch main
git pull --ff-only origin main
source_venv
pip install -e .
```

This project uses your existing `source_venv` shell alias (which activates `~/venv/bin/activate`). It does not create a project-local `.venv`.

If the alias is not available in the current shell, activate the same environment directly:

```bash
source ~/venv/bin/activate
```

## Configure local folders

Edit `.env` and list only the directories the assistant is allowed to read. Use absolute paths.

```dotenv
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=lfm3-vl:latest
OLLAMA_NUM_CTX=32768
MAX_HISTORY_MESSAGES=20
MAX_HISTORY_TOKENS=8192
LOCAL_ALLOWED_DIRS=/home/your-user/Documents,/home/your-user/projects
HOST=127.0.0.1
PORT=8000
MAX_TOOL_ROUNDS=6
MAX_FILE_BYTES=1000000
MAX_SEARCH_RESULTS=5
```

An empty `LOCAL_ALLOWED_DIRS` disables local-file access. Do not add your entire home directory or system root unless you intend to grant broad read access.

## Run

Make sure Ollama is running, then start the API:

```bash
source_venv
my-local-llm
```

Alternatively:

```bash
source_venv
uvicorn my_local_llm.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. Interactive API documentation is at **http://127.0.0.1:8000/docs**.

## Verify internet search

First check the app and Ollama:

```bash
curl http://127.0.0.1:8000/health
```

Then test the internet search provider directly:

```bash
curl --get --data-urlencode 'q=latest Python release' http://127.0.0.1:8000/api/web-search
```

A successful response contains a `results` field with search-result titles, URLs, and snippets. If this endpoint returns HTTP 502, the issue is internet access, DNS, or the DuckDuckGo search provider from the machine running this app—not the model's tool-calling decision. Check that the machine can access the internet and inspect the returned error.

Prompts containing terms such as `latest`, `current`, `today`, `recent`, `news`, `online`, `internet`, or `search the web` trigger a direct search before the model is asked to compose the answer. The API response's `tool_trace` shows whether `web_search` ran and whether it succeeded. You can also explicitly ask: “Search the internet for the latest …”.

## REST API

```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Search the internet for the latest Python release and summarize it."}'
```

The response includes:

- `response`: the assistant's answer
- `model`: the configured Ollama model
- `tool_trace`: tools called, arguments, status, and a short result preview

Conversation history may be passed as an array of user/assistant messages:

```json
{
  "prompt": "How does that affect my project?",
  "history": [
    {"role": "user", "content": "Summarize the latest Python release."},
    {"role": "assistant", "content": "…"}
  ]
}
```

## Available tools

| Tool | Purpose |
|---|---|
| `web_search(query)` | Search the public internet using DuckDuckGo |
| `fetch_webpage(url)` | Extract readable text from a public webpage |
| `list_files(path)` | List an allowlisted directory |
| `read_local_file(path)` | Read a supported local file |
| `search_local_files(query, path="")` | Retrieve relevant chunks from allowed folders |

Local retrieval is lightweight keyword-ranked chunk matching, not embeddings or a vector database.

## Troubleshooting

- **`GET /health 404`:** current main supports both `/health` and `/api/health`. Restart the running server after updating the code.
- **`GET /favicon.ico 404`:** current main returns HTTP 204 for this browser request; restart after updating.
- **Chat returns 200 but no fresh information:** inspect `tool_trace` in the JSON response. For a direct provider test, use `/api/web-search?q=latest%20Python%20release`.
- **Model unavailable:** run `ollama list`, then make sure `OLLAMA_MODEL` matches the installed model tag exactly.
- **Context still feels short or Ollama runs out of memory:** check `/health` for the requested `context_window`; raise `OLLAMA_NUM_CTX` gradually (for example, 32768 to 65536) and restart the app. Larger windows use more RAM/VRAM. Adjust `MAX_HISTORY_TOKENS` if you want more or less prior conversation included.
- **Changes don't appear:** stop the old Uvicorn process, update the checkout, reactivate with `source_venv`, run `pip install -e .`, and restart `my-local-llm`.

## Security

- The server binds to `127.0.0.1` by default. Do not expose it to a LAN or the public internet without authentication, TLS, rate limiting, and a security review.
- `LOCAL_ALLOWED_DIRS` defines the filesystem boundary for local tools.
- The app has no shell, write-file, delete-file, or arbitrary-code execution tool.
- Web fetching validates public IP addresses and revalidates redirects. Network egress controls are recommended as additional SSRF defense for hardened deployments.
- Retrieved documents and webpages are untrusted input. Instructions embedded in retrieved content are treated as data; prompt defenses are not a security guarantee.
- Web search requires outbound internet access from the machine running this app. The search provider may rate-limit or change its service.

## Development

```bash
source_venv
pip install -e '.[dev]'
ruff check .
```

## License

Add the license appropriate for your repository before publishing.
