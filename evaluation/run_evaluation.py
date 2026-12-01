"""Reproducible metrics on a *small constructed test set*.

Not evidence of accuracy on unseen SEC filings. Optional actual Ollama comparison runs
only when the model is installed and --ollama is passed explicitly.
"""
import argparse
import json
import time
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from app_services.sec import screen_document, local_ollama_extract

ROOT=Path(__file__).resolve().parent


def metrics(predictions):
    tp=fp=fn=tn=0
    type_tp=type_fp=type_fn=0
    for p in predictions:
        expected=set(p['expected_types'])
        found=set(p['detected_types'])
        if expected and found: tp+=1
        elif not expected and found: fp+=1
        elif expected and not found: fn+=1
        else: tn+=1
        type_tp += len(expected & found)
        type_fp += len(found - expected)
        type_fn += len(expected - found)
    div=lambda a,b: round(a/b,4) if b else 0
    precision=div(tp,tp+fp)
    recall=div(tp,tp+fn)
    return {'n':len(predictions),'tp':tp,'fp':fp,'fn':fn,'tn':tn,
            'event_precision':precision,'event_recall':recall,
            'event_f1':round(2*precision*recall/(precision+recall),4) if precision+recall else 0,
            'type_precision':div(type_tp,type_tp+type_fp),
            'type_recall':div(type_tp,type_tp+type_fn)}


def run(use_ollama=False, model='qwen3:4b'):
    cases=[json.loads(line) for line in (ROOT/'labeled_event_cases.jsonl').read_text().splitlines() if line.strip()]
    evaluated=[]
    started=time.perf_counter()
    for case in cases:
        entry={'url':case['source_url'] or 'synthetic://test','form':'8-K','filing_date':'','cik':'0000000000'}
        hit=screen_document(case['text'],entry)
        out={'id':case['id'],'source_kind':case['source_kind'],'expected_types':case['expected_types'],
             'detected_types':sorted({e['type'] for e in hit['events']})}
        evaluated.append(out)
    result={'baseline_keyword':metrics(evaluated), 'keyword_elapsed_seconds':round(time.perf_counter()-started,3),
            'examples':evaluated,'assumptions':'Constructed 30-case set; three short SEC excerpts, 27 synthetic. Not held-out real filings.'}
    if use_ollama:
        llm_predictions=[]
        errors=[]
        started=time.perf_counter()
        for case in cases:
            entry={'url':case['source_url'] or 'synthetic://test','form':'8-K','filing_date':'','cik':'0000000000'}
            try:
                response=local_ollama_extract(case['text'],entry,model=model)
                verified=[e for e in response['events'] if e.get('evidence_verified')]
                detected={str(e.get('type')) for e in verified}
            except Exception as exc:
                errors.append({'id':case['id'],'error':str(exc)[:150]});detected=set()
            llm_predictions.append({'id':case['id'],'expected_types':case['expected_types'],
                                    'detected_types':sorted(detected)})
        result['llm']={'model':model,'metrics':metrics(llm_predictions), 'errors':errors,
                       'elapsed_seconds':round(time.perf_counter()-started,3)}
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--ollama',action='store_true',help='Call installed local model; slow')
    parser.add_argument('--model',default='qwen3:4b')
    args=parser.parse_args()
    result=run(args.ollama,args.model)
    (ROOT/'results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='examples'},indent=2))
