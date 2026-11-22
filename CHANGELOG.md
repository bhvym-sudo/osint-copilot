# Changelog

## 2026-11-22 — Milestone 2 implementation

- Built a Streamlit prototype for domain and public-IP input.
- Added input normalization and blocking for unsafe non-public IP ranges.
- Added isolated DNS, RDAP, and Certificate Transparency collectors.
- Added normalized evidence IDs, timestamps, sources, and collection status.
- Added deterministic configuration checks with separate severity and confidence.
- Replaced the baseline free-text prompt with a two-stage, schema-constrained workflow.
- Added prompt-injection boundaries for untrusted OSINT fields.
- Added evidence-ledger UI, JSON/Markdown exports, and deterministic fallback.
- Added four saved prompt versions, automated tests, and a 15-row test-table generator.
- Added documentation and PDF-generation tooling for the Milestone 2 submission.

