"""Fully offline end-to-end demonstration using a REAL SEC reference + FICTIONAL mandate.

Run: python demo_workflow.py
It uses an in-memory copy of the seed: does not change persistent UI state.
"""
import copy
import json
from pathlib import Path

from app_services.store import DATA, read_json
from app_services.sec_cases import load_reference_alerts
from app_services.impact import client_report, approve_issuer_classification, max_cash_funded_purchase, with_approved_classifications


def run():
    state = copy.deepcopy(read_json(DATA/'app_seed.json'))
    demo=next(c for c in state['clients'] if c['id']=='client_d')
    rules=state['policies'][demo['policy_id']]['rules']
    before=client_report(state,demo,DATA)
    ids=load_reference_alerts(state,DATA,actor='Demo Researcher')
    assert 'reference_ge_2024' in ids
    unchanged=client_report(state,demo,DATA)
    review=approve_issuer_classification(state,'reference_ge_2024','GE','Industrials',['aerospace'],
        'Simulated Compliance Reviewer',
        'Hypothetical reviewer verified the April 2024 GE Vernova separation using official SEC filing and approved a fictional change to issuer activity classification.',
        True,DATA)
    after=client_report(state,demo,DATA)
    snap=with_approved_classifications(read_json(DATA/'portfolios'/demo['portfolio']),state['issuer_profiles'])
    room=max_cash_funded_purchase(snap,rules,'GE','GE','Industrials',['aerospace'])
    result={'source_filing':'https://www.sec.gov/Archives/edgar/data/40545/000004054524000088/ge-20240402.htm',
       'source_kind':'public SEC filing reference, not automatically parsed in this offline demo',
       'rules_kind':'fictional educational investment mandate',
       'initial':before['overall'], 'after_loading_filing_only':unchanged['overall'],
       'after_simulated_reviewer_classification':after['overall'],
       'policy_version_before_and_after':state['policies'][demo['policy_id']]['version'],
       'classification_review_record':{'decision':review['decision'],'before':review['before']['client_d'],
                                        'after':review['after']['client_d']},
       'cash_funded_room_to_add_GE_USD':room['max_purchase_usd'],
       'does_not_claim_real_GE_compliance_breach':True}
    return result

if __name__=='__main__':
    result=run()
    output=Path('evaluation/demo_workflow_results.json')
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
