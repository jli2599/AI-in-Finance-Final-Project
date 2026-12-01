"""Check regex IPS extraction against 8 synthetic policy-source pairs."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from app_services.policies import candidates


def run():
    folder=ROOT/'data'/'benchmarks'
    approved=json.loads((folder/'approved_policies.json').read_text())
    rows=[]
    for p in approved:
        name=p['policy_id'];text=(folder/'ips_text'/f'{name}.txt').read_text()
        rules,bad=candidates(text,f'{name}.txt')
        d={r['type']:r['value'] for r in rules}
        checks={
          'max_issuer_weight': d.get('max_issuer_weight')==p['issuer_limit_pct']/100,
          'max_sector_weight': d.get('max_sector_weight')==p['sector_limit_pct']/100,
          'min_cash': d.get('min_cash')==p['min_cash_pct']/100,
          'prohibited_issuers': d.get('prohibited_issuers')==p['prohibited_tickers']
        }
        for t,ok in checks.items():rows.append({'document':name,'field':t,'correct':ok,'extracted':d.get(t)})
    n=sum(row['correct'] for row in rows)
    summary={'documents':len(approved),'fields':len(rows),'correct_fields':n,
             'field_accuracy':round(n/len(rows),4),
             'misses':[r for r in rows if not r['correct']],
             'scope':'Eight similarly formatted synthetic IPS documents; not generalization to real policy language'}
    (ROOT/'evaluation'/'ips_results.json').write_text(json.dumps({'summary':summary,'cases':rows},indent=2))
    return summary

if __name__=='__main__':print(json.dumps(run(),indent=2))
