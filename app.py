"""Investment Compliance & SEC Intelligence — educational, local Streamlit MVP."""
import json
from datetime import datetime, timezone
from pathlib import Path

import altair as alt
import pandas as pd
import requests
import streamlit as st

from app_services.store import DATA, load_state, save_state, append_event, read_json
from app_services.policies import document_text, candidates, validate_rule
from app_services.compliance import evaluate
from app_services.sec import recent_filings, download_filing, screen_document, local_ollama_extract
from app_services.sec_local import INBOX, scan_local_filings, normalize_cik
from app_services.llm import extract_ips_drafts
from app_services.impact import (client_report, with_approved_classifications, max_cash_funded_purchase,
                                 explain_alert, approve_issuer_classification)
from app_services.sec_cases import load_reference_alerts, download_reference_files

st.set_page_config(page_title='Investment Compliance Console', page_icon='📊', layout='wide')
st.title('Investment Compliance & SEC Intelligence')
st.caption('Educational local prototype · Fictional accounts and mandates · No autonomous trading or policy changes')

state = load_state()
state.setdefault('watchlist', read_json(DATA / 'app_seed.json', {}).get('watchlist', []))
state.setdefault('processed_local_documents', {})
state.setdefault('local_checks', [])
clients = {c['name']: c for c in state['clients']}

@st.cache_data(ttl=15)
def ollama_status():
    try:
        response = requests.get('http://127.0.0.1:11434/api/tags', timeout=0.7)
        response.raise_for_status()
        return [m.get('name','') for m in response.json().get('models', [])]
    except Exception:
        return None

with st.sidebar:
    st.header('Demo session')
    selected_name = st.selectbox('Client / account', list(clients))
    client = clients[selected_name]
    actor = st.text_input('Reviewer display name', 'Demo Compliance Analyst')
    st.caption('No login/role enforcement. Do not upload confidential records.')
    st.markdown('**Document-analysis mode**')
    model = st.text_input('Optional local Ollama model', 'qwen3:4b')
    available = ollama_status()
    if available is None:
        st.warning('Ollama not running. Keyword screening still works without an LLM.')
    elif any(model == m or model.split(':')[0] == m.split(':')[0] for m in available):
        st.success(f'Local Ollama available: {model}')
    else:
        st.info('Ollama running, but selected model not detected. Pull the model before enabling LLM extraction.')
    st.caption('Policy upload always uses a regex baseline in this MVP. SEC extraction optionally calls localhost only; it never sends portfolio allocations to an API.')

policy = state['policies'][client['policy_id']]
snapshot = read_json(DATA / 'portfolios' / client['portfolio'])
snapshot = with_approved_classifications(snapshot, state.get('issuer_profiles', {}))
report = evaluate(snapshot, policy['rules'])


def pretty(value):
    return json.dumps(value, indent=2, ensure_ascii=False) if isinstance(value, (list,dict)) else str(value)


def policy_draft(rules, source_name, source_text=''):
    item = {'id': f'D{len(state["drafts"])+1}', 'client_id': client['id'],
            'source_name': source_name, 'source_text': source_text,
            'rules': rules, 'created_by': actor, 'status': 'DRAFT'}
    state['drafts'].append(item)
    append_event(state, actor, 'draft_created', {'client': client['id'], 'draft': item['id']})
    save_state(state)


tabs = st.tabs(['Portfolios', 'Policies & Documents', 'SEC Alerts & Screening', 'Review & Audit'])

