# AI Factory Sales OS — Showcase

**A self-hosted, evidence-first AI platform for B2B manufacturing sales, with a dual-channel (OCR + local vision model) catalogue recognition pipeline.**

*Author: Zhihao Hu. An independently led engineering project developed with AI-assisted coding, systematic testing, and iterative technical review.*

> **Status:**
> - **Development stage, synthetic data only:** not production software, not deployed at a factory, and not used with real customers. There has been no customer outreach and no business result has been measured.
> - **Benchmark:** a **non-blinded evaluation on a synthetic development set**, not held-out accuracy and not production qualification. The recognition candidate has **not** met all of its qualification thresholds (see [Known limitations](#known-limitations)).
> - **This repository is a portfolio showcase:** architecture, four illustrative code excerpts, synthetic demonstration material and benchmark results. The application itself is in a separate private repository.

---

## Why this project exists

**The setting:** a small export manufacturer of plastic housewares sells to international B2B buyers.

**The work it wants to automate:**
- reading its own product catalogues (multi-page PDFs with dense bilingual tables, matrix layouts and scanned pages);
- keeping product facts correct;
- answering buyer questions;
- following up on sales opportunities.

**The constraints:**
- **No cloud AI:** company data stays on its own hardware.
- **Avoid wrong product facts (a design objective, not a guarantee):** a wrong product code, size or capacity in a sales email is worse than no answer, so the system is designed to send anything uncertain to a person.
- **Humans own commitments:** prices, delivery dates, certifications and legal or commercial promises.
- **Consumer hardware:** one workstation with a 16 GB laptop GPU.

**The design that follows:** AI proposes and deterministic code decides. An automated fact must carry checkable evidence, and anything uncertain becomes a review item for a person instead of a guess.

## What exists today

| Capability | Status |
|---|---|
| Web platform: TOTP MFA, step-up, role/scope-based access, append-only audit log with batch seals | **Implemented**, demonstrated with synthetic data |
| CRM records, inbound handling, stop requests and complaints, compliance holds | **Implemented**, synthetic data |
| Customer emails and follow-ups (at most two follow-ups, business-day rules, virtual clock) | **Simulated**: a local Mailpit test sink and `.test` addresses only; no real email is sent |
| Catalogue ingestion and template-grounded draft previews (drafts cite their source facts and are never sent) | **Implemented**, synthetic catalogue data |
| Executive dashboard with drill-down (SQL-computed figures, no AI-generated numbers) | **Implemented**, synthetic data |
| AI wording preview around verbatim facts | **Implemented with a test stand-in engine only**; no real model has been run for it |
| Dual-channel catalogue recognition: OCR channel and local Qwen3.5-9B vision channel, deterministic reconciliation | **Implemented with actual offline OCR and actual local model inference**, evaluated on synthetic pages |
| Production integration (real mailboxes, real catalogues, quotations, orders) | **Planned** |
| Deployment at a real factory | **Future**, after security, compliance and legal review |

### Catalogue recognition

| Part | What it does |
|---|---|
| **Channel D (deterministic)** | Reads the PDF text layer (PDFium) and audits it against the visible page. Runs CPU OCR (RapidOCR with PP-OCR models), reconstructs the layout grid and tables, and extracts fields **without repairing** printed characters. Records extraction-time evidence crops with pixel hashes |
| **Channel V (local vision model)** | Qwen3.5-9B (Q4_K_M) with its vision projector on llama.cpp, in a network-less, read-only, non-root GPU container. A reading pass gives the texts and a separate grounding pass gives the regions. Model replies are treated as untrusted data and parsed by a strict adapter |
| **Deterministic reconciliation** | A field becomes `AGREED_UNVERIFIED` only when **all** of these hold: both channels read it; the same normaliser gives identical values and units; the evidence regions overlap and are specific; both channels are bound to the same input, page and page-image hash; and the vision run record has been re-verified by a caller-side verifier. Otherwise the field is `NEEDS_REVIEW` with one explicit cause. Restrictive claim topics can only become stricter |

**There is no automatic approval path.** The best state any field can reach is `AGREED_UNVERIFIED`, a candidate for human confirmation. Every output document carries authority `NONE`.

### Evaluation engineering
- **One measured pipeline:** a complete-pipeline harness runs from the original input file to persisted, sealed output, and measures every stage.
- **Identity checks before every run:** the code tree, model and projector hashes, prompts, runtime settings and container image. A mismatch refuses the run.
- **Truth isolation:** the recognition stages refuse to start when benchmark truth is mounted, and the evaluator reads truth only after the outputs are sealed.
- **Repeatability and failure injection:** crashed or unavailable model server, VRAM watchdog stop, tampered assets, malformed replies, disk-full writes, interruption and injected instructions.

## Benchmark: B1-V2 Phase A

**What it is:** a **non-blinded synthetic development evaluation**, not held-out accuracy or production qualification.
- **Data:** 48 synthetic catalogue pages in 12 layout families, each rendered as a vector PDF and as a degraded JPEG, so 96 evaluated renditions.
- **Method:** actual local OCR and actual local Qwen inference on all 96, under a configuration frozen before the run.
- **Independent review:** a reviewer recomputed the principal recognition metrics from the frozen outputs and the synthetic truth, and recalculated the resource and timing summaries. GPU inference, OCR inference, full crop reconstruction and the complete test suite were **not** independently re-run.

| Measure | Result |
|---|---|
| Agreed fields that were correct | **2,225 / 2,225**, **at 69.7 % coverage** (see the next row) |
| Correct-agreement coverage, all renditions | **2,225 / 3,192 = 69.7 %** (target 80 %, **not met**) |
| — normal PDFs / garbled-text-layer PDFs / degraded JPEGs | 1,230 / 1,496 (82.2 %) · 64 / 100 · 931 / 1,596 (58.3 %) |
| Wrong agreed product codes / numeric values | **0 / 0** |
| Expected product rows discovered | **616 / 616**, plus 22 extra candidate rows, all kept in review |
| Restrictive-claim recall / precision | 228 / 228 · 230 / 292 (78.8 %) |
| Evidence completeness | 3,135 / 3,159 (99.2 %, target 100 %, **not met**) |
| Fields missing without a review item | 3 (target 0, **not met**) |
| Warm page time, p95 (sum of measured sequential stage times) | **65.369 s** (target 60 s, **not met**) |
| Peak whole-GPU memory / minimum host free RAM | 7,067 MiB / 9,635.9 MB |
| Failure-injection cases behaving as expected | 14 / 15 (the 15th: an expectation written too strictly; see the benchmark document) |
| Backend test suite (latest project run, after the integrity corrections) | 3,016 passed, 40 skipped, 0 failures, 0 errors |

Full results, denominators and caveats: [docs/BENCHMARK_PHASE_A.md](docs/BENCHMARK_PHASE_A.md).

## Known limitations

**Unmet thresholds:**
- coverage 69.7 % (degraded scans 58.3 %);
- latency p95 65.4 s, of which model inference is 92.6 %;
- evidence completeness 99.2 %;
- Channel D source-text evidence matching about 91.3 % and Channel V evidence geometry about 98.7 %;
- 3 silently missing fields.

**Evaluation integrity (development stage):**
- **Evaluator defect, corrected:** every field is now scored from its own output. The correction was independently accepted at the source-code and regression-test level. Re-evaluating the stored Phase A outputs offline, with no new inference, changed no reported figure. The project's own offline re-evaluation of earlier development stages reported no change caused by the corrected evaluator; that re-evaluation was not independently re-run in full.
- **Completion check, corrected and extended:** malformed or incomplete completion seals are refused, and a completion record is now bound to the run's execution records and stored documents, with an independent re-derivation of the stored outputs. This was independently accepted at the source-code and regression-test level. **An operational preflight with actual local inference is pending independent acceptance.**
- **What "complete" means:** a complete run means the pipeline executed completely and its records are consistent. It is not a recognition qualification.

**Scope:**
- **Synthetic and non-blinded:** no held-out set and no real catalogue page has been evaluated yet; real-catalogue qualification has not been performed under this benchmark protocol.
- **Claim labels are heuristic:** a bilingual claim-pairing heuristic can over-attribute topics. That makes labels stricter, never looser, and every claim needs human review.

## Screenshots (synthetic data)

| Grounded draft preview | Price question routed to a person | Executive dashboard |
|---|---|---|
| ![Grounded draft preview](docs/screenshots/03-grounded-draft-preview.png) | ![Price question routed to a person](docs/screenshots/04-price-question-routed-to-a-person.png) | ![Executive dashboard](docs/screenshots/06-executive-dashboard.png) |

**More material:**
- [the screenshots, with captions](docs/screenshots/README.md);
- [the synthetic catalogue pages and a sanitized reconciliation example](demo/synthetic/README.md).

## Architecture

The full set of diagrams is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the platform, the recognition pipeline, the evaluation harness and the trust boundaries.

```mermaid
flowchart LR
    IN[Catalogue page<br/>PDF or scan] --> D[Channel D<br/>text layer + OCR<br/>layout + fields]
    IN --> V[Channel V<br/>local Qwen3.5-9B vision<br/>reading + grounding]
    D --> R{Deterministic<br/>reconciliation}
    V --> VR[Run-record<br/>verifier] --> R
    R -->|both agree, evidence checks pass| A[AGREED_UNVERIFIED]
    R -->|anything uncertain| Q[NEEDS_REVIEW + cause]
    A --> H[Human review queue]
    Q --> H
```

## Technology

| Area | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL 16 |
| Frontend | React 18, TypeScript, Ant Design 5, TanStack Query (Chinese-first UI) |
| Local AI | llama.cpp (pinned build, CUDA), Qwen3.5-9B Q4_K_M + F16 vision projector, GGUF |
| OCR and documents | PDFium (pypdfium2), RapidOCR with PP-OCR ONNX models on CPU, Pillow, OpenCV |
| Isolation | Docker: `--network none`, read-only root, non-root user, dropped capabilities, memory, CPU and PID limits |
| Quality | pytest, Vitest, Playwright, ruff, mypy `--strict` on the core and recognition code |
| Evaluation | A custom harness (M1–M15 metrics, Wilson intervals), frozen-output manifests, failure injection |

## Repository contents

```
docs/            architecture, benchmark, security, roadmap; docs/screenshots/ (synthetic UI)
examples/        four illustrative code excerpts (not a runnable application)
demo/synthetic/  synthetic catalogue pages and a sanitized, reduced reconciliation example
benchmark/       Phase A headline results (JSON)
```

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md).
- **Next for recognition:**
  1. complete the operational preflight of the corrected evaluation pipeline;
  2. a sealed held-out evaluation (Phase B), with an independent data custodian and human review of claim labels, after separate authorization;
  3. human-verified real-page evaluation.
- **Next for the product:** a reviewer workbench that groups review tasks.
- **Later:** quotations, orders and manufacturing modules.

## Rights

© 2026 Zhihao Hu. All rights reserved. No licence is granted; see [NOTICE.md](NOTICE.md).
