
"""Careers Assistant - Modern Streamlit interface."""

from pathlib import Path
import io

import streamlit as st
import streamlit.components.v1 as components

from pypdf import PdfReader
from docx import Document

from agent import (
    MissingConfigError,
    analyze_fit,
    interview_prep,
    research_company,
    stream_cover_letter,
    tavily_configured,
)


# ============================================================
# CONFIGURATION
# ============================================================

SAMPLE_DIR = Path(__file__).parent / "sample_data"

MIN_CHARS = 100
MAX_UPLOAD_MB = 10

st.set_page_config(
    page_title="Careers Assistant",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# SESSION STATE
# ============================================================

for key in ("cv_text", "job_text", "company", "role"):
    st.session_state.setdefault(key, "")


# ============================================================
# DOCUMENT EXTRACTION
# ============================================================

def extract_document_text(uploaded_file):
    """Extract text from PDF, DOCX or TXT documents."""

    if uploaded_file.size > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValueError(
            f"File must not exceed {MAX_UPLOAD_MB} MB."
        )

    file_name = uploaded_file.name.lower()
    file_bytes = uploaded_file.getvalue()

    if file_name.endswith(".pdf"):

        reader = PdfReader(io.BytesIO(file_bytes))

        if reader.is_encrypted:
            raise ValueError(
                "This PDF is password-protected."
            )

        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    elif file_name.endswith(".docx"):

        document = Document(io.BytesIO(file_bytes))

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
        ]

        # Also extract text from Word tables.
        table_text = []

        for table in document.tables:
            for row in table.rows:
                table_text.append(
                    " | ".join(cell.text for cell in row.cells)
                )

        text = "\n".join(paragraphs + table_text)

    elif file_name.endswith(".txt"):

        text = file_bytes.decode("utf-8-sig")

    else:
        raise ValueError(
            "Unsupported file. Upload PDF, DOCX or TXT."
        )

    if not text.strip():
        raise ValueError(
            "No readable text was found in this document. "
            "Scanned PDFs require OCR."
        )

    return text.strip()


# ============================================================
# SAMPLE DATA
# ============================================================

def load_sample():

    st.session_state.cv_text = (
        SAMPLE_DIR / "sample_cv.txt"
    ).read_text(encoding="utf-8")

    st.session_state.job_text = (
        SAMPLE_DIR / "sample_job.txt"
    ).read_text(encoding="utf-8")

    st.session_state.company = "Northwind Cloud"
    st.session_state.role = "Junior Cloud Security Analyst"

    # Clear previously selected documents.
    st.session_state.pop("cv_uploader", None)
    st.session_state.pop("job_uploader", None)


# ============================================================
# CLEAR ALL
# ============================================================

def clear_all():

    for key in ("cv_text", "job_text", "company", "role"):
        st.session_state[key] = ""

    for key in (
        "fit",
        "letter",
        "prep",
        "research",
        "cv_uploader",
        "job_uploader"
    ):
        st.session_state.pop(key, None)


# ============================================================
# SAFE AI EXECUTION
# ============================================================

def run_safely(fn, *args):
    """Run an AI function without exposing a traceback."""

    try:
        return fn(*args)

    except MissingConfigError as e:
        st.error(str(e))

    except Exception as e:

        st.error(
            "The AI service did not respond. Check your API key, "
            "model name and connection, then try again."
        )

        with st.expander("Technical detail"):
            st.code(str(e))

    return None


# ============================================================
# INPUT VALIDATION
# ============================================================

def inputs_ok() -> bool:

    if (
        len(st.session_state.cv_text.strip()) < MIN_CHARS
        or
        len(st.session_state.job_text.strip()) < MIN_CHARS
    ):

        st.warning(
            f"Add your CV and job posting first "
            f"(at least {MIN_CHARS} characters each), "
            "or load the sample data."
        )

        return False

    return True


# ============================================================
# CUSTOM CSS DESIGN
# ============================================================

