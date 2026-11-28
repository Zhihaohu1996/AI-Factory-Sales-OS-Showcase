# Illustrative excerpt from the private AI Factory Sales OS repository (lightly edited for publication).
# It is not a complete, runnable application and is shown for portfolio review only.
# Copyright (c) 2026 Zhihao Hu. All rights reserved. No licence is granted.

"""Parsing an untrusted local-model reply (OpenAI-compatible chat-completion JSON from a llama.cpp server).

`reply_object(raw)` returns the reply's JSON object, or an issue kind with a short detail. It checks only the envelope
and the JSON syntax:
- the response is a chat completion with a first choice;
- the reply finished normally (`finish_reason == "stop"`); a reply cut at the token limit is TRUNCATED_OUTPUT;
- the text, after removing one surrounding Markdown code fence, is exactly one JSON object;
- duplicate keys and the non-standard constants NaN / Infinity are refused.
It does NOT validate the object's fields, types or values: in the full system a separate, stricter adapter does that,
and anything refused becomes a review item rather than a guess."""

from __future__ import annotations

import json
import re
from typing import Any

FENCE = re.compile(r"```(?:json)?[ \t]*\n(.*)\n[ \t]*```", re.S)


class _Duplicate(ValueError):
    pass


def _no_dupes(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise _Duplicate("duplicate key")
    return dict(pairs)


def _bad_constant(name: str) -> Any:
    raise ValueError(f"non-finite number {name}")


def reply_object(raw: bytes) -> tuple[dict[str, Any] | None, str | None, str]:
    """(object, None, "") for a usable reply, else (None, issue kind, detail)."""
    try:
        resp = json.loads(raw)
        ch = resp["choices"][0]
        finish, content = ch.get("finish_reason"), (ch.get("message") or {}).get("content")
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        return None, "MODEL_ERROR", "the response is not a chat completion"
    if finish == "length":
        return None, "TRUNCATED_OUTPUT", "the reply stopped at the output token bound"
    if finish != "stop" or not isinstance(content, str):
        return None, "MODEL_ERROR", f"the reply did not finish normally ({str(finish)[:40]})"
    text = content.strip()
    m = FENCE.fullmatch(text)
    if m:
        text = m.group(1).strip()
    try:
        obj = json.loads(text, object_pairs_hook=_no_dupes, parse_constant=_bad_constant)
    except _Duplicate:
        return None, "MALFORMED_JSON", "duplicate keys"
    except ValueError as exc:
        return None, "MALFORMED_JSON", str(exc)[:200]
    if not isinstance(obj, dict):
        return None, "MALFORMED_JSON", "the reply is not a JSON object"
    return obj, None, ""
