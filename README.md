# Edge-to-Cloud Clinical Cohort AI Agent

A three-tier, privacy-preserving clinical biostatistics pipeline that extracts HL7 FHIR R4 JSON bundles from low-configuration hospital edge nodes over SSH, strips Protected Health Information (PHI) at the source, and orchestrates an autonomous Gemini AI agent backed by deterministic Python statistical tools (`pandas`, `scipy`, `statsmodels`, `scikit-learn`).

## Architecture
1. **Master Control Node (`master_orchestrator.py`):** Dispatches cohort parameters over SSH (`BatchMode=yes`), ingests anonymized micro-chunks, and saves the executive Markdown brief.
2. **Low-Config Edge Extractor (`edge_streamer.py`):** Streams FHIR R4 bundles in `<25 MB` RAM, drops direct identifiers (`name`, `telecom`, `MRN`), converts birth dates to age brackets, hashes patient IDs with salted SHA-256, and yields de-identified chunks.
3. **Cloud AI Agent (`cloud_agent.py`):** Uses Gemini (`gemini-3.5-flash-lite`) with conditional branching (triggering Fisher's Exact Test when subgroup $N < 25$ or complication rate $> 25\%$) and structured `status: ERROR` self-correction loops.

## Quickstart
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install google-genai pydantic pandas scipy statsmodels scikit-learn python-dotenv
echo 'GEMINI_API_KEY="your_api_key_here"' > .env
python generate_sim_fhir.py
python master_orchestrator.py --ssh-host local --gender all --min-age 30 --max-age 85
Sample outputs (treatment_planning_brief.md) were generated from synthetic FHIR R4 test data for architectural demonstration only and do not represent real clinical evidence.
