# Code excerpts

**What these are:** four illustrative excerpts from the private repository, lightly edited for publication. They show engineering practice and are not a complete or runnable application: the surrounding modules, configuration and data are not published.

**Rights:** © 2026 Zhihao Hu, all rights reserved; no licence is granted (see [../NOTICE.md](../NOTICE.md)).

| Excerpt | What it does (exactly) |
|---|---|
| `untrusted_model_output/strict_reply_parsing.py` | Checks the envelope and syntax of a local model's chat-completion reply. The reply must have finished normally; a reply cut at the token limit is reported as truncated. After removing one Markdown code fence, the text must parse as exactly one JSON object, and duplicate keys and NaN/Infinity are refused. It does **not** validate the object's fields or values; a separate adapter in the full system does that |
| `evaluation/determinism_m15.py` | Exact comparisons between repeated runs. Deterministic outputs are compared byte for byte, or with only declared measurement fields removed. Model outputs are compared at three levels (reply text, candidate fields, reconciled fields), and every difference is listed |
| `evaluation/measured_pipeline_timing.py` | Per-page latency as the sum of measured stage times. Cold start and fixed overheads are reported separately; percentiles use the nearest rank |
| `runtime_safety/resource_watchdog_policy.py` | Host-RAM and whole-GPU-memory precondition and watchdog decisions for local model runs: defer, refuse or stop |

**Not published:**
- the recognition and reconciliation rules, the prompts and the adapters;
- the compliance and approval policies;
- the catalogue and pricing logic;
- the synthetic layout generator and the evaluation harness internals.
