# Browser testing status

Last checked: 2026-11-30.

- Source inspected: `Investment_Compliance_SEC_Final_Implementation.zip`.
- Executed in an isolated Linux environment: 41/41 Python unit tests passed; Python syntax compilation passed.
- Synthetic evaluation: 80/80 portfolio outcomes; 32/32 fields from eight similarly formatted IPS examples; SEC keyword baseline precision and recall 66.7% on 30 constructed snippets.
- `demo_workflow.py` completed: fictional GE breach remained flagged before review and was marked compliant after a simulated classification approval.
- Actual Streamlit browser test: **not performed**. The isolated environment does not have `streamlit` or `altair`, and external package installation failed due to unavailable network access. It cannot access the user's Mac.
- The included optional `scripts/browser_smoke_test.py` can capture screenshots, tab navigation, page JS errors and Streamlit exceptions when run on a machine where Streamlit and Playwright are installed.
- Live SEC network downloads and live Ollama inference were not tested.

## Mac steps

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash scripts/local_check.sh
streamlit run app.py
```

In another terminal with the virtualenv active:

```bash
pip install playwright
python -m playwright install chromium
python scripts/browser_smoke_test.py --url http://localhost:8501
```

Afterward, inspect `browser_smoke_results.json` and screenshots. A passing smoke test verifies initial page rendering and tab navigation, not every interactive workflow.