with tabs[0]:
    st.subheader(f'{selected_name} — portfolio')
    st.caption(f'Historical demonstration snapshot: {snapshot["as_of"]}. Holdings, prices and client mandate are fictional.')
    m1, m2, m3, m4 = st.columns(4)
    m1.metric('Illustrative NAV', f'${report["nav"]:,.0f}')
    m2.metric('Cash weight', f'{report["cash_weight"]:.1%}' if report['cash_weight'] is not None else 'Unknown')
    m3.metric('Approved policy version', str(policy['version']))
    m4.metric('Overall check', report['overall'])

    positions = []
    for p in snapshot['positions']:
        mv = (p.get('quantity') or 0) * (p.get('price') or 0)
        positions.append({'Ticker':p.get('ticker'), 'Issuer':p.get('issuer'), 'Sector':p.get('sector'),
                          'Value (USD)':mv, 'Weight':mv / report['nav'] if report['nav'] else 0,
                          'Price date':p.get('price_date')})
    if positions:
        st.dataframe(pd.DataFrame(positions).style.format({'Value (USD)':'${:,.0f}', 'Weight':'{:.2%}'}), use_container_width=True)
        st.markdown('**Sector allocation**')
        sector_data = pd.DataFrame([{'Sector': k,
            'Display': 'Info Technology' if k == 'Information Technology' else k,
            'Weight': v} for k,v in report['sector_weights'].items()])
        # Altair allows explicit horizontal tick labels; Streamlit's default st.bar_chart rotated them.
        chart = alt.Chart(sector_data).mark_bar(size=43).encode(
            x=alt.X('Display:N', sort=None, title='Sector',
                    axis=alt.Axis(labelAngle=0, labelLimit=175, labelOverlap=False, labelFontSize=12)),
            y=alt.Y('Weight:Q', title='Portfolio weight', axis=alt.Axis(format='%')),
            tooltip=[alt.Tooltip('Sector:N'), alt.Tooltip('Weight:Q', format='.2%')]
        ).properties(height=265)
        st.altair_chart(chart, use_container_width=True)
        st.caption('Sector names are horizontal; “Info Technology” is a display abbreviation. Hover for the complete name.')

    st.markdown('**Rule results — with underlying calculations**')
    st.dataframe(pd.DataFrame([{
        'Rule':r['rule_id'], 'Type':r['type'], 'Status':r['status'],
        'Measured result':r.get('observed',''),
        'Offenders / issues':pretty(r['offenders'] if r['offenders'] else r['data_issues']) if (r['offenders'] or r['data_issues']) else 'None'
    } for r in report['results']]), hide_index=True, use_container_width=True)
    for result in report['results']:
        if result['type'] in {'max_top_n_issuers', 'sector_specific_issuer_cap'} or result['status'] != 'PASS':
            with st.expander(f'{result["rule_id"]} — {result["type"]} — {result["status"]}'):
                st.write(result.get('explanation',''))
                st.write('Observed:', result.get('observed',''))
                st.write('Source clause:', result.get('source',''))
                if result['offenders']:
                    st.json(result['offenders'])
                if result['data_issues']:
                    st.warning('; '.join(result['data_issues']))

    with st.expander('Realistic complex-rule examples (fictional mandates)'):
        st.markdown('**Top-N aggregate issuer rule:** “The five largest issuers together cannot exceed 25% of NAV.” Securities of the same issuer are combined first; this can fail even if each issuer passes its individual cap.')
        st.markdown('**Sector-specific issuer exception:** “The default issuer limit is 8%, but technology issuers have a stricter 4.5% limit.” Each position must be checked against the correct sector limit.')
        st.caption('These examples are supported by the deterministic engine and seeded into different demo client policies. They are illustrative client instructions, not universally applicable regulations. The regex document extractor does not automatically understand all such clauses; an analyst can add them as structured draft rules.')
    st.info('Missing/stale financial data produce DATA_ISSUE; even a suspected restriction breach cannot be treated as a confirmed automated conclusion without valid inputs.')
    st.divider()
    st.markdown('**Room to add — cash-funded purchase simulation**')
    st.caption('This does not recommend a security or execute a trade. It computes capacity under ALL active hard rules, using available cash and approved issuer classifications.')
    purchase_choices = [w for w in state['watchlist'] if w.get('ticker')]
    if purchase_choices:
        selected = st.selectbox('Candidate issuer', purchase_choices,
                                format_func=lambda w:f'{w["name"]} ({w["ticker"]})',key='buying_room_company')
        profile = state.get('issuer_profiles', {}).get(selected['ticker'].upper())
        if not profile or profile.get('approved') is not True:
            st.warning('No approved issuer classification. Cannot compute reliable eligibility or buying room; a reviewer must verify the issuer first.')
        else:
            buying_room = max_cash_funded_purchase(snapshot, policy['rules'], selected['ticker'],
                selected['ticker'], profile['sector'], profile['business_activities'])
            amount = buying_room.get('max_purchase_usd')
            if amount is None: st.warning(buying_room['reason'])
            else: st.metric('Maximum illustrative purchase', f'${amount:,.2f}')
            st.caption(buying_room.get('reason','') + ' · Cash-funded only; fixed illustrative prices, no fees, slippage, or market impact.')
            st.write('Approved issuer reference:', profile.get('business_activities', []), '/', profile.get('sector',''))

