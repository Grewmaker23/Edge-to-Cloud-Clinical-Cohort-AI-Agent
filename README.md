# Edge-to-Cloud Clinical Cohort AI Agent

A three-tier, privacy-preserving clinical biostatistics pipeline that extracts HL7 FHIR R4 JSON bundles from low-configuration hospital edge nodes over SSH, strips Protected Health Information (PHI) at the source, and orchestrates a Gemini AI agent backed by deterministic Python statistical tools (`pandas`, `scipy`, `statsmodels`, `scikit-learn`).

## Architecture

1. **Master Control Node (`master_orchestrator.py`):** Dispatches cohort parameters over SSH (`BatchMode=yes`), ingests anonymized micro-chunks, and saves the executive Markdown brief.
2. **Low-Config Edge Extractor (`edge_streamer.py`):** Streams FHIR R4 bundles in `<25 MB` RAM, drops direct identifiers (`name`, `telecom`, `MRN`), converts birth dates to age brackets, hashes patient IDs with salted SHA-256, and yields de-identified chunks.
3. **Cloud AI Agent (`cloud_agent.py`):** Uses the configured Gemini model with conditional branching (triggering Fisher's Exact Test when subgroup $N < 25$ or complication rate $> 25\%$) and structured `status: ERROR` self-correction loops.

## Setup & Configuration

Create and activate a virtual environment, install the dependencies, and copy the example configuration:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install google-genai pydantic pandas scipy statsmodels scikit-learn python-dotenv
cp .env.example .env
```

Edit `.env` before running the scripts. Set `FHIR_DATA_DIR` to the hospital simulation bundle directory; the default `./sim_fhir_bundles` is also where `generate_sim_fhir.py` writes synthetic bundles. Set `EDGE_HASH_SALT` to a private, randomly generated 64-character hexadecimal value and keep it consistent on the edge and master nodes. Configure `EDGE_SSH_HOST`, `EDGE_SSH_USER`, `EDGE_SSH_KEY_PATH`, and `REMOTE_PROJECT_DIR` for SSH mode. Set `GEMINI_API_KEY` to your Gemini API key; `GEMINI_MODEL` and `BRIEF_OUTPUT_PATH` can be changed as needed. Keep `.env` private and do not commit it.

## Quickstart

```bash
python generate_sim_fhir.py
python master_orchestrator.py --ssh-host local --gender all --min-age 30 --max-age 85
```

For local processing, use `--ssh-host local`. For SSH processing, configure the edge SSH settings; `--ssh-host <host>` remains available as a host override. Sample output briefs are generated from synthetic FHIR R4 test data for architectural demonstration only and do not represent real clinical evidence.

## Ideas to Improve the Agent

- Add automated tests for FHIR parsing, PHI removal, configuration errors, and statistical outputs using synthetic fixtures.
- Add schema validation and explicit handling for malformed or unsupported FHIR resources before processing.
- Add structured logs and run metadata (model, cohort filters, data counts, timestamp) while ensuring logs never include PHI or secrets.
- Add retry and timeout handling for Gemini and SSH failures, plus a clear report status when a stage fails.
- Add clinical review and provenance controls so generated treatment pathway suggestions are clearly labeled as decision support and validated by qualified clinicians.
