# Illustrative excerpt from the private AI Factory Sales OS repository (lightly edited for publication).
# It is not a complete, runnable application and is shown for portfolio review only.
# Copyright (c) 2026 Zhihao Hu. All rights reserved. No licence is granted.

"""Per-page latency from a pipeline run's own measured records (stdlib only).

The warm page time is the SEQUENTIAL sum of that page's measured stage times: input verification, the OCR channel,
the vision channel's view preparation, every model request of the page (failed requests included), and the caller-side
derivation, verification, reconciliation and persistence. Cold start (container start, model hash check and model load,
up to the first finished page) and fixed per-run overheads are reported separately and never mixed into the warm
figures. Percentiles use the nearest rank. Nothing is estimated or assumed to overlap."""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any


def _load(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def pct(vals: list[float], q: float) -> float | None:
    if not vals:
        return None
    s = sorted(vals)
    k = max(0, min(len(s) - 1, int(round(q * (len(s) - 1)))))  # nearest rank on n-1
    return round(s[k], 3)


def stats(vals: list[float]) -> dict[str, Any]:
    return {"n": len(vals), "p50": pct(vals, 0.5), "p95": pct(vals, 0.95), "max": round(max(vals), 3) if vals else None,
            "mean": round(statistics.fmean(vals), 3) if vals else None}


def compose(run: Path) -> dict[str, Any]:
    rec = _load(run / "pipeline_record.json")
    inv = _load(run / "cfg" / "inventory.json")["inputs"]
    chk = _load(run / "inputs_check.json")["inputs"]
    d = _load(run / "d_stage" / "stage_d.json")
    prep = _load(run / "v" / "stage_prepare.json")
    caller = _load(run / "caller" / "stage_caller.json")
    vrun_p = run / "v" / "container" / "run.json"
    vrun = _load(vrun_p) if vrun_p.is_file() else {"requests": []}
    model: dict[str, float] = {}
    last_resp: dict[str, float] = {}
    for r in vrun["requests"]:
        model[r["input_name"]] = model.get(r["input_name"], 0.0) + float(r.get("wall_s") or 0.0)
        if r.get("response_file"):
            f = run / "v" / "container" / r["response_file"]
            if f.is_file():
                last_resp[r["input_name"]] = max(last_resp.get(r["input_name"], 0.0), f.stat().st_mtime)
    pages = {}
    for name in sorted(inv):
        c = caller["inputs"].get(name, {})
        parts = {"input_verify_s": chk.get(name, {}).get("verify_s", 0.0),
                 "channel_d_s": d["inputs"].get(name, {}).get("wall_s", 0.0),
                 "prepare_s": prep["inputs"].get(name, 0.0), "model_requests_s": round(model.get(name, 0.0), 3),
                 "caller_s": round(sum(float(v) for v in c.values()), 3)}
        pages[name] = {**parts, "page_s": round(sum(parts.values()), 3)}
    st = rec["stages"]
    v = st.get("channel_v", {})
    first = sorted(vrun["requests"], key=lambda r: r["request_id"])
    order = list(dict.fromkeys(r["input_name"] for r in vrun["requests"]))
    cold = None
    if order and v.get("started_epoch") and order[0] in last_resp:
        cold = round(last_resp[order[0]] - float(v["started_epoch"]), 3)
    overhead = {
        "identity_s": (rec.get("identity") or {}).get("wall_s"),
        "channel_d_container_s": round(st["channel_d"]["wall_s"] - sum(x["wall_s"] for x in d["inputs"].values()), 3),
        "channel_d_engine_init_s": d.get("engine_init_s"),
        "prepare_container_s": round(st["prepare"]["wall_s"] - sum(prep["inputs"].values()), 3),
        "channel_v_outside_requests_s": round((v.get("wall_s") or 0.0) - sum(model.values()), 3),
        "caller_container_s": round(st["caller"]["wall_s"] - sum(p["caller_s"] for p in pages.values()), 3)}
    warm = [p["page_s"] for p in pages.values()]
    total = float(rec["total_wall_s"])
    return {"execution_mode": rec["execution_mode"], "pages": pages,
            "warm_page_s": stats(warm),
            "warm_page_s_by_rendition": {k: stats([p["page_s"] for n, p in pages.items() if n.endswith(ext)])
                                         for k, ext in (("vector_pdf", ".pdf"), ("degraded_jpeg", ".jpg"))},
            "model_only_s": stats([p["model_requests_s"] for p in pages.values()]),
            "stage_share_of_warm_time": {k: round(sum(p[k] for p in pages.values()) / sum(warm), 4) if warm else None
                                         for k in ("input_verify_s", "channel_d_s", "prepare_s", "model_requests_s",
                                                   "caller_s")},
            "over_60_s": sum(1 for x in warm if x > 60.0),
            "cold": {"first_page_from_channel_v_stage_start_s": cold, "model_load_s": vrun.get("load_s"),
                     "first_page_requests": [r["request_id"] for r in first if r["input_name"] == (order or [None])[0]]},
            "run_overheads_s": overhead, "run_total_wall_s": total,
            "throughput_pages_per_hour": round(len(pages) * 3600 / total, 2) if total else None,
            "first_request_order": order[:3]}
