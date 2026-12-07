# OSINT Copilot

OSINT Copilot is an educational, defensive-security prototype that collects public domain
or IP intelligence and turns it into an evidence-grounded report. Every finding separates
observation from interpretation and cites exact evidence IDs.

## What works

- Domain, IPv4 and IPv6 validation with private/loopback/link-local blocking
- Public DNS, RDAP and Certificate Transparency collection
- Optional local `subfinder` passive subdomain discovery and `whois` registration lookup in live mode
- Evidence normalization with source, timestamp and status
- Concrete recon snapshot for DNS, mail, discovered names and registration data
- Deterministic configuration checks
- Two-stage prompt workflow through local Codex CLI or OpenAI API, with structured outputs
- Safe deterministic fallback when the selected AI backend is unavailable
- Findings, evidence-ledger, JSON export and Markdown export
- Reproducible `example.com` demonstration fixture

The prototype does **not** scan ports, brute-force subdomains, exploit systems, confirm
vulnerabilities, or establish ownership of assets.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run streamlit_app.py
```

Open the displayed local URL. Use `example.com` with **Reproducible demo** for a run that
does not depend on external services.

For richer live reports, install `subfinder` and `whois` on the host and make sure both are
on `PATH`. The app uses `subfinder` in passive mode only. Missing tools or source failures
are shown as collection issues; the rest of the report continues.

For the default **Codex CLI (ChatGPT sign-in)** analysis method, install Codex CLI, run
`codex login`, and select that method in the app. It runs both final prompts through
`codex exec` using your signed-in ChatGPT account; no OpenAI API key is needed.
ChatGPT usage limits still apply. The deterministic demo works without Codex.

CLI demonstrations:

```bash
.venv/bin/python code/cli.py example.com --demo --no-ai
.venv/bin/python code/cli.py example.com --demo --backend codex
```

## Test

```bash
.venv/bin/pytest -q
.venv/bin/python code/run_test_table.py
```

The second command writes the exact 15-row table used by the Milestone 2 report to
`test-data/test_table.csv`.

## AI backend configuration

The local Codex backend invokes `codex exec` twice with the evidence and the final prompt
templates. It uses a temporary working directory, a read-only sandbox, and structured JSON
schemas. The app validates finding citations against collected evidence IDs. Codex receives
the collected public evidence; it does not receive the API key from `.env`.

The optional **OpenAI API key** method uses the Responses API and separate API credits.
Create `.env` from `.env.example` and set `OPENAI_API_KEY` if you select it. `OPENAI_MODEL`
defaults to `gpt-6.2-sol`. API keys stay in `.env` locally or Streamlit secrets when deployed.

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

For hosted deployment, use the API method with `OPENAI_API_KEY` and `OPENAI_MODEL` as
private secrets, or install and authenticate Codex CLI on the host. A local ChatGPT sign-in
does not transfer to a hosted Streamlit app. Test the public URL in an incognito window
before submitting it. Never commit `.env` or `.streamlit/secrets.toml`.

## Ethics and limitations

Use the tool only for legitimate defensive research. Public data can be stale, incomplete,
or incorrectly associated. A report is triage material, not proof of a vulnerability or a
substitute for an authorized security assessment.

