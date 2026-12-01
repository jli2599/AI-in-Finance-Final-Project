#!/usr/bin/env bash
# Run from anywhere inside a local clone; does not alter approved policies.
set -euo pipefail
cd "$(dirname "$0")/.."
echo '--- Python syntax ---'
python3 -m compileall -q app.py app_services ips_monitor tests

echo '--- Unit tests ---'
python3 -m unittest discover -s tests -v

echo '--- Synthetic scenario evaluations ---'
python3 evaluation/evaluate_portfolios.py
python3 evaluation/evaluate_ips.py
python3 evaluation/run_evaluation.py

echo '--- Startup dependencies ---'
python3 - <<'PY'
import importlib.util
missing = [m for m in ('streamlit', 'altair', 'pandas', 'requests', 'fitz', 'docx', 'bs4')
           if not importlib.util.find_spec(m)]
if missing:
    raise SystemExit('Missing dependencies: ' + ', '.join(missing) + '\nRun: pip install -r requirements.txt')
print('All required imports are present.')
PY

echo '--- Browser test instructions ---'
echo 'Terminal A: streamlit run app.py'
echo 'Terminal B: pip install playwright && python -m playwright install chromium'
echo 'Then: python scripts/browser_smoke_test.py --url http://localhost:8501'
