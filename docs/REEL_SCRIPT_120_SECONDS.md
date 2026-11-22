# 120-second reel script

## 0–12 seconds — Problem

“Security researchers often gather DNS, registration and certificate information from
separate tools. OSINT Copilot turns that public evidence into one traceable security brief.”

Show the project title and the empty application screen.

## 12–42 seconds — Prompt experiment

Show `prompts/v1/P1_baseline.txt` beside a baseline output.

“Our first prompt produced free-text observations without a fixed evidence contract. We
iterated four times, adding evidence IDs, observation-versus-inference separation, strict
JSON output and protection against instructions hidden in OSINT data.”

Show `prompts/final/P1_evidence_analyzer.txt` and `P2_report_verifier.txt`.

“The final solution uses two prompts: one analyzes evidence and another independently
removes unsupported claims.”

## 42–98 seconds — Real demo

Open the deployed app, enter `example.com`, enable **Reproducible demo**, and click
**Analyze target**.

“The input is validated first. The result contains ten normalized evidence records. Every
finding has severity, confidence and exact evidence IDs. The evidence ledger shows the
source, timestamp, value and collection status. The tool does not claim that historical
hostnames are active or vulnerable.”

Show the Findings, Evidence ledger and Export tabs. Download JSON.

## 98–120 seconds — Progress and next steps

“We completed the Streamlit interface, collectors, safety checks, two-prompt workflow,
exports, four prompt versions and fifteen input tests. Next we will expand evaluation,
add caching and support owner-authorized deeper checks. OSINT Copilot makes public
intelligence easier to inspect without hiding uncertainty.”

