"""Replay 80 previously generated synthetic portfolio scenarios with the CURRENT engine.

Expected statuses come from the prior separately created labeled scenario dataset,
not from calling the engine being tested. They are nevertheless synthetic ground truth,
not expert-reviewed client cases.
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from app_services.compliance import evaluate
DATA=ROOT/'data'/'benchmarks'


def rows(path):
    with Path(path).open(newline='',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def run():
    policy_map={p['policy_id']:p for p in json.loads((DATA/'approved_policies.json').read_text())}
    manifest=rows(DATA/'portfolios'/'scenario_manifest.csv')
    holding_rows=rows(DATA/'portfolios'/'holdings.csv')
    prior=rows(DATA/'prior_labeled_findings.csv')
    labels={}
    for r in prior:
        labels.setdefault(r['snapshot_id'],r['status'])
    by_snap=defaultdict(list)
    for r in holding_rows:by_snap[r['snapshot_id']].append(r)
    mapping={'DATA_EXCEPTION':'DATA_ISSUE','FLAGGED':'FLAGGED','COMPLIANT':'COMPLIANT'}
    results=[]
    for meta in manifest:
        sid=meta['snapshot_id'];policy=policy_map[meta['policy_id']]
        items=by_snap[sid]
        cash=0.; positions=[]
        for item in items:
            if item['ticker'].upper()=='CASH':
                cash=float(item['market_value_usd']);continue
            positions.append({'ticker':item['ticker'],'issuer':item['ticker'],
                 'sector':item['sector'] or None,'quantity':float(item['market_value_usd']),
                 'price':1.,'price_date':item['as_of_date']})
        snapshot={'as_of':items[0]['as_of_date'],'cash':cash,'positions':positions,'declared_nav':1_000_000.}
        rule_list=[
          {'id':'I','type':'max_issuer_weight','value':policy['issuer_limit_pct']/100.},
          {'id':'S','type':'max_sector_weight','value':policy['sector_limit_pct']/100.},
          {'id':'C','type':'min_cash','value':policy['min_cash_pct']/100.},
          {'id':'P','type':'prohibited_issuers','value':policy['prohibited_tickers']}
        ]
        reported=evaluate(snapshot,rule_list)
        expectation=mapping[labels[sid]]
        results.append({'snapshot_id':sid,'policy_id':meta['policy_id'],'scenario':meta['scenario'],
                        'expected':expectation,'actual':reported['overall'],
                        'match':expectation==reported['overall'],
                        'issue_text':reported['data_issues']})
    matches=sum(r['match'] for r in results)
    summary={'cases':len(results),'exact_matches':matches,'accuracy':matches/len(results),
            'expected_counts':dict(Counter(x['expected'] for x in results)),
            'actual_counts':dict(Counter(x['actual'] for x in results)),
            'disagreements':[r for r in results if not r['match']],
            'scope':'80 synthetic scenarios with pre-labeled expected statuses; not independent real-client validation'}
    (ROOT/'evaluation'/'portfolio_results.json').write_text(json.dumps({'summary':summary,'cases':results},indent=2))
    return summary

if __name__=='__main__':print(json.dumps(run(),indent=2))