with tabs[1]:
    st.subheader('Policy document upload & controlled revisions')
    doc = st.file_uploader('New IPS or guideline (TXT, HTML, PDF, DOCX)', type=['txt','html','htm','pdf','docx'])
    use_ips_llm = st.checkbox('Use optional LLM to propose IPS rules (requires local Ollama)',value=False)
    if doc is not None and st.button('Extract draft restrictions'):
        try:
            doc_text = document_text(doc.name, doc.getvalue())
            if use_ips_llm:
                extraction = extract_ips_drafts(doc_text, doc.name, model=model)
                extracted = extraction['rules']; unsupported = []
                if extraction['rejected']:
                    st.warning('Rejected ungrounded or unsupported model outputs:')
                    st.json(extraction['rejected'])
                if extraction['uncertain_clauses']:
                    st.info('Clauses requiring manual interpretation:')
                    st.json(extraction['uncertain_clauses'])
            else:
                extracted, unsupported = candidates(doc_text, doc.name)
            if unsupported:
                st.error('Some source citations could not be verified. Draft was not saved.')
            elif not extracted:
                st.warning('No verified supported draft rules extracted. Try simpler wording or create a manual amendment; no active policy has changed.')
            else:
                policy_draft(extracted, doc.name, doc_text)
                st.success(f'{len(extracted)} unapproved candidate rules saved using ' + ('local LLM' if use_ips_llm else 'regex baseline') + '. Human verification required.')
        except Exception as exc:
            st.error(f'Document extraction unavailable: {exc}. Active rules remain unchanged.')
    st.markdown('**Active approved policy**')
    st.dataframe(pd.DataFrame([{'ID':r['id'], 'Type':r['type'], 'Value':pretty(r['value']),
                               'Evidence / rationale':r.get('clause_text','')} for r in policy['rules']]),
                 hide_index=True, use_container_width=True)
    if st.button('Create change proposal from active policy'):
        policy_draft(json.loads(json.dumps(policy['rules'])), f'Manual amendment to v{policy["version"]}')
        st.success('Draft created. Active policy is unchanged.')
    drafts = [d for d in state['drafts'] if d['client_id'] == client['id'] and d['status'] == 'DRAFT']
    if drafts:
        chosen = st.selectbox('Draft awaiting review', drafts,
                              format_func=lambda d:f'{d["id"]} — {d["source_name"]}')
        st.caption('Edit, add or remove draft rules as JSON. An active rule can only be changed by approving a new policy version.')
        revised = st.text_area('Draft rules JSON', json.dumps(chosen['rules'], indent=2), height=280)
        approved = st.checkbox('I verified these rules against the authorized mandate and approve a new policy version (demo only)')
        left, right = st.columns(2)
        def parse_rules():
            rules = json.loads(revised)
            if not isinstance(rules, list) or not rules:
                raise ValueError('Expected a nonempty list of rules')
            ids = [r.get('id') for r in rules]
            if len(set(ids)) != len(ids):
                raise ValueError('Rule identifiers must be unique')
            for r in rules:
                validate_rule(r)
            return rules
        with left:
            if st.button('Save draft corrections'):
                try:
                    chosen['rules'] = parse_rules()
                    append_event(state, actor, 'draft_edited', {'draft':chosen['id']})
                    save_state(state)
                    st.success('Draft saved. Active policy unchanged.')
                except Exception as exc:
                    st.error(str(exc))
        with right:
            if st.button('Approve new version', disabled=not approved):
                try:
                    rules = parse_rules()
                    policy.update({'version':policy['version']+1, 'rules':rules, 'approved_by':actor,
                                   'approved_at':datetime.now(timezone.utc).isoformat()})
                    chosen['status'] = 'APPROVED'
                    append_event(state, actor, 'policy_version_approved',
                                 {'client':client['id'],'version':policy['version'],'draft':chosen['id']})
                    save_state(state)
                    st.success('New demo policy activated. The compliance results will update on rerun.')
                except Exception as exc:
                    st.error(str(exc))
    else:
        st.caption('No pending drafts. Upload a policy or create a change proposal from the active policy.')