st.markdown("""
<style>

/* Main background */

.stApp {
    background: #f5f6fc;
    color: #20243a;
    font-family: 'Inter', sans-serif;
}

.block-container {
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: #171a35;
}

[data-testid="stSidebar"] * {
    color: #ffffff;
}

[data-testid="stSidebar"] button {
    background: #292e50;
    border: 1px solid #42476b;
    border-radius: 10px;
    transition: 0.2s ease;
}

[data-testid="stSidebar"] button:hover {
    background: #7355df;
    border-color: #7355df;
}

/* Headings */

h1, h2, h3 {
    color: #20243a !important;
    font-weight: 750 !important;
    letter-spacing: -0.5px;
}

/* Text */

p, label {
    color: #606781;
}

/* Buttons */

.stButton > button,
.stDownloadButton > button {
    background: linear-gradient(
        135deg,
        #7355df,
        #9272f2
    );

    color: white;
    border: none;
    border-radius: 10px;
    padding: 0.65rem 1.2rem;
    font-weight: 650;
    transition: all 0.25s ease;
    box-shadow: 0 4px 12px rgba(115,85,223,0.15);
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #5f43c7;
    color: white;
    transform: translateY(-2px);
}

/* Text inputs */

.stTextArea textarea,
.stTextInput input {
    background: #ffffff;
    border: 1px solid #e0e3ef;
    border-radius: 12px;
    color: #20243a;
    padding: 12px;
}

.stTextArea textarea:focus,
.stTextInput input:focus {
    border-color: #8061e8;
    box-shadow: 0 0 0 2px rgba(128,97,232,0.12);
}

/* Tabs */

.stTabs [data-baseweb="tab-list"] {
    gap: 12px;
    border-bottom: 1px solid #e5e6f0;
}

.stTabs [data-baseweb="tab"] {
    background: #ffffff;
    border-radius: 10px 10px 0 0;
    padding: 12px 20px;
    color: #626981;
    font-weight: 600;
}

.stTabs [aria-selected="true"] {
    color: #7355df !important;
    border-bottom: 3px solid #7355df !important;
}

/* File uploader */

[data-testid="stFileUploader"] {
    background: #ffffff;
    border: 2px dashed #b8a9f0;
    border-radius: 14px;
    padding: 15px;
    transition: 0.2s ease;
}

[data-testid="stFileUploader"]:hover {
    border-color: #7355df;
    background: #faf9ff;
}

/* Metrics */

[data-testid="stMetric"] {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #e9e8f2;
    box-shadow: 0 4px 15px rgba(30,35,70,0.04);
}

/* Alerts */

[data-testid="stAlert"] {
    border-radius: 12px;
}

/* Expanders */

[data-testid="stExpander"] {
    background: white;
    border: 1px solid #e8e8f1;
    border-radius: 12px;
}

/* Dividers */

hr {
    border-color: #e7e8f1;
}

/* Animations */

.stMarkdown,
.stMetric {
    animation: fadeIn 0.45s ease;
}

@keyframes fadeIn {

    from {
        opacity: 0;
        transform: translateY(8px);
    }

    to {
        opacity: 1;
        transform: translateY(0);
    }

}

/* Mobile adjustments */

@media (max-width: 768px) {

    .block-container {
        padding: 1rem;
    }

    h1 {
        font-size: 26px !important;
    }

    .stTabs [data-baseweb="tab"] {
        padding: 8px;
    }

}

</style>
""", unsafe_allow_html=True)


# ============================================================
# HTML + JAVASCRIPT HERO SECTION
# ============================================================

components.html("""
<div id="career-hero">

    <div class="hero-content">

        <div class="hero-tag">
            ✦ YOUR CAREER JOURNEY STARTS HERE
        </div>

        <h1>
            Build Your Next Career Move.
        </h1>

        <p>
            Understand your strengths, discover opportunities,
            and prepare confidently for your next role.
        </p>

        <div class="hero-status">
            <span class="status-dot"></span>
            Your personal AI career workspace
        </div>

    </div>

    <div class="hero-decoration">✦</div>

</div>

<style>

#career-hero {

    position: relative;
    overflow: hidden;
    padding: 32px;
    border-radius: 20px;

    background: linear-gradient(
        120deg,
        #171a35,
        #39316f,
        #7355df
    );

    color: white;
    font-family: Arial, sans-serif;
    margin-bottom: 20px;
    min-height: 175px;
}

.hero-content {

    position: relative;
    z-index: 2;
    opacity: 0;
    transform: translateY(12px);
    transition: all 0.7s ease;

}

.hero-content.visible {

    opacity: 1;
    transform: translateY(0);

}

.hero-tag {

    font-size: 11px;
    font-weight: bold;
    letter-spacing: 2px;
    color: #d6caff;
    margin-bottom: 13px;

}

#career-hero h1 {

    color: white !important;
    font-size: 29px;
    margin: 0 0 8px;

}

#career-hero p {

    color: #e0def7;
    font-size: 14px;
    max-width: 570px;
    line-height: 1.6;

}

.hero-status {

    font-size: 12px;
    color: #e0def7;
    margin-top: 18px;

}

.status-dot {

    display: inline-block;
    height: 8px;
    width: 8px;
    background: #73e6b1;
    border-radius: 50%;
    margin-right: 7px;

}

.hero-decoration {

    position: absolute;
    right: 55px;
    top: 5px;
    font-size: 150px;
    color: rgba(255,255,255,0.08);
    animation: float 4s ease-in-out infinite;

}

@keyframes float {

    0%, 100% {
        transform: translateY(0);
    }

    50% {
        transform: translateY(-12px);
    }

}

</style>

<script>

const hero = document.querySelector('.hero-content');

if (hero) {

    requestAnimationFrame(() => {
        hero.classList.add('visible');
    });

}

</script>
""", height=235, scrolling=False)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.header("💼 Careers Assistant")

    st.caption(
        "Your AI-powered career development workspace."
    )

    st.divider()

    st.markdown("### Navigation")

    st.markdown("""
    📄 CV & Job Documents

    📊 Fit Analysis

    ✉️ Cover Letter

    🎤 Interview Preparation

    🔎 Company Research
    """)

    st.divider()

    st.markdown("### Quick Actions")

    st.button(
        "📥 Load sample data",
        on_click=load_sample,
        use_container_width=True
    )

    st.button(
        "🔄 Clear everything",
        on_click=clear_all,
        use_container_width=True
    )

    st.divider()

    if tavily_configured():

        st.success("Web research: Connected ✅")

    else:

        st.warning(
            "Web research: Off. Add TAVILY_API_KEY."
        )

    st.caption(
        "AI feedback can be wrong. Review everything "
        "before sending it to an employer."
    )


