# OSINT Copilot

OSINT Copilot is an educational, defensive-security prototype that collects public domain
or IP intelligence and turns it into an evidence-grounded report. Every finding separates
observation from interpretation and cites exact evidence IDs.

## What works

- Domain, IPv4 and IPv6 validation with private/loopback/link-local blocking
- Public DNS, RDAP and Certificate Transparency collection
- Evidence normalization with source, timestamp and status
- Deterministic configuration checks
- Two-stage OpenAI workflow with strict structured outputs
- Safe deterministic fallback when the API is not configured
- Findings, evidence-ledger, JSON export and Markdown export
- Reproducible `example.com` demonstration fixture

The prototype does **not** scan ports, brute-force subdomains, exploit systems, confirm
vulnerabilities, or establish ownership of assets.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# Add OPENAI_API_KEY to .env only if AI synthesis is required.
.venv/bin/streamlit run streamlit_app.py
```

Open the displayed local URL. Use `example.com` with **Reproducible demo** for a run that
does not depend on external services.

CLI demonstration:

```bash
.venv/bin/python code/cli.py example.com --demo --no-ai
```

## Test

```bash
.venv/bin/pytest -q
.venv/bin/python code/run_test_table.py
```

The second command writes the exact 15-row table used by the Milestone 2 report to
`test-data/test_table.csv`.

## OpenAI configuration

The runtime uses the OpenAI Responses API. The default model is `gpt-6.2-sol`, configurable
through `OPENAI_MODEL`. Codex was used as the development assistant; it is not presented as
the runtime model. API keys stay in `.env` locally or Streamlit secrets when deployed.

## Repository map

```text
code/             application, collectors, prompt workflow and test-table runner
prompts/          v1–v4 history and the two final prompt templates
test-data/        reproducible fixture, test table and saved outputs
tests/            automated validation, rules and pipeline tests
docs/             diagrams, screenshots and generated submission documents
streamlit_app.py  deployment entry point
```

## Deploy

Deploy `streamlit_app.py` on a Streamlit-compatible host and set `OPENAI_API_KEY` and
`OPENAI_MODEL` as private secrets. Test the public URL in an incognito window before
submitting it. Never commit `.env` or `.streamlit/secrets.toml`.

## Ethics and limitations

Use the tool only for legitimate defensive research. Public data can be stale, incomplete,
or incorrectly associated. A report is triage material, not proof of a vulnerability or a
substitute for an authorized security assessment.

