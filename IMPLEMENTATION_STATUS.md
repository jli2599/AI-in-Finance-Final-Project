# Implementation Status and Measured Results

## Completed in this version

- Retained the working four-tab Streamlit demo and original deterministic portfolio checker.
- Added a **fourth fictional client** with a deliberately stale, fictional pre-spin-off business-activity classification; a historical real SEC filing reference triggers review.
- Completed SEC-filing-reference → watched ticker → affected client portfolios → human evidence review → approved issuer classification → new deterministic portfolio compliance result. **No filing or LLM output can activate a rule directly.**
- Added **cash-funded room-to-add**, calculated under all active hard limits. Invalid/unknown data or an already noncompliant base portfolio blocks the calculation.
- Implemented optional localhost IPS extraction through Qwen3 4B, with exact source-passage validation and human approval, plus the earlier regex fallback. SEC LLM extraction now selects event-relevant document passages and rejects ungrounded quotes.
- Added official SEC references and an on-demand download mechanism for GE (2024), 3M (2024), and Kellanova (2023), with CIK, filing date and source URLs. If internet is unavailable, the demo loads explicitly labeled reference metadata rather than pretending to read actual documents.
- Removed RFP-processing material; the final system is focused on IPS, portfolio compliance and SEC event review.

## Reproducible tests (executed in build environment)

| Test or evaluation | Result | Interpretation |
|---|---:|---|
| Python unit/integration tests | **41/41 passed** | Core functions, governance, file matching, mocked SEC downloads and optional local-model output validation |
| Synthetic portfolio benchmark | **80/80 statuses matched** | 20 compliant, 40 flagged, 20 data-issue cases, using previously labeled synthetic snapshots |
| Synthetic IPS extraction baseline | **32/32 fields matched** | Eight similarly formatted fictional IPS documents; not evidence of robust real policy parsing |
| Filing keyword baseline | **66.7% precision, 66.7% recall** | Thirty constructed event snippets, including only three short real SEC excerpts; deliberately difficult negatives |
| GE hypothetical before/after demonstration | **FLAGGED → FLAGGED → COMPLIANT** | Filing reference alone does nothing; simulated approved classification changes the result without changing policy v1 |
| GE fictitious cash-funded purchase capacity | **$500,000** | Under the illustrative account's approved hard limits and static prices |

The 80/80 and 32/32 checks validate *controlled synthetic scenarios*, not real financial institution accuracy. The event benchmark is deliberately small and mostly synthetic.

## Items that require execution on the user's machine

1. **Live SEC HTTP downloads**: blocked by DNS/network restrictions in the build container. All download and parser paths were tested using mocked HTTP responses; the app provides an on-demand SEC download button.
2. **Actual Qwen3 4B inference**: Ollama and its weights were unavailable in the build container. Calls, structured output validation and rejection of unsupported claims were tested with mocked responses; the user can run `python evaluation/run_evaluation.py --ollama` after installing a local model.
3. **Interactive Streamlit browser verification**: Streamlit and Altair were not installed in the build environment, so this version was syntax-checked and backend-tested but not visually verified in a browser. Run `streamlit run app.py` to verify the interface locally.

## Deployment limitations

This is **not** production investment-compliance software. It lacks real identity management, tenant isolation, secure client-data storage, tamper-resistant logging, transaction-cost modeling, market pricing feeds, enterprise permissions, and regulatory validation. Do not upload confidential client records or authorize real trades with it.
