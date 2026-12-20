# Security Policy

## Reporting a vulnerability

Please do not open a public issue for a suspected security vulnerability. Contact the repository owner through GitHub with a private description of the issue, affected files or endpoints, and reproduction steps.

## Credential handling

- Never commit API keys, tokens, passwords, or `.env` files.
- `.env.example` must contain variable names and placeholder/empty values only.
- Provider keys for Lyzr, Enkrypt AI, Qdrant Cloud, and Deepgram belong in local environment files or deployment-secret managers.
- If a credential is accidentally committed, rotate it immediately and remove it from the current tree in a follow-up commit; removal from the tree does not erase git history.

## Application security notes

The backend supports optional input guardrails through Enkrypt AI and performs local citation verification on generated statistical claims. These controls reduce risk but do not make the system a safety-critical or authoritative scouting platform.
