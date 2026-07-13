#!/usr/bin/env python3
"""Fetch Codex reset credits and render a safe Markdown table."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any


DEFAULT_BASE_URL = "https://chatgpt.com/backend-api"
DEFAULT_ENDPOINT = "/wham/rate-limit-reset-credits"


STATUS_KEYS = (
    "status",
    "state",
    "credit_status",
    "reset_credit_status",
    "availability_status",
)
ISSUED_KEYS = (
    "issued_at",
    "issue_date",
    "issued_date",
    "granted_at",
    "grant_date",
    "created_at",
    "created",
    "allocation_date",
    "available_at",
)
EXPIRES_KEYS = (
    "expires_at",
    "expiry_date",
    "expiration_date",
    "expiration",
    "valid_until",
    "ends_at",
)
REDEMPTION_KEYS = (
    "redemption_status",
    "redeem_status",
    "redeem_started_at",
    "redeemed",
    "redeemed_at",
    "claimed",
    "claimed_at",
    "used",
    "used_at",
)


def load_access_token(auth_path: str) -> str:
    path = os.path.expanduser(auth_path)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            auth = json.load(handle)
    except FileNotFoundError as exc:
        raise RuntimeError(f"Auth file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Auth file is not valid JSON: {path}") from exc

    token = None
    if isinstance(auth, dict):
        tokens = auth.get("tokens")
        if isinstance(tokens, dict):
            token = tokens.get("access_token")
        token = token or auth.get("access_token")

    if not isinstance(token, str) or not token.strip():
        raise RuntimeError("No access token found in auth JSON")
    return token.strip()


def fetch_reset_credits(base_url: str, endpoint: str, token: str, timeout: float) -> Any:
    url = base_url.rstrip("/") + "/" + endpoint.lstrip("/")
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "codex-resets-viewer/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Request failed with HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        raise RuntimeError(f"Request failed: {reason}") from exc

    try:
        return json.loads(body)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Endpoint returned non-JSON response") from exc


def flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            child = f"{prefix}.{key}" if prefix else str(key)
            out.update(flatten(item, child))
        return out
    return {prefix: value}


def records_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item if isinstance(item, dict) else {"value": item} for item in payload]
    if not isinstance(payload, dict):
        return [{"value": payload}]

    for key in ("reset_credits", "rate_limit_reset_credits", "credits", "grants", "items", "data"):
        value = payload.get(key)
        if isinstance(value, list):
            return [item if isinstance(item, dict) else {"value": item} for item in value]
        if isinstance(value, dict):
            nested = records_from_payload(value)
            if nested:
                return nested
    return [payload]


def key_score(key: str, aliases: tuple[str, ...]) -> int:
    normalized = key.lower().replace("-", "_")
    leaf = normalized.rsplit(".", 1)[-1]
    if leaf in aliases:
        return 0
    for alias in aliases:
        if leaf.endswith(alias) or alias in leaf:
            return 1
    for alias in aliases:
        if alias in normalized:
            return 2
    return 99


def pick_value(flat: dict[str, Any], aliases: tuple[str, ...]) -> Any:
    matches = sorted(
        ((key_score(key, aliases), len(key), key, value) for key, value in flat.items()),
        key=lambda item: (item[0], item[1], item[2]),
    )
    for score, _, _, value in matches:
        if score < 99 and value not in (None, ""):
            return value
    return None


def format_local_datetime(value: datetime) -> str:
    local = value.astimezone()
    offset = local.utcoffset()
    if offset is None:
        suffix = "UTC"
    else:
        total_minutes = int(offset.total_seconds() // 60)
        sign = "+" if total_minutes >= 0 else "-"
        total_minutes = abs(total_minutes)
        hours, minutes = divmod(total_minutes, 60)
        suffix = f"UTC{sign}{hours:02d}:{minutes:02d}"
    return f"{local:%Y-%m-%d %H:%M:%S} {suffix}"


def format_date(value: Any) -> str:
    if value in (None, ""):
        return "Unknown"
    if isinstance(value, (int, float)):
        timestamp = float(value)
        if timestamp > 10_000_000_000:
            timestamp = timestamp / 1000
        try:
            return format_local_datetime(datetime.fromtimestamp(timestamp, tz=timezone.utc))
        except (OSError, OverflowError, ValueError):
            return safe_cell(value)

    text = str(value).strip()
    iso = text.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(iso)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return format_local_datetime(parsed)
    except ValueError:
        return safe_cell(text)


def format_redemption(value: Any, flat: dict[str, Any]) -> str:
    if value in (None, ""):
        status = pick_value(flat, STATUS_KEYS)
        status_text = status.lower() if isinstance(status, str) else ""
        if "redeem" in status_text:
            return safe_cell(status)
        if status_text in ("available", "expired", "granted", "active"):
            return "Not redeemed"
        return "Unknown"
    if isinstance(value, bool):
        return "Redeemed" if value else "Not redeemed"
    if isinstance(value, (int, float)) and value in (0, 1):
        return "Redeemed" if int(value) == 1 else "Not redeemed"
    if isinstance(value, str) and value.strip():
        leaf_values = {key.rsplit(".", 1)[-1].lower(): val for key, val in flat.items()}
        if leaf_values.get("redeemed_at") == value:
            return f"Redeemed at {format_date(value)}"
        if leaf_values.get("redeem_started_at") == value:
            return f"Redemption started at {format_date(value)}"
    return safe_cell(value)


def safe_cell(value: Any) -> str:
    if value in (None, ""):
        return "Unknown"
    text = str(value)
    text = re.sub(r"[\r\n\t]+", " ", text).strip()
    text = text.replace("|", "\\|")
    return text or "Unknown"


def normalize_rows(payload: Any) -> list[dict[str, str]]:
    rows = []
    for record in records_from_payload(payload):
        flat = flatten(record)
        rows.append(
            {
                "Status": safe_cell(pick_value(flat, STATUS_KEYS)),
                "Issue date": format_date(pick_value(flat, ISSUED_KEYS)),
                "Expiration date": format_date(pick_value(flat, EXPIRES_KEYS)),
                "Redemption status": format_redemption(pick_value(flat, REDEMPTION_KEYS), flat),
            }
        )
    return rows or [{"Status": "Unknown", "Issue date": "Unknown", "Expiration date": "Unknown", "Redemption status": "Unknown"}]


def render_markdown(rows: list[dict[str, str]]) -> str:
    columns = ("Status", "Issue date", "Expiration date", "Redemption status")
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row.get(column, "Unknown") for column in columns) + " |")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Show Codex reset credits as safe Markdown.")
    parser.add_argument("--auth", default="~/.codex/auth.json", help="Path to Codex auth JSON.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Backend API base URL.")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT, help="WHAM endpoint path.")
    parser.add_argument("--timeout", type=float, default=20.0, help="Request timeout in seconds.")
    parser.add_argument("--json", action="store_true", help="Print sanitized normalized rows as JSON.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        token = load_access_token(args.auth)
        payload = fetch_reset_credits(args.base_url, args.endpoint, token, args.timeout)
        rows = normalize_rows(payload)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