# ============================================================
# MAIN DASHBOARD
# ============================================================

st.title("Careers Assistant")

st.write(
    "Check how well your CV fits a job, draft a cover letter, "
    "practise interview questions and research the company."
)

st.divider()


# ============================================================
# CV AND JOB DESCRIPTION DOCUMENT UPLOAD
# ============================================================

st.markdown("## 📄 Your Career Documents")

st.caption(
    "Upload your CV and job description, or paste their contents below."
)

upload_cv, upload_job = st.columns(2, gap="large")


# -------------------- CV UPLOAD --------------------

with upload_cv:

    st.markdown("### 👤 Your CV")

    st.caption(
        "Upload your existing resume or curriculum vitae."
    )

    cv_file = st.file_uploader(
        "Upload CV",
        type=["pdf", "docx", "txt"],
        key="cv_uploader",
        help="PDF, Word or TXT. Maximum 10 MB."
    )

    if st.button(
        "📥 Import CV",
        key="import_cv",
        use_container_width=True
    ):

        if cv_file:

            try:

                st.session_state.cv_text = extract_document_text(
                    cv_file
                )

                st.success("CV imported successfully!")

                st.rerun()

            except Exception as e:

                st.error(f"Could not read CV: {e}")

        else:

            st.warning("Please select your CV first.")


# -------------------- JOB DESCRIPTION UPLOAD --------------------

with upload_job:

    st.markdown("### 💼 Job Description")

    st.caption(
        "Upload the job advertisement or position description."
    )

    job_file = st.file_uploader(
        "Upload job description",
        type=["pdf", "docx", "txt"],
        key="job_uploader",
        help="PDF, Word or TXT. Maximum 10 MB."
    )

    if st.button(
        "📥 Import Job Description",
        key="import_job",
        use_container_width=True
    ):

        if job_file:

            try:

                st.session_state.job_text = extract_document_text(
                    job_file
                )

                st.success(
                    "Job description imported successfully!"
                )

                st.rerun()

            except Exception as e:

                st.error(
                    f"Could not read job description: {e}"
                )

        else:

            st.warning(
                "Please select the job description first."
            )


st.divider()


# ============================================================
# MANUAL TEXT INPUT
# ============================================================

st.markdown("## ✍️ Review Your Documents")

st.caption(
    "Extracted text appears below. You can edit it before "
    "running your career analysis."
)

col_cv, col_job = st.columns(2, gap="large")


with col_cv:

    st.text_area(
        "Your CV (paste or edit text)",
        key="cv_text",
        height=300,
        placeholder="Your extracted CV content will appear here..."
    )


with col_job:

    st.text_area(
        "Job posting (paste or edit text)",
        key="job_text",
        height=300,
        placeholder="Your extracted job description will appear here..."
    )


st.caption(
    "💡 Ensure both documents contain readable text before "
    "starting your analysis."
)

st.divider()


# ============================================================
# CAREER TOOLS TABS
# ============================================================

tab_fit, tab_letter, tab_prep, tab_research = st.tabs(
    [
        "📊 Fit Analysis",
        "✉️ Cover Letter",
        "🎤 Interview Prep",
        "🔎 Company Research"
    ]
)


# ============================================================
# 1. FIT ANALYSIS
# ============================================================

