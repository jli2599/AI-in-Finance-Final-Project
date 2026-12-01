# Investment Policy Compliance & SEC Event Intelligence — Final Prototype

**Educational prototype** for an institutional asset manager. It checks fictional equity-and-cash accounts against approved investment restrictions and monitors actual SEC filing references or locally supplied filing documents for corporate events that may affect issuer eligibility. It is **not** a compliance certification or investment/trading system.

## Project scope

- Four client-facing sections: **Portfolios**, **Policies & Documents**, **SEC Alerts & Screening**, **Review & Audit**.
- Approved policy checks: issuer concentration, sector concentration, minimum cash, prohibited issuers, excluded business activities, largest N issuers combined, and sector-specific issuer caps.
- Upload IPS TXT/HTML/PDF/DOCX, use regex baseline or optional localhost LLM for candidate rules, edit rules, and approve versioned changes.
- SEC monitor: local `SEC Filings/` inbox, company watchlist, official EDGAR links, optional on-demand download of three historical public 8-K documents, optional localhost LLM event extraction, provisional alerts, analyst review.
- **New:** connect alerts to potentially affected fictional portfolios, require human approval for business-classification changes, rerun the unchanged deterministic rule engine, and compute a cash-funded **maximum room to add** a security under all active limits.
- No RFP automation, no autonomous trading, no real customer account connections.

## Start the UI

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

All features except optional LLM calls work **without Ollama or external LLM APIs**. The SEC source download needs an internet connection and a truthful contact email for the SEC User-Agent. The local scanner never needs an internet connection.

If you wish to use a local model, install Ollama and pull a supported model:

```bash
ollama pull qwen3:4b
# start the Ollama service if not already running
```

Enable **Use optional LLM...** in the relevant tab. Without a running model, the SEC parser uses its visible **keyword baseline**. IPS uploads default to the regex baseline. **No live LLM model was available in the build environment; integration is mocked/tested but no live model accuracy is claimed.** Model prompts send documents but **not portfolio allocations** to localhost. Source documents themselves may contain confidential content; do not put confidential files in this demo.

## Demonstrate the new end-to-end workflow

1. Select **Fictional Client D — GE Spin-off Demo** on the sidebar. Initially, it is **FLAGGED** under a fictional exclusion of companies classified as active in power generation. The seeded issuer classification is intentionally stale and synthetic.
2. On **SEC Alerts & Screening**, click **Load three documented SEC event references (offline)**. This does **not** read the SEC documents; it only populates source links and historical event descriptions for a no-network demonstration.
3. For actual source processing, click **Download the three SEC documents** (internet + SEC User-Agent contact email required), then **Scan SEC Filings folder**. Or manually download the linked filing HTML files from the SEC site to `SEC Filings/` and update `manifest.csv`.
4. In **Review & Audit**, open the GE case. Open and read the linked SEC filing. Choose `APPROVE_ISSUER_CLASSIFICATION`, sector `Industrials`, activity `aerospace`, confirm source verification, and enter your rationale. This is a simulated authorization; the classification decision is **hypothetical**, not a statement about real GE compliance.
5. The client moves from **FLAGGED** to **COMPLIANT** solely under that fictional mandate. Its investment policy is **unchanged**. The review action and before/after outcomes are in the audit log.
6. Under **Portfolios**, examine **Room to add**. The demo computes up to **$500,000** of additional GE exposure under the fictional cash-funded assumptions and hard limits. This is not a recommendation to invest or a trade.

Equivalent no-UI replay:

```bash
python demo_workflow.py
```

This produces `evaluation/demo_workflow_results.json` and does not modify `data/app_state.json`.

## SEC sources and provenance

`data/watchlist/verified_sec_case_references.json` lists three **real public SEC filing URLs** and manually curated event descriptions:

