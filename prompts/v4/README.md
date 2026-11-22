# Prompt version 4 — final two-stage workflow

Version 4 split the task into two distinct LLM calls:

1. `P1_evidence_analyzer` creates evidence-linked candidate findings.
2. `P2_report_verifier` rejects unsupported statements and produces the final report.

The exact deployed texts are stored in `prompts/final/`. Both calls use strict JSON
schemas in code. This is one saved workflow version but contains two final prompts.

