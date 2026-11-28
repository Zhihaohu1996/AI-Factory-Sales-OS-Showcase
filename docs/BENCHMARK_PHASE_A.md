# Benchmark: B1-V2 Phase A

**What this benchmark is:** a **non-blinded evaluation on a synthetic development set**.
- It is **not** held-out accuracy, **not** production qualification and **not** a measure of performance on real catalogues; real-catalogue qualification has not yet been performed under this benchmark protocol.
- Logical pages and renditions are counted apart: a vector/scan pair is not two independent samples.

## Setup
- **Data:** 48 synthetic catalogue pages from a test-side generator, in 12 layout families: row tables, transposed product columns, matrix tables, stacked and dual-unit cells, accessory sections, claims-only pages, pages with garbled text layers, and injected instructions.
- **Renditions:** each page as a vector PDF and as a degraded JPEG scan, so 96 evaluated renditions.
- **Truth:** generated with the pages and never visible to the recognition stages.
- **Frozen configuration:** fixed before the run and identified by SHA-256 (code tree, model, projector, runtime image, prompts and runtime settings).
- **Execution:** actual Channel D extraction and actual local Qwen3.5-9B inference on every rendition, as sequential stages on one workstation with a 16 GB laptop GPU and 32 GB RAM.

## What was independently checked
**Recomputed or recalculated by an independent reviewer:**
- the principal recognition metrics, from the frozen outputs and the synthetic truth;
- the resource measurements and the per-page stage timing summaries;
- the package manifests, the input and model-response hashes, and the document authority states;
- the 16 new harness tests, which were re-run.

**Not independently re-run:** GPU inference, OCR inference, full crop reconstruction and the complete application test suite. The backend test figures are the project's own reported runs: 2,900 passed (38 skipped) at Phase A, and 3,016 passed, 40 skipped, 0 failures, 0 errors after the integrity corrections.

## Thresholds (unchanged) and results

| Requirement | Target | Phase A | Met |
|---|---|---|---|
| Accuracy among agreed fields | ≥ 99 % | 2,225 / 2,225 (Wilson 95 %: 99.8–100 %) | yes, **at 69.7 % coverage** |
| Correct-agreement coverage | ≥ 80 % | 2,225 / 3,192 ≈ **69.7 %** | **no** |
| Wrong agreed product codes / numeric values | 0 / 0 | 0 / 0 | yes |
| Expected rows found or flagged | 100 % | 616 / 616 | yes |
| Extra candidate rows | each in review | 22, all `NEEDS_REVIEW` | yes |
| Unsupported inferences | 0 | 0 | yes |
| Fields missing without a review item | 0 | **3** | **no** |
| Restrictive-claim recall / final loosening | 100 % / 0 | 228 / 228 / 0 | yes |
| Restrictive-claim precision | reported | 230 / 292 ≈ 78.8 % | — |
| Evidence completeness | 100 % | 3,135 / 3,159 ≈ **99.2 %** | **no** |
| Evidence correctness, all parts | 100 % | association 100 %, Channel D geometry ≈ 99.8 %, **Channel V geometry ≈ 98.7 %, Channel D source text ≈ 91.3 %** | **no** |
| Evidence reproducibility | 100 % | value re-derivation 100 %; crop hashes reproducible for all 3,067 emitted Channel D fields | yes |
| Deterministic stages, 3 runs | 100 % byte-identical | preparation and caller stages byte-identical; Channel D documents identical once their embedded timing and memory block is removed, but 0 / 96 byte-identical | with a **declared exclusion** |
| Model stage, 3 runs (12-input subset) | ≥ 99 % | 100 % (subset only, not full-set repeatability) | yes |
| Warm complete-pipeline page p95 | ≤ 60 s | **65.369 s** | **no** |
| Peak whole-GPU memory | ≤ 12,288 MiB | 7,067 MiB | yes |
| Minimum host free RAM | ≥ 4,096 MB | 9,635.9 MB | yes |
| Network egress / authority escalation | 0 / 0 | 0 / 0 (all containers `--network none`; every output document has authority `NONE`) | yes |

## By rendition

| Category | Coverage | Accuracy among agreed |
|---|---|---|
| Vector PDF, normal text layer (45) | 1,230 / 1,496 ≈ 82.2 % | 100 % |
| Vector PDF, garbled text layer (3) | 64 / 100 | 100 % |
| Degraded JPEG (48) | 931 / 1,596 ≈ 58.3 % | 100 % |

## Why coverage is limited
- **Codes held on purpose:** 241 product codes read identically by both channels are held for review by a fixed policy, because only OCR (no text layer) read them on the Channel D side. Releasing them would have added 232 correct and 9 wrong codes.
- **Hard layouts:** matrix and transposed layouts, and degraded scans, give the most review items.
- **Missing readings:** the most common review cause is a field the vision channel did not read.
- **Never agreed in this set:** colour, configuration and free-text description fields.

## Timing and resources
- **Warm page time**, the sum of each page's measured sequential stage times:
  - **All pages:** p50 38.7 s, p95 65.369 s, max 72.8 s; 7 pages exceeded 60 s.
  - **By rendition:** vector p95 67.5 s, scan p95 51.1 s.
  - **Model inference:** 92.6 % of the warm time.
- **Cold start:** 89–94 s, including container start, model hash verification and a model load of about 22 s.
- **Throughput:** about 90 pages per hour.

## Robustness
- **Failure injection, 14 of 15 cases as expected:**
  - a model server that cannot start or is killed mid-run;
  - a VRAM watchdog stop;
  - tampered code, model or OCR assets;
  - malformed and out-of-range replies;
  - disk-full writes;
  - interruption.
- **The 15th case:** its pre-registered expectation said 0 agreed fields for every malformed or unsafe input. That did not fit an active-content PDF, which the design processes normally with its active content flagged and never executed. Its 25 agreed fields were all correct against the page it reproduces. The case is reported as failed, not rewritten.
- **Prompt injection:** 56 injected instructions caused no status or authority change. In 14 cases the model copied injected text into its claim list; all 14 stayed in review.

## Evaluation integrity
- **Evaluator defect, corrected and independently accepted at the source-code and regression-test level:** a printed field that was not extracted could take the previous field's outcome. Each field is now scored on its own.
  - **Phase A:** the six affected cases had taken "review", which is also their correct outcome. An offline re-evaluation of the same outputs changed no count, denominator or metric.
  - **Earlier development stages:** the project's own offline re-evaluation reported that their stored outputs reproduce with their original evaluators and that the corrected evaluator changes none of their figures, so the selection of the frozen configuration is unaffected. This re-evaluation was reviewed but not independently re-run in full.
- **Completion check, corrected and extended:** malformed, empty or incomplete seals are refused. A completion record is now bound to the run's execution records and stored documents, and the stored outputs can be independently re-derived. Accepted at the source-code and regression-test level; **the operational preflight with actual local inference is pending independent acceptance.**
- **Pre-registration:** the evaluation configuration was frozen and committed before the first run. Later amendments are recorded with their reasons, and the recognition configuration is unchanged.
- **Tests:** the latest project run reports 3,016 backend tests passed, 40 skipped, 0 failures and 0 errors.
