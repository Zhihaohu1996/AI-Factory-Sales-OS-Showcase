# Illustrative excerpt from the private AI Factory Sales OS repository (lightly edited for publication).
# It is not a complete, runnable application and is shown for portfolio review only.
# Copyright (c) 2026 Zhihao Hu. All rights reserved. No licence is granted.

"""Exact repeatability checks between repeated pipeline runs (stdlib only).

Deterministic stages are compared byte for byte, or after removing only declared measurement fields (wall times and
process memory embedded in the OCR channel's documents). The model stage is compared at three levels: the model's reply
text per request, the vision channel's candidate fields, and the reconciled fields. Every difference is listed; nothing
is matched approximately."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def _load(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def _canon(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def _d_doc(stage: Path, name: str) -> tuple[bytes, Any] | None:
    d = stage / "d" / name
    seal = d / "RUN_COMPLETE.json"
    if not seal.is_file():
        return None
    o = _load(seal)["outputs"][0]
    data = (d / o["path"]).read_bytes()
    return data, json.loads(data)


def without_measurements(doc: Any) -> Any:
    out = json.loads(json.dumps(doc))
    for p in out.get("pages", []):
        p.pop("processing", None)
    return out


def compare_d(a: Path, b: Path, names: list[str]) -> dict[str, Any]:
    res: dict[str, Any] = {"inputs": len(names), "byte_identical": 0, "identical_without_measurements": 0,
                           "differences": []}
    for n in names:
        x, y = _d_doc(a, n), _d_doc(b, n)
        if x is None or y is None:
            res["differences"].append({"input": n, "kind": "MISSING_OUTPUT"})
            continue
        res["byte_identical"] += int(x[0] == y[0])
        same = _canon(without_measurements(x[1])) == _canon(without_measurements(y[1]))
        res["identical_without_measurements"] += int(same)
        if not same:
            res["differences"].append({"input": n, "kind": "CONTENT_DIFFERS", "paths": diff_paths(
                without_measurements(x[1]), without_measurements(y[1]))[:20]})
    return res


def diff_paths(x: Any, y: Any, path: str = "") -> list[str]:
    if type(x) is not type(y):
        return [path or "/"]
    if isinstance(x, dict):
        out = []
        for k in sorted(set(x) | set(y)):
            if k not in x or k not in y:
                out.append(f"{path}/{k}")
            else:
                out += diff_paths(x[k], y[k], f"{path}/{k}")
        return out
    if isinstance(x, list):
        if len(x) != len(y):
            return [f"{path}[len {len(x)} vs {len(y)}]"]
        return [p for i, (u, v) in enumerate(zip(x, y, strict=True)) for p in diff_paths(u, v, f"{path}[{i}]")]
    return [] if x == y else [path or "/"]


def compare_prepare(a: Path, b: Path) -> dict[str, Any]:
    fa = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (a / "job").iterdir()}
    fb = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (b / "job").iterdir()}
    diff = sorted(k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k))
    return {"files": len(set(fa) | set(fb)), "identical": len([k for k in fa if fb.get(k) == fa[k]]),
            "differences": diff[:50]}


def compare_caller(a: Path, b: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for part in ("candidates", "rec"):
        ma, mb = _load(a / f"{part}_frozen.json"), _load(b / f"{part}_frozen.json")
        diff = sorted(k for k in set(ma["files"]) | set(mb["files"]) if ma["files"].get(k) != mb["files"].get(k))
        out[part] = {"files": len(set(ma["files"]) | set(mb["files"])), "set_equal": ma["set_sha256"] == mb[
            "set_sha256"], "identical": len(set(ma["files"]) | set(mb["files"])) - len(diff), "differences": diff[:50]}
    return out


def _content(raw: bytes) -> str | None:
    try:
        return str(json.loads(raw)["choices"][0]["message"]["content"])
    except (ValueError, KeyError, IndexError, TypeError):
        return None


def _v_fields(cand: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for p in cand["pages"]:
        for r in p["rows"]:
            for name, f in r["fields"].items():
                out[f"p{p['page_index']}/{r['row_ref']}/{name}"] = [f["raw_text"], f["status"], f["region"]]
        for i, c in enumerate(p["claims"]):
            out[f"p{p['page_index']}/claim{i}"] = [c["text"], c["bucket"], c["topics"], c["region"]]
    return out


def _rec_fields(rec: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for p in rec["pages"]:
        for r in p["rows"]:
            for name, f in r["fields"].items():
                out[f"p{p['page_index']}/{r['row_key']}/{name}"] = [f["state"], f["cause"], f["value"]]
        for i, c in enumerate(p["claims"]):
            out[f"p{p['page_index']}/claim{i}"] = [c["text"], c["bucket"], c["topics"], c["provenance"]]
    out["outcome"] = rec["outcome"]
    return out


def _field_compare(xs: dict[str, Any], ys: dict[str, Any], label: str, n: str) -> tuple[int, int, list[Any]]:
    keys = set(xs) | set(ys)
    diff = [{"input": n, "level": label, "key": k, "a": xs.get(k), "b": ys.get(k)} for k in sorted(keys)
            if xs.get(k) != ys.get(k)]
    return len(keys), len(keys) - len(diff), diff


def compare_model(a: Path, b: Path, names: list[str]) -> dict[str, Any]:
    """Run `a` against run `b` on `names` (both complete pipeline runs)."""
    ra, rb = _load(a / "v" / "container" / "run.json"), _load(b / "v" / "container" / "run.json")
    ia = {r["request_id"]: r for r in ra["requests"] if r["input_name"] in names}
    ib = {r["request_id"]: r for r in rb["requests"] if r["input_name"] in names}
    resp: dict[str, Any] = {"requests": len(set(ia) | set(ib)), "identical_text": 0, "differences": []}
    for rid in sorted(set(ia) | set(ib)):
        x, y = ia.get(rid), ib.get(rid)
        tx = _content((a / "v" / "container" / x["response_file"]).read_bytes()) if x and x.get("response_file") else None
        ty = _content((b / "v" / "container" / y["response_file"]).read_bytes()) if y and y.get("response_file") else None
        if tx is not None and tx == ty:
            resp["identical_text"] += 1
        else:
            resp["differences"].append({"request_id": rid, "a_chars": len(tx or ""), "b_chars": len(ty or ""),
                                        "a_outcome": (x or {}).get("outcome"), "b_outcome": (y or {}).get("outcome")})
    out: dict[str, Any] = {"responses": resp}
    for level, sub, fn in (("channel_v_candidate", "candidates", _v_fields), ("reconciliation", "rec", _rec_fields)):
        tot = same = 0
        diffs: list[Any] = []
        for n in names:
            pa, pb = a / "caller" / sub / f"{n}.json", b / "caller" / sub / f"{n}.json"
            xs = fn(_load(pa)) if pa.is_file() else {}
            ys = fn(_load(pb)) if pb.is_file() else {}
            t, s, d = _field_compare(xs, ys, level, n)
            tot, same, diffs = tot + t, same + s, diffs + d
        out[level] = {"fields": tot, "identical": same, "share": round(same / tot, 4) if tot else None,
                      "differences": diffs}
    return out
