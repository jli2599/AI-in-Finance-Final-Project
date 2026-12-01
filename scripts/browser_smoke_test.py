"""Non-destructive Streamlit browser smoke test.

Install separately: pip install playwright; python -m playwright install chromium
Run app separately: streamlit run app.py
Then: python scripts/browser_smoke_test.py --url http://localhost:8501
This script checks rendering and tab navigation; it does not approve policies or alter data.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://localhost:8501')
    parser.add_argument('--out', default='browser_smoke_results.json')
    parser.add_argument('--screenshot-dir', default='browser_smoke_screenshots')
    args = parser.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('Playwright is not installed: pip install playwright && python -m playwright install chromium')
        return 2

    screenshot_dir = Path(args.screenshot_dir)
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    tab_names = ['Portfolios', 'Policies & Documents', 'SEC Alerts & Screening', 'Review & Audit']
    report = {'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'url': args.url,
              'tab_checks': [], 'javascript_errors': [], 'streamlit_errors': [], 'status': 'NOT_RUN'}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={'width': 1440, 'height': 1100}, device_scale_factor=1)
            page.on('pageerror', lambda exception: report['javascript_errors'].append(str(exception)))
            try:
                page.goto(args.url, wait_until='domcontentloaded', timeout=30000)
                page.get_by_text('Investment Compliance & SEC Intelligence', exact=True).first.wait_for(timeout=30000)
                page.wait_for_timeout(1800)
                for index, name in enumerate(tab_names):
                    entry = {'tab': name, 'rendered': False, 'error': None}
                    try:
                        tab = page.get_by_role('tab', name=name, exact=True)
                        tab.click(timeout=10000)
                        page.wait_for_timeout(800)
                        exception_cards = page.locator('[data-testid="stException"]')
                        if exception_cards.count():
                            entry['error'] = exception_cards.all_text_contents()
                            report['streamlit_errors'].extend(entry['error'])
                        else:
                            entry['rendered'] = True
                        page.screenshot(path=str(screenshot_dir / f'{index+1}_{name.split()[0].lower()}.png'), full_page=True)
                    except Exception as exc:
                        entry['error'] = str(exc)
                    report['tab_checks'].append(entry)
                report['status'] = ('PASS' if all(x['rendered'] for x in report['tab_checks'])
                                    and not report['javascript_errors'] and not report['streamlit_errors']
                                    else 'FAIL')
            finally:
                browser.close()
    except Exception as exc:
        report['status'] = 'FAIL'
        report['startup_error'] = str(exc)
    Path(args.out).write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
