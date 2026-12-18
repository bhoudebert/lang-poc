# Security

## Secrets

Keys and tokens live in environment variables or an untracked `.env`, never in the repository. `.env` is git-ignored;
commit an `.env.example` with the names and no values. If a secret is ever committed, treat it as leaked: revoke it, then
remove it from the history.

## What this project reaches

- The chat and embedding model endpoint: Ollama on `localhost:11434` by default, or whatever `LLM_BASE_URL` /
  `EMBED_BASE_URL` point to (a LiteLLM proxy, a hosted provider). Prompts and demo data are sent there.
- `lang-poc ui` opens an HTTP server on `127.0.0.1:8765` (localhost only, no authentication): anything that can
  reach it can run the demos and their tools. The CLI demos open no port. No files are written; memory
  (checkpointers, vector store) is in-process only.
- Model output is untrusted: the `calculator` tool parses a restricted arithmetic AST instead of calling `eval()`.

## Reporting a vulnerability

Open a private security advisory on the repository (Security tab, "Report a vulnerability"), or contact the maintainer
directly. Please do not open a public issue for a vulnerability. Expect an answer within a few days.

## Supported versions

The latest release receives fixes.
