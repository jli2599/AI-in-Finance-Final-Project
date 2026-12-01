# Investment Policy Compliance & SEC Event Intelligence

A local, educational Streamlit prototype for checking **fictional** equity-and-cash portfolios against approved investment policies, extracting draft restrictions from uploaded IPS documents, and monitoring SEC filings for corporate events that may require a human eligibility review.

**Not a production compliance system, investment recommendation, or trading system.** No real customer accounts are connected. All demonstration portfolio values, mandates, prices, issuer classifications, and eligibility outcomes are fictional.

## Contents

1. [What the application does](#1-what-the-application-does)
2. [Prerequisites](#2-prerequisites)
3. [Clone and install](#3-clone-and-install)
4. [Install and verify local Ollama / Qwen3](#4-install-and-verify-local-ollama--qwen3)
5. [Launch the application](#5-launch-the-application)
6. [First-run walkthrough](#6-first-run-walkthrough)
7. [SEC filings: offline and live](#7-sec-filings-offline-and-live)
8. [Tests, evaluation, and browser checks](#8-tests-evaluation-and-browser-checks)
9. [Troubleshooting](#9-troubleshooting)
10. [Reset, update, and GitHub workflow](#10-reset-update-and-github-workflow)
11. [Architecture, files, and limitations](#11-architecture-files-and-limitations)

## 1. What the application does

| Screen | Function |
|---|---|
| **Portfolios** | Select a fictional client; view holdings, allocation, issuer/sector/cash policy results, and cash-funded **Room to add** calculations. |
| **Policies & Documents** | Upload TXT, HTML, PDF, or DOCX policies; propose draft restrictions with regex or optional local Qwen3; edit and explicitly approve a version before it becomes active. |
| **SEC Alerts & Screening** | Maintain a watchlist; load historical SEC reference links, download official SEC filings on demand, or scan a local folder; optionally use Qwen3 to extract provisional events. |
| **Review & Audit** | Examine alerts, check source evidence, record a simulated analyst decision, optionally approve a fictional issuer-classification update, and rerun compliance under the **unchanged** approved IPS. |

The rule engine is **deterministic Python**, not an LLM. Its supported restrictions include issuer and sector caps, minimum cash, prohibited issuers, business-activity exclusions, top-N issuer limits, and sector-specific issuer caps. **LLM output is only a draft/alert; it never automatically changes a policy, issuer classification, or portfolio.**

RFP processing is intentionally **out of scope**.

## 2. Prerequisites

- **Python 3.11 or 3.12 recommended**, with `python3`, `pip`, and `venv` available. Other versions have not been fully tested.
- **Git** if you will clone from GitHub.
- A modern browser (Chrome, Safari, Edge, or Firefox).
- Internet access **once** to install Python packages and download Qwen3; also needed for live SEC downloads.
- **Ollama (optional)** if you want real local LLM extraction. The app still works using regex/keyword methods without it.
- Several GB of free disk space plus enough available RAM to run Qwen3. The `qwen3:4b` download is roughly **2.5 GB**, with additional working memory required at inference time. On an 8-GB Apple Silicon Mac, close other memory-heavy apps and begin with short documents.

**Privacy:** the application is a demonstration with a local, unprotected JSON state store; do not upload confidential investment policies, client holdings, or private information. Ollama's local model runs on your machine, but the **optional SEC-download feature** sends requests to the SEC website.

## 3. Clone and install

### macOS or Linux (Terminal)

If you have GitHub SSH access configured:

```bash
git clone git@github.com:jli2599/AI-in-Finance-Final-Project.git
cd AI-in-Finance-Final-Project

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If SSH is not configured, use HTTPS instead:

```bash
git clone https://github.com/jli2599/AI-in-Finance-Final-Project.git
cd AI-in-Finance-Final-Project
```

Then run the `venv` and `pip` commands above. You must have repository access if it is private.

**Already have a clone?** Do not clone again. From inside that existing project directory, use `git status`, then `git pull --ff-only origin main` if the working tree is clean and you only want to update it. If you have uncommitted changes or a divergent branch, follow [Git troubleshooting](#git-errors-when-pulling-or-pushing) rather than overwriting changes.

### Windows (PowerShell)

```powershell
git clone https://github.com/jli2599/AI-in-Finance-Final-Project.git
cd AI-in-Finance-Final-Project
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `py -3.11` is unavailable, use `py -3 -m venv .venv` or install a supported Python release. Activation is **not required** if you instead run `./.venv/Scripts/python.exe -m ...` for subsequent commands.

**Confirm you are in the project root.** The directory must contain `app.py`, `requirements.txt`, `app_services/`, `data/`, and `SEC Filings/`:

```bash
ls
# Windows PowerShell: dir
```

When using the ZIP instead of GitHub, extract it, `cd` into the folder containing `app.py`, and perform the same virtual-environment and dependency steps.

## 4. Install and verify local Ollama / Qwen3

Ollama is a **local** inference server. The current code sends requests to `http://127.0.0.1:11434` and does **not** use Ollama Cloud or any external LLM API. The app and Ollama must be running on the **same computer**.

### A. Install Ollama

Install the official Ollama app/CLI for your platform: <https://ollama.com/download>. On macOS, open **Ollama.app** at least once. On Linux, follow the official installer instructions; on Windows use the official installer.

Verify the command is available:

```bash
ollama --version
```

### B. Download the exact model configured in the app

```bash
ollama pull qwen3:4b
ollama list
```

Confirm `qwen3:4b` appears in the model list. This downloads the model to your computer; subsequent inference is local and does not require an internet connection.

### C. Ensure Ollama is running

On **macOS or Windows**, the Ollama desktop application normally starts the service. **Do not start a second server if it is already running.** If the service is not running, start Ollama.app, or run the following in a separate terminal where supported:

```bash
ollama serve
```

The `ollama serve` terminal stays open while it is serving requests. If you see `address already in use` for port 11434, the server may *already* be running: test the API before treating it as an error.

Check that the local API responds:

```bash
curl http://127.0.0.1:11434/api/tags
```

You should receive JSON with a `models` array containing `qwen3:4b`. If not, see [Troubleshooting](#9-troubleshooting).

Optional direct model check (outside Streamlit):

```bash
ollama run qwen3:4b "Reply with the single word READY"
```

The model may take some time to load on first use. You do **not** have to leave `ollama run` open for Streamlit: the Ollama **server** must be running, not an interactive chat session.

**If you do not want an LLM:** skip this section. Compliance checks and keyword screening still work. Do not enable the optional LLM checkboxes.

## 5. Launch the application

From the repository root, with the virtual environment activated:

```bash
python -m streamlit run app.py
```

Alternatively, `streamlit run app.py` works if `streamlit` is on your shell PATH.

Open <http://localhost:8501> if your browser does not open automatically. Streamlit may choose a different port if 8501 is already occupied; use the **Local URL** printed in the terminal.

In the **sidebar**:

1. Choose **Client / account** to select a fictional portfolio.
2. Enter a **Reviewer display name** (this is for the demo audit trail; there is no authentication).
3. Check **Optional local Ollama model**: it should say `qwen3:4b`.
4. When Ollama is running, the sidebar should show **Local Ollama available**. If it does not, check `ollama list`, the local API, and the troubleshooting table. The status check is cached briefly (15 seconds).

**Keep the Streamlit terminal running** while using the app. Press `Ctrl+C` to stop it.

## 6. First-run walkthrough

### Walkthrough A — Portfolio checks (no LLM required)

1. Open **Portfolios**.
2. Choose different fictional clients in the sidebar. Compare NAV, cash weight, policy version, issuer/sector allocations, and rule statuses.
3. Review **Room to add** for a watched ticker with an approved issuer profile. This is the maximum *illustrative cash-funded* addition allowed by the current fictional restrictions; it is **not** a trade instruction.

### Walkthrough B — Upload an IPS and use Qwen3

1. Open **Policies & Documents**.
2. Upload a **TXT, HTML, PDF, or DOCX** file with readable text. For a synthetic example, use `data/ips/sample_ips_a.txt` or one of the text files under `data/benchmarks/ips_text/`.
3. Check **Use optional LLM to propose IPS rules (requires local Ollama)**. Leave it unchecked to use the regex baseline.
4. Click **Extract draft restrictions**. Inspect the proposed rule values and **source clauses**. Unsupported or unverifiable LLM proposals can be rejected; extraction does **not** activate any rule.
5. Review/edit the draft, then use the app's explicit approval workflow to activate an approved **new policy version** (simulation only).
6. Return to **Portfolios** to see the deterministic checks against the approved version.

The model receives **document text**, not portfolio holdings. It only gets a limited amount of IPS content (up to 40,000 characters in the current implementation). Long, complex, scanned, or inconsistent policies may need manual review.

### Walkthrough C — SEC alert to approval to compliance recheck

The quickest **offline** demonstration uses historic SEC **references**; it does **not** parse real filing text unless you separately download and scan a filing.

1. In the sidebar, select **Fictional Client D — GE Spin-off Demo**. Its seeded classification intentionally triggers a fictional policy restriction.
2. In **SEC Alerts & Screening**, click **Load three documented SEC event references (offline)**. These are curated links and event descriptions, not downloaded filings.
3. For actual text analysis, use the next section to **download original SEC HTML** into `SEC Filings/`, or copy a filing there manually.
4. Enable **Run optional local Ollama extraction during folder scan**, then click **Scan SEC Filings folder**. Inspect the file scan results and any provisional alerts.
5. Open **Review & Audit**, inspect the GE alert, and open/verify the original SEC evidence yourself. For the *fictional demonstration only*, select `APPROVE_ISSUER_CLASSIFICATION`, choose sector `Industrials` and activity `aerospace`, acknowledge verification, enter a rationale, and submit the approval action.
6. Return to **Portfolios**: Client D can move from **FLAGGED** to **COMPLIANT** under its fictional mandate. **The approved IPS is unchanged**; only the demo issuer classification was approved by a simulated reviewer.
7. Check **Review & Audit** for the before/after outcome and audit entry.

> The real corporate event is **not** evidence of a real GE policy violation. Every company-eligibility conclusion in this walkthrough is hypothetical.

For a deterministic replay that doesn't edit the saved app state:

```bash
python demo_workflow.py
```

This writes `evaluation/demo_workflow_results.json`.

## 7. SEC filings: offline and live

### Option 1 — Offline demo without internet

Click **Load three documented SEC event references (offline)** in **SEC Alerts & Screening**. These are historical source links to GE/GE Vernova, 3M/Solventum, and Kellanova/WK Kellogg. **No official filing body is downloaded by this button.**

The bundled `SEC Filings/DEMO_GE_EVENT.txt` is **synthetic training text**, not an official SEC filing. It can be scanned to exercise the detection path without internet. Depending on saved state, enable **Rescan previously processed files** to process it again.

### Option 2 — Download three authentic historical SEC HTML filings

1. You need internet access and a genuine contact email for SEC fair-access identification.
2. In **SEC Alerts & Screening**, expand **Download original SEC HTML filings into local inbox (internet required)**.
3. Supply **Contact email for SEC User-Agent** and click **Download the three SEC documents**.
4. Review the per-file success/failure table. Successful downloads appear in `SEC Filings/` as `OFFICIAL_*.html` and are mapped in `SEC Filings/manifest.csv`.
5. Select the Ollama extraction checkbox if desired; click **Scan SEC Filings folder**.
6. Verify all event facts against the actual filing. The keyword baseline can generate false positives; model outputs are provisional too.

The app may receive SEC `403`, `429`, timeouts, or a broken source link. See troubleshooting. Official filing URLs are cataloged in `data/watchlist/verified_sec_case_references.json`.

### Option 3 — Add your own filing locally

1. Put a **`.txt`, `.html`, `.htm`, `.pdf`, or `.docx`** filing in `SEC Filings/` (**maximum 20 MB each**).
2. Add the company to the in-app watchlist if needed.
3. For reliable matching, add a corresponding row to `SEC Filings/manifest.csv` using these columns:

   ```text
   filename,issuer_name,ticker,cik,form,filing_date,source_url,source_type
   ```

   The `filename` must exactly match the file's relative name; `cik` should be digits. Populate a genuine SEC `source_url` if available. The manifest is metadata **not proof of authenticity**.
4. Click **Scan SEC Filings folder**. If a file has already been processed, enable **Rescan previously processed files**.

Image-only or scanned PDFs require OCR **not included** in the current application. Files with no readable text are rejected. Very long filings are excerpted before being sent to Qwen3, so the model may miss an event outside the selected passages.

### Option 4 — Recent filings from SEC EDGAR

Expand **Optional: retrieve recent live filings from SEC EDGAR** in **SEC Alerts & Screening**, choose a watchlisted issuer with a valid SEC **CIK**, enter a real contact email, choose the filing count, and click **Fetch and screen recent SEC filings**. Enable the local Ollama checkbox there if desired. This needs internet access and may be limited by SEC availability. Only a provisional analyst task is generated; no automated eligibility change occurs.

## 8. Tests, evaluation, and browser checks

In the project root, with the environment active:

```bash
python -m unittest discover -s tests -v
python evaluation/evaluate_portfolios.py
python evaluation/evaluate_ips.py
python evaluation/run_evaluation.py
python demo_workflow.py
```

To run the local **real-Qwen3** extraction benchmark (not a mock; model must be running):

```bash
python evaluation/run_evaluation.py --ollama --model qwen3:4b
```

This tests labeled short filing-text cases; it is **not** a benchmark of complete real-world SEC filings. Results are saved in `evaluation/` and should not be presented as general production accuracy.

A convenience checker (macOS/Linux):

```bash
bash scripts/local_check.sh
```

It checks syntax, unit tests, synthetic benchmarks, and installed app dependencies.

### Optional browser smoke test

In **Terminal A**, leave Streamlit running:

```bash
python -m streamlit run app.py
```

In **Terminal B**, activate the same virtual environment, then:

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/browser_smoke_test.py --url http://localhost:8501
```

The script writes `browser_smoke_results.json` and screenshots in `browser_smoke_screenshots/`. It checks **initial rendering and navigation across four tabs**, not every button or end-to-end interaction. If Streamlit uses a different port, change `--url` accordingly.

## 9. Troubleshooting

| Symptom / error | Likely cause | What to do |
|---|---|---|
| `python3: command not found`, `py` missing | Python not installed/in PATH | Install Python 3.11/3.12; verify `python3 --version` (macOS/Linux) or `py --version` (Windows). |
| `No module named streamlit`, `altair`, `fitz`, or `docx` | Dependencies installed in wrong environment or missing | Activate `.venv`; run `python -m pip install -r requirements.txt`. `fitz` comes from **PyMuPDF**. |
| `streamlit: command not found` | Shell PATH/environment issue | Use `python -m streamlit run app.py` with `.venv` activated. |
| `File does not exist: app.py` | Wrong working directory | `cd` to folder containing `app.py`, `requirements.txt` and `data/`. |
| macOS `zsh: command not found: ollama` | Ollama missing or app/CLI not available to shell | Install/open Ollama from its official site, restart Terminal, try `ollama --version`. |
| `Ollama not running` in sidebar, `Connection refused`, `Failed to establish a new connection` | Ollama service isn't reachable on **the same machine** | Open Ollama.app or run `ollama serve` in another terminal; check `curl http://127.0.0.1:11434/api/tags`. |
| `address already in use` on port **11434** | Ollama is already running or another process owns the port | Try the API `/api/tags` first. If it returns Ollama models, **do not start another `ollama serve`**. Otherwise identify the process using that port. |
| Sidebar says selected model not detected / API says `model not found` | `qwen3:4b` not downloaded or model name differs | `ollama pull qwen3:4b`, then `ollama list`. Keep the sidebar model field exactly `qwen3:4b`. |
| Qwen3 first run is very slow, uses high memory, or times out | First model load, insufficient free memory, or long document | Close memory-heavy apps; use short text files; retry. The local calls have ~140–150 second limits. A larger model is **not** necessary. |
| LLM returns malformed JSON, `Expected a JSON object`, or rejected rules | Model output doesn't match required JSON or quote fails source verification | Retry with a short, clear text example; inspect rejected clauses; use regex baseline if needed. **Do not bypass quote validation or auto-approve the output.** |
| SEC folder reports `SKIPPED_ALREADY_SCANNED` | Same file content was processed previously | Check **Rescan previously processed files** and scan again. |
| SEC file reports `UNMATCHED_DOCUMENT` / `UNMATCHED_MANIFEST` / `AMBIGUOUS_*` | No unique issuer match | Add/verify the company in watchlist; check `manifest.csv` filename, CIK and ticker; do not use short tickers as the sole basis for free-text matching. |
| PDF says `no selectable text` | Scanned/image-only PDF | Use a text/HTML filing or run OCR separately, then save a searchable PDF/TXT. This app has no OCR. |
| `SEC retrieval unavailable`, HTTP `403` or `429`, download timeout | SEC access restrictions, rate limits, network issues, bad contact email or broken link | Use a truthful SEC User-Agent email, reduce request frequency, try later, and verify the official URL manually. For offline demos use the source catalog or bundled synthetic example. |
| New policy isn't affecting compliance | Draft saved but not approved, or a different client selected | Use the explicit **Approve new version** action; verify the client and policy version. Draft extraction alone never changes active rules. |
| New SEC event didn't automatically change eligibility | This is **intentional** | An analyst must verify evidence and explicitly approve any fictional reference-data update in **Review & Audit**. |
| Port `8501` in use, blank browser, or inaccessible page | Another Streamlit instance or incorrect port | Read the **Local URL** from the Streamlit terminal; try `python -m streamlit run app.py --server.port 8502`. Ensure terminal remains open. |
| Browser smoke test: `No module named playwright` or browser executable missing | Playwright browser not installed | `python -m pip install playwright && python -m playwright install chromium`; run again. |
| Windows PowerShell refuses `.venv` activation | Execution policy restriction | Use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` *only in that PowerShell session* if permitted, or avoid activation and run `.\.venv\Scripts\python.exe -m streamlit run app.py`. |
| App shows old alerts or approvals | `data/app_state.json` persists prior session | Back up that file if needed; use the reset procedure below. |

### Diagnostics to share when reporting a bug

Capture the **full terminal traceback**, the affected tab and action, your OS/Python version (`python --version`), `ollama list` (if using an LLM), and `browser_smoke_results.json` if relevant. **Do not paste confidential document text, credentials, or account data.**

### Git errors when pulling or pushing

- **`Permission denied (publickey)`**: the SSH key/account is not configured or doesn't have repository access. Use the HTTPS clone URL, or configure SSH access on GitHub.
- **`git push` rejected (`fetch first` / non-fast-forward)**: somebody pushed commits your local branch doesn't contain. From a **clean, committed working tree**, run:

  ```bash
  git fetch origin
  git pull --rebase origin main
  git push origin main
  ```

  If there is a conflict, inspect `git status`, resolve each file carefully, run `git add <resolved-file>` and `git rebase --continue`; use `git rebase --abort` if you need to return to the previous state. **Do not use `git push --force` on a shared branch.**
- **`refusing to merge unrelated histories`**: the local repository may have been separately initialized (`git init`) instead of cloned. Back up your files, **clone the existing GitHub repository into a fresh directory**, copy only the intended project files into it (never copy the old `.git` directory or `.venv`), commit, then push. Do not force-push.
- **Local changes block a pull**: commit them or intentionally stash them first; avoid `git reset --hard` unless you explicitly intend to discard local work.

## 10. Reset, update, and GitHub workflow

### Reset demo state (destructive)

The app saves local demo policy changes, audit records, processed-file hashes, watchlist changes and alerts in **`data/app_state.json`**. To return to the seeded demo, **stop Streamlit** and delete that file. This loses local demonstration changes.

macOS/Linux:

```bash
cp data/app_state.json data/app_state.backup.json  # if the file exists and you want a backup
rm data/app_state.json
python -m streamlit run app.py
```

Windows PowerShell:

```powershell
Copy-Item data\app_state.json data\app_state.backup.json  # optional backup
Remove-Item data\app_state.json
python -m streamlit run app.py
```

To run an already-scanned file again **without deleting state**, use **Rescan previously processed files** instead.

### Pull updates as a collaborator

If you have **no local changes**:

```bash
git status
git pull --ff-only origin main
python -m pip install -r requirements.txt
```

If you are preparing to push an edited README (or code), first commit your changes, fetch/rebase as explained above, then push. Do not commit `.venv/`, `data/app_state.json`, or downloaded SEC inbox files; `.gitignore` excludes them.

## 11. Architecture, files, and limitations

```text
IPS / guidelines ──> Regex or local Ollama Qwen3 ──> DRAFT RULES ──> HUMAN APPROVAL
                                                                |
                                                                v
Fictional holdings + issuer reference data ──> PYTHON COMPLIANCE ENGINE ──> Dashboard
                                                                ^
SEC filings ──> Keyword or local Ollama event extraction ──> REVIEW ALERT
                                                                |
                                                                v
                                              Human source check + classification approval
                                              (only then update fictional issuer profile)

Every change/review is recorded in the local demonstration audit log.
```

| Path | Purpose |
|---|---|
| `app.py` | Four-tab Streamlit UI and workflow controls |
| `requirements.txt` | Python runtime dependencies |
| `app_services/llm.py` | Local Qwen3 IPS draft extraction and quote validation |
| `app_services/sec.py` | SEC retrieval, keyword screening, local Ollama event extraction |
| `app_services/sec_local.py` | Local folder scan, watchlist matching, manifest handling |
| `app_services/sec_cases.py` | Curated historical SEC references and official-file downloads |
| `app_services/policies.py` | IPS text parsing and rule validation |
| `app_services/compliance.py` | Deterministic portfolio rule engine |
| `app_services/impact.py` | SEC-to-portfolio impact review and cash-funded buying-room calculation |
| `app_services/store.py` | Local JSON demo persistence and audit events |
| `data/app_seed.json` | Seed fictional portfolios/IPS/classifications |
| `data/app_state.json` | Generated local state (ignored by Git; resettable) |
| `SEC Filings/` | Folder for local SEC documents, metadata, synthetic demo document |
| `data/watchlist/verified_sec_case_references.json` | Curated SEC source links |
| `tests/`, `evaluation/` | Unit/integration tests, synthetic benchmarks, benchmark outputs |
| `scripts/local_check.sh` | Syntax, unit test, and dependency checks |
| `scripts/browser_smoke_test.py` | Optional browser rendering/tab navigation test |

**Important limitations:**

- No account login, role enforcement, secure multi-user database, customer-data segregation, tamper-evident audit storage, or live brokerage connections.
- LLM output may be incomplete or incorrect, even with a matching quote. Event **type and meaning** still require human verification; a verbatim quote alone does not prove the model interpreted it correctly.
- IPS and SEC extraction are prototypes, not regulatory interpretation. No OCR for scanned-image PDFs. Qwen3 can time out or miss clauses/events, particularly in long documents.
- SEC downloader uses official public URLs and a user-supplied SEC User-Agent contact email; successful internet downloads have not been established by the packaged synthetic tests.
- The calculated maximum purchase is a simplified cash-funded feasibility bound using fictional fixed prices and hard constraints. It excludes market impact, fees, slippage, leverage, derivatives, and future performance.
- This README describes the **packaged version** of the code. If GitHub has an older or different commit, ensure you commit/push this version before asking collaborators to follow these steps.

**Official references:** [Ollama downloads](https://ollama.com/download) · [Ollama model catalog](https://ollama.com/library/qwen3) · [Ollama API documentation](https://docs.ollama.com/api) · [SEC EDGAR](https://www.sec.gov/edgar/search/) · [GitHub non-fast-forward troubleshooting](https://docs.github.com/en/get-started/using-git/dealing-with-non-fast-forward-errors)