- GE / GE Vernova, April 2, 2024 — `https://www.sec.gov/Archives/edgar/data/40545/000004054524000088/ge-20240402.htm`
- 3M / Solventum, April 1, 2024 — `https://www.sec.gov/Archives/edgar/data/66740/000006674024000044/mmm-20240401.htm`
- Kellanova / WK Kellogg, October 2, 2023 — `https://www.sec.gov/Archives/edgar/data/55067/000119312523249062/d517693d8k.htm`

The full HTML filings are **not bundled** because SEC content could not be downloaded from the execution environment. Use the app's authenticated User-Agent download function on a machine with internet access. The bundled `DEMO_GE_EVENT.txt` is a clearly labeled **synthetic** test, not an official filing. A scanned PDF without selectable text requires an additional OCR pipeline not included here.

The portfolio holdings, share prices, IPS restrictions, classifications, and prospectively approved company eligibility are **entirely fictional**, even when using actual public company tickers. SEC filings supply facts about corporate events, not proof of an actual client violation or eligibility change.

## Run evaluation and tests

```bash
python -m unittest discover -s tests -v
python evaluation/run_evaluation.py
python evaluation/evaluate_ips.py
python evaluation/evaluate_portfolios.py
# OPTIONAL: run a locally installed model on the constructed cases
python evaluation/run_evaluation.py --ollama --model qwen3:4b
```

`evaluation/ips_results.json` and `evaluation/portfolio_results.json` contain the additional synthetic-policy and snapshot benchmarks.

`evaluation/results.json` contains measurements for 30 labeled short filing-text cases: **3 short excerpts from actual SEC filings**, plus **27 constructed synthetic cases**, including negatives and an adversarial instruction. The keyword baseline's measured event precision and recall are each **66.7%** on this small constructed dataset. This is **not** a production generalization estimate or a benchmark using 30 complete real 8-Ks. The script records real model metrics only if Ollama is actually running and that evaluation is invoked.

Deterministic unit and integration tests cover accounting rules, limit boundaries, synthetic/source approval separation, the SEC alert-review-governance chain, cash-funded room to add, malformed/unsupported local-model outputs, missing classifications, and no external LLM endpoints.

## Scope and safety boundaries

- **Human review is simulated**, not role-based authentication; reviewer names are typed into the UI.
- The JSON store does not provide database locking, secure tenant isolation, encrypted storage, tamper-evident logs, or integrated identity provider. No confidential documents or genuine client portfolios should be used.
- The system does not automatically treat a filing keyword match as a completed corporate action. Even an exact supported quote is only provisional evidence until independently reviewed.
- An SEC corporate event **never** changes the IPS. A validated reviewer may change fictional issuer reference data, after which the *unchanged* approved IPS is rechecked.
- Calculated purchase capacity assumes no margin, derivatives, shorting, price movement, market impact, transaction costs or external flows. It is a mathematical feasibility bound, not an investment recommendation.
- Public filing source links can be unavailable due to SEC request limits. The app surfaces source retrieval errors rather than pretending it downloaded a document.

## Files of interest

| Path | Purpose |
|---|---|
| `app.py` | Streamlit four-tab UI |
| `app_services/compliance.py` | Pure deterministic rule engine |
| `app_services/impact.py` | SEC-to-portfolio mapping, approval, room-to-add calculations |
| `app_services/llm.py` | Optional local IPS rule extraction with source validation |
| `app_services/sec.py` | SEC discovery, keyword detection and optional local LLM extraction |
| `app_services/sec_local.py` | Local SEC inbox/watchlist monitoring |
| `app_services/sec_cases.py` | SEC source catalog, offline reference-loader, on-demand official downloads |
| `data/app_seed.json` | Seeded demo clients/mandates/classification data |
| `evaluation/` | Labeled cases, metrics, demo run results |
| `tests/` | Reproducible automated tests |

**Reset the demonstration:** Stop Streamlit, delete `data/app_state.json`, and restart. The app will reinitialize from `data/app_seed.json`. This deletes local demo reviews and changes, so export them first if needed.
