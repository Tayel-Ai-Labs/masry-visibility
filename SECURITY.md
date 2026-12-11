# Security

## What this repository runs

- **The skill** (`skills/masry-visibility/`) is Markdown: instructions for an agent.
- **The scripts** (`scripts/`) use the Python standard library only. They run
  only when you start them. They call your local `claude` CLI and nothing else:
  no other network access, no telemetry, no API keys read or stored.
- **What leaves your machine:** each tracked question, sent to Anthropic
  through `claude -p` with web search enabled (`ask_claude.py`), and, for
  answers that name the business, that answer plus the owner's `facts` sent to
  Anthropic for judging (`judge.py`). Nothing is sent anywhere else.
- **Isolation:** every call runs in a new empty temp folder with its own system
  prompt, `--strict-mcp-config` and `--disable-slash-commands`, so your
  projects, MCP servers and skills are not visible to it.

## Reporting a vulnerability

If you find something that could harm users (a prompt-injection path, a leak of
business data, a problem in a script), please report it privately through
GitHub's
[private vulnerability reporting](https://github.com/Tayel-Ai-Labs/masry-visibility/security/advisories/new)
rather than a public issue.

We aim to reply within 7 days and to fix confirmed issues in the next release.

## Supported versions

Only the latest version on `main` is supported.