with tabs[2]:
    st.subheader('SEC document screening & analyst watchlist')
    st.caption('A filing or keyword hit creates an investigation task, NOT an automatic eligibility decision.')
    st.markdown('**Historical SEC evidence (three real public transaction references)**')
    st.caption('References are official SEC URLs, but loading them does not parse or download the original filing. Use the separate download control for authentic full text.')
    if st.button('Load three documented SEC event references (offline)'):
        ids=load_reference_alerts(state, DATA, actor)
        save_state(state)
        st.success(f'{len(ids)} reference alert(s) added. Each still requires source verification and human review.')
    with st.expander('Download original SEC HTML filings into local inbox (internet required)'):
        sec_email = st.text_input('Contact email for SEC User-Agent', value='', key='sec_download_email')
        if st.button('Download the three SEC documents'):
            try:
                outcomes = download_reference_files(DATA, INBOX, sec_email.strip())
                st.dataframe(pd.DataFrame(outcomes),hide_index=True,use_container_width=True)
                append_event(state,actor,'sec_case_download_attempt',{'results':outcomes})
                save_state(state)
            except Exception as exc:
                st.error(f'Unable to download: {exc}')
    st.markdown('**Companies to monitor**')
    if state['watchlist']:
        st.dataframe(pd.DataFrame([{'Company':w['name'],'Ticker':w.get('ticker',''),
                                    'CIK (for live SEC polling)':w.get('cik',''),
                                    'Full-name aliases':', '.join(w.get('aliases',[]))}
                                   for w in state['watchlist']]), hide_index=True, use_container_width=True)
    with st.form('watchlist_add', clear_on_submit=True):
        c1,c2,c3 = st.columns([3,1,2])
        name = c1.text_input('Company name')
        ticker = c2.text_input('Ticker')
        cik = c3.text_input('SEC CIK (optional for local scans)')
        aliases = st.text_input('Additional full legal names / aliases (comma separated)')
        if st.form_submit_button('Add company to watchlist'):
            if not name.strip():
                st.error('Enter a company name.')
            elif cik.strip() and not normalize_cik(cik):
                st.error('CIK must contain digits only.')
            elif any(w['name'].casefold()==name.strip().casefold() for w in state['watchlist']):
                st.warning('Company already on watchlist.')
            else:
                item = {'id':f'w{len(state["watchlist"])+1}_{datetime.now(timezone.utc).strftime("%H%M%S")}',
                        'name':name.strip(), 'ticker':ticker.strip().upper(),
                        'cik':normalize_cik(cik),
                        'aliases':[x.strip() for x in aliases.split(',') if x.strip()]}
                state['watchlist'].append(item)
                append_event(state, actor, 'watchlist_company_added', {'company':item['name']})
                save_state(state)
                st.success('Added. For reliable local-file matching, reference the issuer in SEC Filings/manifest.csv.')
    if state['watchlist']:
        with st.expander('Remove a company from watchlist'):
            remove_id = st.selectbox('Select company', state['watchlist'],
                                     format_func=lambda w:w['name'])
            if st.button('Remove company from watchlist'):
                state['watchlist'] = [w for w in state['watchlist'] if w['id']!=remove_id['id']]
                append_event(state, actor, 'watchlist_company_removed', {'company':remove_id['name']})
                save_state(state)
                st.success('Removed from future scans. Historical alerts remain in the audit record.')

    st.divider()
    st.markdown('**Scan saved SEC documents (offline demo)**')
    st.write('Drop `.txt`, `.html`, `.pdf`, or `.docx` files into the project folder below, then click Scan. No live SEC wait and no internet required.')
    st.code(str(INBOX), language='text')
    st.caption('Optional manifest.csv maps a filename to company/CIK, filing date and SEC source. Without it, the parser attempts full company-name matches; ambiguous filings require manual identification. Scanned-image PDFs need OCR.')
    present_files = [p.relative_to(INBOX).as_posix() for p in INBOX.rglob('*')
                     if p.is_file() and p.suffix.lower() in {'.txt','.htm','.html','.pdf','.docx'} and p.name.lower()!='readme.txt']
    st.write(f'{len(present_files)} supported document(s) in local inbox: ' + (', '.join(present_files[:8]) or 'none'))
    use_local_llm = st.checkbox('Run optional local Ollama extraction during folder scan', value=False,
                                key='local_llm')
    force = st.checkbox('Rescan previously processed files', value=False)
    if st.button('Scan SEC Filings folder', type='primary'):
        logs = scan_local_filings(state, use_llm=use_local_llm, model=model, force=force)
        append_event(state, actor, 'local_sec_inbox_scan',
                     {'files':len(logs),'alerts':sum(r['status']=='POSSIBLE_EVENT_REVIEW' for r in logs),
                      'llm_requested':use_local_llm})
        save_state(state)
        st.success(f'Scanned {len(logs)} files; {sum(r["status"]=="POSSIBLE_EVENT_REVIEW" for r in logs)} potential event alerts. Examine results below.')
        if use_local_llm and any('llm_error' in r for r in logs):
            st.warning('At least one local LLM call failed; keyword results are retained and clearly labeled.')
    if state.get('local_checks'):
        st.dataframe(pd.DataFrame(state['local_checks']), hide_index=True, use_container_width=True)

    st.divider()
    with st.expander('Optional: retrieve recent live filings from SEC EDGAR'):
        selectable = [w for w in state['watchlist'] if normalize_cik(w.get('cik'))]
        if not selectable:
            st.caption('Add a company with a valid CIK to enable live SEC retrieval.')
        else:
            issuer = st.selectbox('Watched issuer', selectable, format_func=lambda w:w['name'])
            contact = st.text_input('SEC User-Agent contact email', '')
            limit = st.slider('Recent filings to examine', 1, 5, 2)
            use_live_llm = st.checkbox('Use local Ollama for extracted event proposals', value=False, key='live_llm')
            if st.button('Fetch and screen recent SEC filings'):
                try:
                    entries = recent_filings(issuer['cik'], contact, limit=limit)
                    inserted = 0
                    for entry in entries:
                        if entry['accession'] in state.setdefault('processed_accessions', []):
                            continue
                        doc_text = download_filing(entry, contact)
                        extraction = screen_document(doc_text, entry)
                        if use_live_llm:
                            try:
                                extraction['local_llm'] = local_ollama_extract(doc_text, entry, model=model)
                            except Exception as exc:
                                extraction['local_llm_error'] = str(exc)
                        if extraction['events'] or extraction.get('local_llm',{}).get('events'):
                            state['alerts'].append({'id':entry['accession'],'company':issuer['name'],
                                'cik':issuer['cik'],'headline':f'Possible event in {entry["form"]}',
                                'source_kind':'sec_live', 'source_url':entry['url'],
                                'filing_date':entry['filing_date'],'form':entry['form'],
                                'review_status':'PENDING', 'evidence_note':json.dumps(extraction)[:3000]})
                            inserted += 1
                        state['processed_accessions'].append(entry['accession'])
                    append_event(state, actor, 'sec_live_scan',
                                 {'issuer':issuer['name'], 'filings_checked':len(entries), 'alerts':inserted})
                    save_state(state)
                    st.success(f'Checked {len(entries)} filings and queued {inserted} provisional alerts.')
                except Exception as exc:
                    st.error(f'SEC retrieval unavailable: {exc}')

    st.divider()
    st.markdown('**Company event alerts awaiting review**')
    for event in state.get('alerts',[]):
        with st.expander(f'{event.get("company","Unknown")}: {event.get("headline",event.get("form","Filing"))}'):
            st.write('Status:',event.get('review_status','PENDING'))
            st.write('Source:', event.get('source_file', 'SEC live filing'), '· Form:', event.get('form','Unknown'),
                     '· Filing date:', event.get('filing_date','Unknown'))
            st.write(event.get('evidence_note','Review needed.'))
            if event.get('synthetic_source'):
                st.warning('Synthetic training document; not an actual SEC filing.')
            if event.get('source_url'):
                st.markdown(f'[Open public SEC reference]({event["source_url"]})')
            if event.get('evidence'):
                st.json(event['evidence'])
            impact = explain_alert(state, event, DATA)
            if impact['affected_portfolios']:
                st.write('Potentially affected client portfolios:')
                st.dataframe(pd.DataFrame(impact['affected_portfolios']),use_container_width=True,hide_index=True)
            else:
                st.caption('No matching held security in synthetic portfolios. Watchlist review only.')
            st.caption('Preliminary filing flag: no automatic business-classification or eligibility changes.')
            st.caption('Review source authenticity, event status and portfolio policy before any change.')
    with st.expander('Historical public filing examples (reference links, not scanned)'):
        for event in read_json(DATA/'watchlist'/'events_seed.json', []):
            st.markdown(f'**{event["company"]}** — {event["headline"]}')
            st.markdown(f'[Open SEC reference]({event["source_url"]})')

    st.divider()
    st.markdown('**Candidate financial screening — fabricated demo values**')
    demo_candidates = pd.read_csv(DATA/'watchlist'/'candidates.csv')
    min_cap = st.slider('Minimum market cap (synthetic $bn)',0,200,10)
    min_growth = st.slider('Minimum revenue growth (synthetic %)',-10,30,0)
    min_margin = st.slider('Minimum operating margin (synthetic %)',-10,40,0)
    only_review = st.checkbox('Only companies requiring eligibility review', value=True)
    filtered = demo_candidates[(demo_candidates.market_cap_usd_b >= min_cap) &
                               (demo_candidates.revenue_growth_pct >= min_growth) &
                               (demo_candidates.operating_margin_pct >= min_margin)]
    if only_review:
        filtered = filtered[filtered.review_status == 'NEEDS_ELIGIBILITY_REVIEW']
    st.dataframe(filtered, hide_index=True, use_container_width=True)
    st.warning('These metrics are synthetic. Passing a screen is not a compliance approval or an investment recommendation.')

