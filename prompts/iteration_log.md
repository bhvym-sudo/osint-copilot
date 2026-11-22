# Prompt iteration log

| Version | What changed | Why it was changed | Observed result |
|---|---|---|---|
| v1 | General analyst role and free-text report | Establish a baseline | Prompt specified no evidence-ID contract and 0/9 required structured finding fields. The sample could vary in format and treated a `dev` hostname as notable without an explicit evidence distinction. |
| v2 | Added evidence IDs, observation/inference separation, severity and confidence | Reduce unsupported claims and make reports auditable | Prompt explicitly covered 5/9 final finding fields, but still had no machine-validated schema or injection boundary. |
| v3 | Added untrusted-data rule and all 9 finding fields in JSON | Make output parseable and resist instructions embedded in OSINT | Static contract audit covered 9/9 finding fields. It still combined analysis and verification in one model pass. |
| v4 | Split into P1 analysis and P2 verification; added strict JSON schemas and deterministic fallback | Independently check claims and keep the app usable during API failure | 21/21 automated code tests and 15/15 prototype input tests passed. Live model-quality evaluation remains required after an API key is configured. |

## Full text

The complete text for v1–v3 is stored in the corresponding version folders. Version 4 is
the deployed two-prompt workflow in `prompts/final/`.

