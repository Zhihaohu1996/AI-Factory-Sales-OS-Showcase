# Roadmap

**Everything marked done runs on synthetic data in a local development environment.**

## Done (development stage, synthetic data)
- **Platform foundation:**
  - authentication with TOTP MFA and step-up;
  - role and scope-based authorization;
  - a sealed audit log;
  - a Chinese-first UI shell;
  - a self-hosted AI boundary with egress tests.
- **Synthetic sales loop:** CRM records, a simulated mailbox, inbound handling, stop requests and complaints, and compliance holds.
- **Catalogue and follow-ups:** synthetic catalogue ingestion, template-grounded draft previews (never sent), simulated follow-ups and an executive dashboard.
- **Constrained AI wording preview:** tested with a stand-in engine only.
- **Local model diagnostics:** Qwen3.5 9B and 4B, non-qualifying diagnostics only.
- **Dual-channel catalogue recognition:** the OCR channel, the local vision channel, deterministic reconciliation and evidence crops.
- **B1-V2 Phase A:** a complete-pipeline evaluation on the full synthetic development set. The principal metrics were independently recomputed; it is not a final qualification.
- **Evaluation-integrity corrections:** the evaluator correction and the completion-record binding, independently accepted at the source-code and regression-test level.

## Next
1. **Evaluation integrity:** the evaluator correction and the completion-record binding are independently accepted at the source-code and regression-test level; the operational preflight with actual local inference is pending independent acceptance. Phase A is not a final qualification.
2. **Phase B:** the final evaluation on a sealed, custodian-generated synthetic held-out set. A frozen protocol is prepared and accepted in principle; it needs an independent data custodian, human review of the claim-label pool and separate authorization, and it has not been run. It measures new content within the same layout families and rendering conditions, not new fonts, spacing or degradation settings.
3. **Real catalogue evaluation:** human-verified ground truth on selected real pages (development, held-out and sealed groups). This needs separate authorization, and real data is processed only on company hardware.
4. **Reviewer workbench:** review tasks grouped by cause, for example a per-page code-confirmation pass or "printed or empty?" checks, with crops next to every field.

## Later (planned, not started)
- **Commercial workflow:** quotations with deterministic pricing and version-bound approvals, and sales orders with production handoff.
- **Manufacturing modules:** production, procurement, inventory, quality and shipping.
- **Pilot deployment:** a pilot on company hardware after security, compliance and legal review.

## Not planned
- Hosted AI APIs or remote model fallbacks.
- Autonomous commitments: the design routes prices, delivery dates and certifications to a person.
