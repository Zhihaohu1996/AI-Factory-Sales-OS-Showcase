# Screenshots (synthetic demonstration data)

**About these captures:**
- **Source:** the local development stack during the owner demo walkthrough, with the Chinese-first UI.
- **Synthetic data only:** every company, buyer, product (`SYN-…`), price and email address (`*.test`) is synthetic. The banner 合成数据 means "synthetic data".
- **No real email:** messages go only to a local Mailpit test sink.

| File | What it shows |
|---|---|
| `01-catalogue-version-importer-cannot-approve.png` | A new catalogue version: the importing user has no review or price permission, so cannot approve it (role-based separation of duties) |
| `02-catalogue-version-approved.png` | The same version after approval by an authorized manager, with file and content hashes |
| `03-grounded-draft-preview.png` | A draft built only from approved catalogue facts. Each sentence cites its source field, row, catalogue version and hash; time-limited facts carry a human-confirmation expiry. Preview only: it cannot be sent from here |
| `04-price-question-routed-to-a-person.png` | A buyer asks for a price, so the system produces only a "a colleague will check" reply and routes the request to a person |
| `05-simulated-follow-up-sequence.png` | At most two follow-ups, at least five business days apart, sent within 09:00–17:00 in the recipient's time zone (simulated, virtual clock) |
| `06-executive-dashboard.png` | Read-only figures computed by SQL (no AI-generated numbers), each with a drill-down. Modules that are not built are shown greyed out |
| `07-dashboard-drill-down.png` | The drill-down of a figure, in the figure's own unit (one row per sent message) |