with tab_fit:

    st.subheader("📊 CV and Job Fit Analysis")

    st.write(
        "Compare your qualifications, skills and experience "
        "with the requirements of your target job."
    )

    if st.button(
        "Analyse my fit",
        key="btn_fit",
        use_container_width=True
    ):

        if inputs_ok():

            with st.spinner(
                "Comparing your CV with the job..."
            ):

                report = run_safely(
                    analyze_fit,
                    st.session_state.cv_text,
                    st.session_state.job_text
                )

            if report:

                st.session_state.fit = report

    report = st.session_state.get("fit")

    if report:

        st.divider()

        st.metric(
            "Estimated fit",
            f"{report.fit_score}/100"
        )

        st.progress(
            max(0, min(100, report.fit_score)) / 100
        )

        st.markdown("### Summary")

        st.write(report.summary)

        a, b = st.columns(2)

        with a:

            st.subheader("✅ Matched Skills")

            for item in report.matched_skills:

                st.markdown(f"- {item}")

        with b:

            st.subheader("⚠️ Skill Gaps")

            for item in report.skill_gaps:

                st.markdown(f"- {item}")

        st.subheader("🛠️ CV Improvements")

        for item in report.cv_improvements:

            st.markdown(f"- {item}")


# ============================================================
# 2. COVER LETTER
# ============================================================

with tab_letter:

    st.subheader("✉️ Cover Letter Generator")

    st.write(
        "Generate a personalised cover letter based on your "
        "CV and the job description."
    )

    tone = st.selectbox(
        "Choose your writing tone",
        [
            "professional",
            "warm and enthusiastic",
            "concise and direct"
        ]
    )

    clicked = st.button(
        "Write cover letter",
        key="btn_letter",
        use_container_width=True
    )

    box = st.container()

    if clicked and inputs_ok():

        with box:

            try:

                st.session_state.letter = st.write_stream(
                    stream_cover_letter(
                        st.session_state.cv_text,
                        st.session_state.job_text,
                        tone
                    )
                )

            except MissingConfigError as e:

                st.error(str(e))

            except Exception as e:

                st.error(
                    "The AI service did not respond. "
                    "Check your API key and connection, then try again."
                )

                with st.expander("Technical detail"):

                    st.code(str(e))

    elif st.session_state.get("letter"):

        box.markdown(
            st.session_state.letter
        )

    if st.session_state.get("letter"):

        st.download_button(
            "⬇️ Download Cover Letter",
            st.session_state.letter,
            "cover_letter.md",
            use_container_width=True
        )


# ============================================================
# 3. INTERVIEW PREPARATION
# ============================================================

with tab_prep:

    st.subheader("🎤 Interview Preparation")

    st.write(
        "Prepare for your upcoming interview with questions "
        "tailored to your CV and the job requirements."
    )

    n = st.slider(
        "Number of questions",
        3,
        10,
        6
    )

    if st.button(
        "Prepare me",
        key="btn_prep",
        use_container_width=True
    ):

        if inputs_ok():

            with st.spinner(
                "Preparing interview questions..."
            ):

                text = run_safely(
                    interview_prep,
                    st.session_state.cv_text,
                    st.session_state.job_text,
                    n
                )

            if text:

                st.session_state.prep = text

    if st.session_state.get("prep"):

        st.divider()

        st.markdown(
            st.session_state.prep
        )

        st.download_button(
            "⬇️ Download Interview Notes",
            st.session_state.prep,
            "interview_prep.md",
            use_container_width=True
        )


# ============================================================
# 4. COMPANY RESEARCH
# ============================================================

with tab_research:

    st.subheader("🔎 Company Research")

    st.write(
        "Research a company to understand its business, "
        "industry and opportunities."
    )

    c1, c2 = st.columns(2)

    with c1:

        st.text_input(
            "Company",
            key="company",
            placeholder="Enter company name"
        )

    with c2:

        st.text_input(
            "Role (optional)",
            key="role",
            placeholder="Enter job role"
        )

    if not tavily_configured():

        st.info(
            "Add TAVILY_API_KEY to your .env file "
            "to enable live web research."
        )

    if st.button(
        "Research Company",
        key="btn_research",
        use_container_width=True
    ):

        if not st.session_state.company.strip():

            st.warning(
                "Enter a company name."
            )

        else:

            with st.spinner(
                "Researching company..."
            ):

                text = run_safely(
                    research_company,
                    st.session_state.company,
                    st.session_state.role
                )

            if text:

                st.session_state.research = text

    if st.session_state.get("research"):

        st.divider()

        st.markdown(
            st.session_state.research
        )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div style="
        text-align:center;
        padding:20px;
        color:#858ba2;
        font-size:13px;
    ">
        <strong>💼 Careers Assistant</strong>
        <br>
        Powered by AI · Built to support your career journey
        <br><br>
        Your career. Your next opportunity.
    </div>
    """,
    unsafe_allow_html=True
)