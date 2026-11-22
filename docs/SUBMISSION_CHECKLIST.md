# Vulkans — Milestone 2 submission checklist

## Form answers

- Q8 Project type: **App with code** and **Automation flow**
- Q9 Main AI tool/model: **OpenAI Responses API — GPT-6.2 Sol; Codex used for development**
- Q10 Final prompts: **2**
- Q14 Reel length: **120** seconds (replace with the exact final duration if different)
- Q15 Supporting document: **Technical Report**
- Q17 Test inputs: **15**
- Q18 Prompt versions: **4**
- Q19 Current honest status: **Some modules working**
- Q20 Working modules, one per line:

  1. Input validation
  2. Evidence ledger
  3. Deterministic checks
  4. Report interface
  5. Export

- Q22: `S24CSEU1157 – Bhavyam – Full-stack development, OSINT integration, prompt engineering, testing and documentation`
- Q23 evaluator note:

  `The prototype performs non-intrusive public-data collection only. Suggested reproducible test: example.com with Reproducible demo enabled. External sources can rate-limit; the app falls back safely and labels collection issues.`

## Files already generated

- Supporting document: `docs/generated/Vulkans_TechnicalReport.pdf`
- Milestone report draft: `docs/generated/M2_REPLACE_TEAM_ID_OSINTCopilotAIPoweredThreatInt.pdf`
- Test table: `test-data/test_table.csv`
- Prompt versions: `prompts/v1/` through `prompts/v4/`
- Final prompts: `prompts/final/`

## Must be completed before upload

1. Replace Team ID, batch, faculty name and the three public links in `docs/project_info.json`.
2. Add the deployment API key as a private hosting secret; never commit it.
3. Run a live AI-synthesis test and update the prompt iteration results if necessary.
4. Regenerate PDFs with `.venv/bin/python docs/generate_submission.py`.
5. Rename/check the Milestone PDF: `M2_TeamID_ProjectTitle.pdf`.
6. Push the repository publicly and deploy `streamlit_app.py`.
7. Record the reel using the real deployed app; do not use mock-up screens.
8. Open prototype, repository and reel links in an incognito window.
9. Confirm every claimed working module and ensure contribution totals equal 100%.

