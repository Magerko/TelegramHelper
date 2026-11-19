# Contributing

Thanks for taking a look. This is a small personal-assistant project, so the process is light.

## Ideas, questions, bugs

Open an [issue](../../issues) first, especially for anything bigger than a small fix. Use the templates:
a bug report needs the steps, what you expected and the relevant log lines (remove tokens and personal data).

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m pytest -q
```

The test suite mocks Telegram, the LLM providers and Qdrant (embedded in-memory mode), so it needs no
tokens, no network and no GPU. Please do not commit real keys, session files or `data/`.

## Pull requests

- One logical change per pull request, with tests for the behaviour you touch.
- Run `python -m pytest -q` before pushing; CI runs the same command.
- Code comments are short, in English, and explain why rather than what.
- User-visible text lives in `src/locales/*.py` and must exist in all four languages (en, ru, uk, zh);
  `tests/test_i18n.py` checks this. If you cannot translate a language, write the English text and say so in the PR.
- A change to the database schema or to vector ids needs an automatic migration at startup that keeps existing data.
