# Raziel Relay LLM

A multi-stage LLM orchestrator that runs on **free providers** (Groq, OpenRouter,
Gemini free tier) or **fully local** with [Ollama](https://ollama.com).
Each query goes through a small pipeline: context extraction, response
generation and review. A router decides which stages a query actually needs.

> **Project status: early and under active refactor.** The core pipeline works,
> but parts of the code still carry naming from an earlier experimental phase
> (for example `sefer_context`, `use_gpt4o`, `use_claude`). See
> [Contributing](#contributing) and the open issues labelled
> `good first issue`.

## Features

- **Pipeline built with LangGraph**: context → response → review → compliance check.
- **Query router** (`core/router.py`): sends simple queries through fewer stages
  to save time and quota.
- **Pluggable free providers** (`adapters/free_llm.py`): every stage can use a
  different provider and model, set in `.env`. All of them go through the
  OpenAI-compatible API, so there is no vendor-specific code.
- **Signed responses**: each answer is signed with RSA-4096 (`core/security.py`)
  so its integrity can be checked later.
- **Academic search (optional)** (`research/wisdom_research.py`): ArXiv and
  Google Scholar search with a FAISS vector memory.
- **Web UI and REST API** with FastAPI.

## Quick start

Requirements: Python 3.11+.

```bash
git clone https://github.com/waltermoinac-cmyk/raziel_relay_llm.git
cd raziel_relay_llm

python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env    # Windows: copy .env.example .env
```

### Choose a provider

Edit `.env`. You only need **one** of these options:

| Option | What to set | Cost / limits |
|---|---|---|
| Groq (default) | `GROQ_API_KEY` | Free, no card. Daily rate limits. |
| OpenRouter | `OPENROUTER_API_KEY` and `*_PROVIDER=openrouter` | Free models end in `:free`. |
| Gemini | `GEMINI_API_KEY` and `*_PROVIDER=gemini` | Free tier of Google AI Studio. |
| Ollama (local) | `*_PROVIDER=ollama` | Free, no key, no limits. Speed depends on your hardware. |

Each stage is configured on its own:

```env
CONTEXT_PROVIDER=ollama
RESPONSE_PROVIDER=ollama
REVIEW_PROVIDER=ollama
# Optional model overrides
CONTEXT_MODEL=qwen2.5-coder:7b
RESPONSE_MODEL=qwen2.5-coder:7b
REVIEW_MODEL=qwen2.5-coder:7b
```

For Ollama, pull the models first, for example `ollama pull qwen2.5-coder:7b`.

### Run the server

```bash
python -m core.server
```

Then open http://localhost:8000 for the web UI.

## Docker (local development)

Build the web server and create a named volume for its signing keys:

```bash
docker build -t raziel-relay .
docker volume create raziel-keys
docker run --rm --name raziel -p 127.0.0.1:8000:8000 \
  --env-file .env -v raziel-keys:/app/keys raziel-relay
```

Open http://localhost:8000. Configure a provider in your local `.env` before
running the container. For Ollama on the host, set
`OLLAMA_BASE_URL=http://host.docker.internal:11434/v1` and add
`--add-host=host.docker.internal:host-gateway` to the run command on Linux
(where the host Ollama service must be reachable from the container).

The image runs as UID/GID 10001 and generates signing keys at runtime. Keep
the named volume to preserve those keys across restarts; do not share it or
include it in the image. Credentials are supplied at runtime only. The image
contains the web pipeline, not the optional academic research/FAISS tooling;
the full Python installation still includes those dependencies.

The health check verifies that the HTTP server responds, not that any external
LLM provider is reachable. This image is for local use only: keep the port
bound to loopback as above. The API does not yet have authentication or rate
limiting.

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Web UI |
| `POST` | `/ask` | Send a query |
| `GET` | `/status` | Pipeline and provider status |
| `GET` | `/health` | Health check |

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "How do I measure exhaust gas temperature around 500 °C?"}'
```

The response includes `response`, `timestamp` and `signature`, plus
internal fields that are being renamed.

## Project layout

```
adapters/   free_llm.py: provider configuration (Groq, OpenRouter, Gemini, Ollama)
core/       server.py (FastAPI), logic.py (pipeline), router.py, security.py,
            verification.py, wisdom.py, economics.py
research/   wisdom_research.py: ArXiv / Scholar search + FAISS memory
scripts/    helper scripts
tests/      test scripts (being migrated to pytest)
```

## Security note

The server is meant for **local development** right now: it has no
authentication, no rate limiting and CORS allows any origin. Do not expose it
to the internet as is. Never commit your `.env` or the `keys/` folder.

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) to get
started; issues labelled `good first issue` are a good entry point.

## License

[MIT](LICENSE)
