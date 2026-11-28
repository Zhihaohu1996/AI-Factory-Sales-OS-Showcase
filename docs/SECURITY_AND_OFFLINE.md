# Security and offline execution

This page describes the controls as implemented and tested in the development system. They reduce specific risks; they are not absolute guarantees, and the system has not had an external security audit.

## Self-hosted AI
- **No remote AI path:** the code has no hosted AI adapter, SDK, API key or remote fallback. The configured inference endpoint must be loopback or private-network, and tests check this.
- **Local model files:** they are GGUF files, provided manually (never downloaded by the code), pinned by SHA-256 and checked before every run.
- **Isolated inference:** the model runs in a container with `--network none`, a read-only root filesystem, a non-root user, all capabilities dropped, `no-new-privileges`, and PID, CPU and memory limits. The model, the projector, the job and the staged code are mounted read-only, with one writable output folder.
- **Committed code only:** the staged worker code must match the committed code; otherwise the run is refused.

## Resource safety
- **Precondition:** a run starts only with enough host free RAM to keep a 4 GB margin after model load; otherwise it is deferred, then refused.
- **Watchdog:** it stops the container when host free RAM stays below the target longer than a grace period, falls below a hard floor, or when whole-GPU memory stays above 12 GB.
- **After a stop:** the container is removed and the run is not offered as complete.
- **Seen in practice:** during the benchmark, an unrelated application took memory and the watchdog stopped a run safely, as designed. The run was repeated later.

## Untrusted content
- **Pages and model replies are data.** Injected instructions on pages are recorded as untrusted text. Malformed, truncated or out-of-range replies are refused piece by piece and become review items.
- **The verifier gates agreement:** a caller-side verifier rebuilds the vision candidate from the recorded replies and issues an in-process verification token. Reconciliation does not agree on any field without it. The token is a trust boundary inside one process, not a cryptographic proof.

## Evidence and integrity
- **Evidence on every agreed value:** the input hash, page index, page-image hash, the boxes from both channels and the normaliser version.
- **Manifests and seal:** frozen-output manifests use canonical JSON SHA-256 digests, and the pipeline completion seal is written last.
- **Completion check:** malformed or incomplete seals are refused, and the completion record is bound to the run's execution records and stored documents. Accepted at the source-code and regression-test level; the operational preflight is pending independent acceptance.
- **Platform records:** the platform's audit log is append-only with batch seals. Approvals bind to content hashes, and side effects use an outbox with idempotency keys.

## Data protection in this showcase
**Excluded:**
- real catalogues, customers, financial records, model binaries and credentials;
- private benchmark data and proprietary business logic.

**Synthetic only:** every page, product code (`SY-…`, `SYN-…`), person, company and email address shown here is synthetic, except the acknowledged project author.
