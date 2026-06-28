---
name: codex-resets-viewer
description: Fetch and display Codex reset credits from the WHAM /wham/rate-limit-reset-credits endpoint using ~/.codex/auth.json. Use when the user asks to view Codex reset credits, rate-limit reset credit status, reset credit issue/expiration dates, or redemption status as a safe Markdown table.
---

# Codex Resets Viewer

Use this skill to retrieve the user's Codex reset credits and present only the safe, user-facing fields: status, issue date, expiration date, and redemption status.

## Quick Start

Run the bundled script:

```bash
python3 ~/.codex/skills/codex-resets-viewer/scripts/codex_resets_viewer.py
```

The script:

- Reads `~/.codex/auth.json`.
- Uses `tokens.access_token` as a bearer token.
- Calls `https://chatgpt.com/backend-api/wham/rate-limit-reset-credits`.
- Emits a Markdown table only.

## Safety Rules

- Do not print `~/.codex/auth.json`, access tokens, refresh tokens, ID tokens, account IDs, cookies, or request headers.
- Do not paste raw endpoint JSON into the response unless the user explicitly asks and secrets have been reviewed/redacted.
- Prefer the script output over hand-written parsing. It escapes Markdown control characters and strips newlines from table cells.
- If the request fails, report the HTTP status or local file error without exposing token values.

## Options

Common overrides:

```bash
python3 ~/.codex/skills/codex-resets-viewer/scripts/codex_resets_viewer.py \
  --auth ~/.codex/auth.json \
  --base-url https://chatgpt.com/backend-api
```

Use `--json` only for local debugging. It prints sanitized parsed rows, not the raw response or credentials.
