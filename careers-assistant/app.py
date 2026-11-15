"""Careers Assistant - Streamlit interface."""
from pathlib import Path

import streamlit as st

from agent import (
    MissingConfigError,
    analyze_fit,
    interview_prep,
    research_company,
    stream_cover_letter,
    tavily_configured,
)

SAMPLE_DIR = Path(__file__).parent / "sample_data"
MIN_CHARS = 100

st.set_page_config(page_title="Careers Assistant", page_icon="💼", layout="wide")

for key in ("cv_text", "job_text", "company", "role"):
    st.session_state.setdefault(key, "")


CASES_DIR = SAMPLE_DIR / "test_cases"


def list_cases():
    return sorted(p.name for p in CASES_DIR.iterdir() if p.is_dir()) if CASES_DIR.exists() else []


def load_case():
    folder = CASES_DIR / st.session_state.case_choice
    cv = (folder / "cv.txt").read_text(encoding="utf-8")
    job = (folder / "job.txt").read_text(encoding="utf-8")
    st.session_state.cv_text = cv
    st.session_state.job_text = job
    # First line of the posting looks like "Role - Company (location)"
    first = job.splitlines()[0]
    role, _, rest = first.partition(" - ")
    st.session_state.role = role.strip()
    st.session_state.company = rest.split(" (")[0].strip()
    for key in ("fit", "letter", "prep", "research"):
        st.session_state.pop(key, None)


def clear_all():
    for key in ("cv_text", "job_text", "company", "role"):
        st.session_state[key] = ""
    for key in ("fit", "letter", "prep", "research"):
        st.session_state.pop(key, None)


def run_safely(fn, *args):
    """Run an AI call and show a friendly message instead of a traceback."""
    try:
        return fn(*args)
    except MissingConfigError as e:
        st.error(str(e))
    except Exception as e:  # network, quota, bad key, model error
        st.error("The AI service did not respond. Check your API key, model name and connection, then try again.")
        with st.expander("Technical detail"):
            st.code(str(e))
    return None


def inputs_ok() -> bool:
    if len(st.session_state.cv_text.strip()) < MIN_CHARS or len(st.session_state.job_text.strip()) < MIN_CHARS:
        st.warning(f"Add your CV and the job posting first (at least {MIN_CHARS} characters each), or load a test scenario from the sidebar.")
        return False
    return True


# ---------- Sidebar ----------
with st.sidebar:
    st.header("💼 Careers Assistant")
    st.caption("Paste your CV and a job posting. Nothing is stored; everything stays in this browser session.")
    cases = list_cases()
    if cases:
        st.selectbox("Test scenario", cases, key="case_choice")
        st.button("Load scenario", on_click=load_case, use_container_width=True)
    st.button("Clear everything", on_click=clear_all, use_container_width=True)
    st.divider()
    st.caption("Web research: " + ("on ✅" if tavily_configured() else "off (add TAVILY_API_KEY)"))
    st.caption("AI feedback can be wrong. Review everything before you send it to an employer.")

st.title("Careers Assistant")
st.write("Check how well your CV fits a job, draft a cover letter, practise interview questions and research the company.")

col_cv, col_job = st.columns(2)
col_cv.text_area("Your CV (paste text)", key="cv_text", height=260)
col_job.text_area("Job posting (paste text)", key="job_text", height=260)

tab_fit, tab_letter, tab_prep, tab_research = st.tabs(
    ["📊 Fit analysis", "✉️ Cover letter", "🎤 Interview prep", "🔎 Company research"]
)

# ---------- Fit analysis ----------
with tab_fit:
    if st.button("Analyse my fit", key="btn_fit"):
        if inputs_ok():
            with st.spinner("Comparing your CV with the job..."):
                report = run_safely(analyze_fit, st.session_state.cv_text, st.session_state.job_text)
            if report:
                st.session_state.fit = report
    report = st.session_state.get("fit")
    if report:
        st.metric("Estimated fit", f"{report.fit_score}/100")
        st.write(report.summary)
        a, b = st.columns(2)
        with a:
            st.subheader("✅ Matched skills")
            for item in report.matched_skills:
                st.markdown(f"- {item}")
        with b:
            st.subheader("⚠️ Gaps")
            for item in report.skill_gaps:
                st.markdown(f"- {item}")
        st.subheader("🛠️ CV improvements")
        for item in report.cv_improvements:
            st.markdown(f"- {item}")

# ---------- Cover letter ----------
with tab_letter:
    tone = st.selectbox("Tone", ["professional", "warm and enthusiastic", "concise and direct"])
    clicked = st.button("Write cover letter", key="btn_letter")
    box = st.container()
    if clicked and inputs_ok():
        with box:
            try:
                st.session_state.letter = st.write_stream(
                    stream_cover_letter(st.session_state.cv_text, st.session_state.job_text, tone)
                )
            except MissingConfigError as e:
                st.error(str(e))
            except Exception as e:
                st.error("The AI service did not respond. Check your API key and connection, then try again.")
                with st.expander("Technical detail"):
                    st.code(str(e))
    elif st.session_state.get("letter"):
        box.markdown(st.session_state.letter)
    if st.session_state.get("letter"):
        st.download_button("Download letter", st.session_state.letter, "cover_letter.md")

# ---------- Interview prep ----------
with tab_prep:
    n = st.slider("Number of questions", 3, 10, 6)
    if st.button("Prepare me", key="btn_prep"):
        if inputs_ok():
            with st.spinner("Preparing questions..."):
                text = run_safely(interview_prep, st.session_state.cv_text, st.session_state.job_text, n)
            if text:
                st.session_state.prep = text
    if st.session_state.get("prep"):
        st.markdown(st.session_state.prep)
        st.download_button("Download prep notes", st.session_state.prep, "interview_prep.md")

# ---------- Company research ----------
with tab_research:
    c1, c2 = st.columns(2)
    c1.text_input("Company", key="company")
    c2.text_input("Role (optional)", key="role")
    if not tavily_configured():
        st.info("Add TAVILY_API_KEY to your .env to switch on live web research.")
    if st.button("Research", key="btn_research"):
        if not st.session_state.company.strip():
            st.warning("Enter a company name.")
        else:
            with st.spinner("Searching the web..."):
                text = run_safely(research_company, st.session_state.company, st.session_state.role)
            if text:
                st.session_state.research = text
    if st.session_state.get("research"):
        st.markdown(st.session_state.research)