with tabs[3]:
    st.subheader('Exception reviews & audit history')
    st.warning('Reviewer names are self-entered. This is a classroom demonstration, NOT secure authentication or production authorization.')
    all_alerts = state.get('alerts', [])
    if all_alerts:
        alert = st.selectbox('SEC case', all_alerts, format_func=lambda a:f'{a["id"]}: {a.get("company","Unknown")}')
        st.write('Source kind:', alert.get('source_kind','unknown'), '· Review status:', alert.get('review_status','PENDING'))
        if alert.get('source_url'):
            st.link_button('Read original SEC source', alert['source_url'])
        st.write(alert.get('evidence_note',''))
        impact = explain_alert(state, alert, DATA)
        if impact['affected_portfolios']:
            st.dataframe(pd.DataFrame(impact['affected_portfolios']),hide_index=True,use_container_width=True)
        else:
            st.info('Watchlist-only event; no current portfolio holds the watched ticker.')
        option = st.radio('Review outcome', ['NO_POLICY_IMPACT','NEEDS_MORE_EVIDENCE',
                    'ESCALATE_FOR_POLICY_REVIEW','REJECT_FALSE_POSITIVE','APPROVE_ISSUER_CLASSIFICATION'],
                    horizontal=False, key='review_decision')
        note = st.text_area('Reviewer rationale (required)')
        if option=='APPROVE_ISSUER_CLASSIFICATION':
            st.caption('This updates the DEMO issuer reference data only. It does NOT edit the client IPS or authorize a trade.')
            ticker = impact['ticker']
            st.write('Matched ticker:', ticker or '(missing)')
            profile = state.get('issuer_profiles',{}).get(ticker.upper(),{}) if ticker else {}
            sectors = ['Industrials','Information Technology','Health Care','Consumer Staples','Financials','Energy','Utilities','Other']
            sector = st.selectbox('Verified issuer sector', sectors,
                        index=sectors.index(profile.get('sector')) if profile.get('sector') in sectors else 0)
            activities_txt = st.text_input('Verified business activity tags (comma-separated)',
                       value=','.join(profile.get('business_activities',['aerospace'])) if profile else 'aerospace')
            evidence_checked=st.checkbox('I opened and verified the original SEC source and independently verified this classification (demo acknowledgement)')
            if st.button('Approve classification and recheck portfolios', type='primary'):
                try:
                    review=approve_issuer_classification(state, alert['id'], ticker, sector,
                       [x.strip() for x in activities_txt.split(',') if x.strip()],actor,note.strip(),
                       evidence_checked,DATA)
                    save_state(state)
                    st.success('Demo classification approved; existing policy rules unchanged.')
                    st.json({'before':review['before'], 'after':review['after']})
                except Exception as exc:
                    st.error(f'Approval blocked: {exc}')
        elif st.button('Record investigation disposition'):
            if not note.strip():
                st.error('A review rationale is required.')
            elif alert.get('review_status') not in ('PENDING','NEEDS_MORE_EVIDENCE'):
                st.error('This case is already closed; no silent overwrite permitted.')
            else:
                alert['review_status']=option
                state.setdefault('reviews',[]).append({'alert_id':alert['id'],'decision':option,
                       'reviewer':actor,'note':note,'time':datetime.now(timezone.utc).isoformat()})
                append_event(state,actor,'alert_reviewed',{'id':alert['id'],'decision':option})
                save_state(state)
                st.success('Investigation recorded. Approved classifications and policies unchanged.')
    else:
        st.info('No SEC alerts yet. Use the SEC Alerts tab to load historical references or scan real files.')
    st.markdown('**Review decisions**')
    st.dataframe(pd.DataFrame(state.get('reviews', [])), hide_index=True, use_container_width=True)
    st.markdown('**Audit events**')
    st.dataframe(pd.DataFrame(state.get('audit', [])[-100:]), hide_index=True, use_container_width=True)
