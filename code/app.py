from __future__ import annotations

import html
import os
import shutil
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from osint_copilot.pipeline import analyze_target
from osint_copilot.reporting import result_to_json, result_to_markdown
from osint_copilot.validation import TargetValidationError


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def _secret(name: str, default: str = "") -> str:
    try:
        return str(st.secrets.get(name, os.getenv(name, default)))
    except Exception:
        return os.getenv(name, default)


def _badge(value: str, kind: str) -> str:
    safe = html.escape(value)
    return f'<span class="badge {kind}-{safe.lower().replace(" ", "-")}">{safe}</span>'


def _render_header() -> None:
    st.markdown(
        """
        <div class="hero">
          <div class="eyebrow">EVIDENCE-GROUNDED THREAT INTELLIGENCE</div>
          <h1>OSINT <span>Copilot</span></h1>
          <p>Turn public domain and IP evidence into a traceable security brief—without active scanning.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_finding(finding) -> None:
    st.markdown(
        f"""
        <div class="finding-card severity-{finding.severity}">
          <div class="finding-top">
            <span class="finding-id">{html.escape(finding.finding_id)}</span>
            {_badge(finding.severity, "severity")}
            {_badge(finding.confidence + " confidence", "confidence")}
          </div>
          <h3>{html.escape(finding.title)}</h3>
          <div class="field-label">OBSERVATION</div>
          <p>{html.escape(finding.observation)}</p>
          <div class="field-label">WHY IT MATTERS</div>
          <p>{html.escape(finding.interpretation)}</p>
          <div class="evidence-line">Evidence: {html.escape(", ".join(finding.evidence_ids))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander("Verification and limitations"):
        st.write(f"**Verify next:** {finding.recommended_verification}")
        st.write(f"**Limitation:** {finding.limitations}")


def run() -> None:
    st.set_page_config(
        page_title="OSINT Copilot",
        page_icon="◉",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown((ROOT / "docs" / "app_styles.css").read_text(encoding="utf-8"), unsafe_allow_html=True)
    _render_header()

    with st.form("target-form", clear_on_submit=False):
        left, middle, right = st.columns([5, 3, 2])
        with left:
            target = st.text_input(
                "Domain or public IP",
                value="example.com",
                placeholder="example.com or 8.8.8.8",
                help="Enter a bare domain or public IP. URLs and private addresses are rejected.",
            )
        with middle:
            choices = ["Codex CLI (ChatGPT sign-in)", "OpenAI API key", "Deterministic only"]
            ai_choice = st.selectbox(
                "Analysis method", choices,
                index=0 if shutil.which("codex") else (1 if _secret("OPENAI_API_KEY") else 2),
                help="Codex CLI runs the two prompts with your local ChatGPT sign-in. API key uses separate API credits.",
            )
            ai_backend = {choices[0]: "codex", choices[1]: "api", choices[2]: "none"}[ai_choice]
        with right:
            demo_mode = st.toggle(
                "Reproducible demo", value=False,
                help="Use the saved example.com fixture instead of live public-source lookups.",
            )
        submitted = st.form_submit_button("Analyze target", use_container_width=True, type="primary")

    st.caption(
        "Passive DNS, RDAP, Certificate Transparency, and optional subfinder/WHOIS. "
        "No port scanning, exploitation, or vulnerability testing."
    )

    if submitted:
        if demo_mode and target.strip().lower().rstrip(".") != "example.com":
            st.error("Reproducible demo data is available for example.com only.")
            return
        with st.status("Collecting and correlating public evidence…", expanded=True) as status:
            try:
                result = analyze_target(
                    target,
                    use_ai=ai_backend != "none",
                    ai_backend=ai_backend,
                    api_key=_secret("OPENAI_API_KEY") or None if ai_backend == "api" else None,
                    model=_secret("OPENAI_MODEL", "gpt-6.2-sol") if ai_backend == "api" else None,
                    demo_mode=demo_mode,
                )
            except TargetValidationError as exc:
                status.update(label="Input rejected", state="error")
                st.error(str(exc))
                return
            except Exception as exc:
                status.update(label="Analysis could not finish", state="error")
                st.error(f"Analysis failed safely: {str(exc)[:300]}")
                return
            status.write(f"Collected {len(result.evidence)} evidence records")
            status.write(f"Generated {len(result.findings)} evidence-linked findings")
            status.update(label="Analysis complete", state="complete", expanded=False)
        st.session_state["last_result"] = result
        if ai_backend != "none" and not result.analysis_mode.startswith("two-prompt AI workflow"):
            ai_issue = next((issue.message for issue in result.collection_issues if issue.collector == "AI analysis"), None)
            st.warning(ai_issue or "AI synthesis did not complete; the displayed report uses deterministic analysis.")

    result = st.session_state.get("last_result")
    if not result:
        st.markdown(
            """
            <div class="empty-state">
              <div class="radar">◎</div>
              <h3>Ready for a scoped investigation</h3>
              <p>Try <strong>example.com</strong> in reproducible demo mode, or run a live public-data lookup.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    st.divider()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Evidence records", len(result.evidence))
    c2.metric("Findings", len(result.findings))
    c3.metric("Collection issues", len(result.collection_issues))
    c4.metric("Posture", result.overall_posture.title())

    st.markdown("### Executive brief")
    st.info(result.executive_summary)
    st.caption(
        f"Mode: {result.analysis_mode}"
        + (f" · Model: {result.model}" if result.model else " · No model-generated claims")
    )

    st.markdown("### Recon snapshot")
    if result.recon_snapshot:
        for item in result.recon_snapshot:
            st.markdown(
                f"**{html.escape(item['title'])}** · {html.escape(item['detail'])}  "
                f"`{', '.join(item['evidence_ids'])}`"
            )
    else:
        st.caption("No concrete records were returned. Review collection issues and try another run.")

    report_tab, evidence_tab, export_tab = st.tabs(["Findings", "Evidence ledger", "Export"])
    with report_tab:
        if not result.findings:
            st.info("No cited finding could be produced from the available records. Review collection issues and try again.")
        for finding in result.findings:
            _render_finding(finding)
        st.markdown("#### Recommended next steps")
        for item in result.recommendations:
            st.markdown(f"- {item}")

    with evidence_tab:
        st.caption("Collected values are untrusted data and are never treated as prompt instructions.")
        for item in result.evidence:
            with st.expander(f"{item.evidence_id} · {item.label} · {item.status}"):
                st.json(item.to_dict(), expanded=True)
        if result.collection_issues:
            st.markdown("#### Recoverable collection issues")
            for issue in result.collection_issues:
                st.warning(f"**{issue.collector}:** {issue.message}")

    with export_tab:
        json_report = result_to_json(result)
        markdown_report = result_to_markdown(result)
        st.download_button(
            "Download evidence JSON",
            json_report,
            file_name=f"{result.target.canonical}_osint_report.json",
            mime="application/json",
            use_container_width=True,
        )
        st.download_button(
            "Download Markdown report",
            markdown_report,
            file_name=f"{result.target.canonical}_osint_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
        st.code(markdown_report, language="markdown")


if __name__ == "__main__":
    run()

