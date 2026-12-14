# Contributing to Raziel Relay LLM

Thanks for your interest! This project is small and in the middle of a
refactor, so focused contributions are the most helpful.

## Where to start

- Look for issues labelled **`good first issue`**: they are small and well scoped.
- Issues labelled **`help wanted`** are bigger.
- If you want to work on something that has no issue yet, open one first so we
  can agree on the approach before you write code.
- Comment on an issue to say you are working on it, so work is not duplicated.

## Development setup

1. Fork the repository and clone your fork.
2. Follow the [Quick start](README.md#quick-start). Ollama is the easiest
   option for development: no keys and no rate limits.
3. Create a branch from `main`:
   ```bash
   git checkout -b fix/short-description
   ```

## Making changes

- Keep each pull request to **one topic**. Small PRs are reviewed faster.
- Follow **PEP 8**. Use clear, descriptive names; avoid metaphorical or themed
  names in code (the project is moving away from them).
- Add docstrings to new public functions and classes.
- Write code comments and docs in English.
- Do not add vendor-specific SDKs for LLM providers: use the
  OpenAI-compatible path in `adapters/free_llm.py`.
- **Never commit secrets**: `.env`, API keys, `keys/` or `*.pem` files.
  The `.gitignore` covers them; double-check with `git status` before you commit.

## Testing

Run the tests that touch your change before opening a PR. The router tests
use pytest and need no network, models or API keys. From the repository root:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests/test_router.py -q
```

For the offline API and static UI tests, install the server dependencies
from the Quick start as well as the development requirements. The latter
include HTTPX for FastAPI's TestClient:

```bash
python -m pytest tests/test_api_access.py tests/test_static_ui.py -q
```

Other test scripts are still being migrated to pytest. Run those scripts
individually as needed.

Some test scripts still use old import paths from before the folder
reorganization and fail to import; fixing that is one of the open issues.

If you fix a bug, add a test that would have caught it when possible.

## Pull requests

1. Push your branch to your fork and open a PR against `main`.
2. Fill in the PR template: what changed, why, and how you tested it.
3. Link the issue it closes (`Closes #123`).
4. A maintainer will review it. Please be patient and open to feedback.

## Reporting bugs and ideas

Use the issue templates. For bugs, include your OS, Python version, the
provider and model you use, and the steps to reproduce.

**Do not report security problems in public issues.** Use GitHub's
"Report a vulnerability" option in the Security tab of the repository instead.

## Code of conduct

Be respectful and constructive. Harassment or personal attacks are not
tolerated.

By contributing, you agree that your contributions are licensed under the
[MIT License](LICENSE).
