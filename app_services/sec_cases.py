"""Traceable historical SEC case references and on-demand fetching for classroom use.

Curated *metadata* alerts are not substitutes for parsed SEC filing text.
"""
import csv
import hashlib
import time
from pathlib import Path

import requests

from app_services.sec import sec_headers
from app_services.store import append_event, read_json


def curated_references(data_dir):
    return read_json(Path(data_dir)/'watchlist'/'verified_sec_case_references.json', [])


def load_reference_alerts(state, data_dir, actor='Demo Analyst'):
    added = []
    known = {a.get('id') for a in state.setdefault('alerts', [])}
    for src in curated_references(data_dir):
        aid='reference_'+src['id']
        if aid in known:
            continue
        watch=next((w for w in state.get('watchlist', []) if w.get('ticker')==src['ticker']),None)
        if not watch:
            continue
        alert={'id':aid,'ticker':src['ticker'],'cik':src['cik'],'company':watch['name'],
               'headline':'Historical '+src['event_type']+' — verify company eligibility',
               'source_kind':'curated_sec_reference_NOT_PARSED','source_url':src['source_url'],
               'filing_date':src['filing_date'],'form':src['form'], 'review_status':'PENDING',
               'event_type':src['event_type'],'method':'manual_source_catalog',
               'evidence_note':src['event_description'] + ' Public filing URL; original full text has NOT been parsed by this sample loader.',
               'synthetic_source':False,'proposed_status':'NEEDS_REVIEW'}
        state['alerts'].append(alert)
        added.append(aid)
    if added:
        append_event(state,actor,'public_sec_references_loaded',{'alert_ids':added,'parsed_full_text':False})
    return added


def download_reference_files(data_dir, output_folder, contact_email):
    """On-demand original SEC HTML downloads, never required for offline demo.

    Rate limited (3 docs); requires actual contact email. No model or portfolio data leaves the machine.
    """
    if '@' not in contact_email or '.' not in contact_email.split('@')[-1]:
        raise ValueError('Provide a valid project contact email for SEC identification')
    from urllib.parse import urlparse
    folder=Path(output_folder); folder.mkdir(parents=True, exist_ok=True)
    headers=sec_headers(contact_email)
    headers.pop('Host',None)
    manifest_rows=[]; logs=[]
    for src in curated_references(data_dir):
        url=src['source_url']
        parsed=urlparse(url)
        if parsed.scheme!='https' or parsed.hostname!='www.sec.gov' or not parsed.path.startswith('/Archives/edgar/'):
            raise ValueError('SEC-only source allowlist')
        filename=f"OFFICIAL_{src['id']}.html"
        try:
            res=requests.get(url,headers=headers,timeout=30)
            res.raise_for_status()
            if len(res.content)>20_000_000:
                raise ValueError('SEC file exceeds 20MB')
            # Parseable SEC HTML saved unmodified; not a fabricated transcript.
            (folder/filename).write_bytes(res.content)
            manifest_rows.append({'filename':filename,'issuer_name':'','ticker':src['ticker'],
                                  'cik':src['cik'],'form':src['form'],'filing_date':src['filing_date'],
                                  'source_url':url,'source_type':'official_sec_download'})
            logs.append({'filename':filename,'status':'downloaded','sha256':hashlib.sha256(res.content).hexdigest()})
        except (requests.RequestException,ValueError) as exc:
            logs.append({'filename':filename,'status':'failed','error':str(exc)[:180]})
        time.sleep(.2)
    manifest_path=folder/'manifest.csv'
    existing=[]
    if manifest_path.exists():
        with manifest_path.open(newline='', encoding='utf-8-sig') as file:
            existing=list(csv.DictReader(file))
    byname={row['filename']:row for row in existing}
    byname.update({row['filename']:row for row in manifest_rows})
    with manifest_path.open('w',newline='',encoding='utf-8') as file:
        w=csv.DictWriter(file,fieldnames=['filename','issuer_name','ticker','cik','form','filing_date','source_url','source_type'])
        w.writeheader(); w.writerows(byname.values())
    return logs
