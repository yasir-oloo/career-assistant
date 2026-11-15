# Careers Assistant

**Get Skills Network · Python with AI · Level 1 · Careers**

## Problem and user
Job seekers (students and graduates) often send the same CV to every role. The Careers Assistant compares a CV with one job posting and helps the applicant improve and prepare.

## Features
- **Fit analysis**: score, matched skills, gaps and CV improvements (structured output)
- **Cover letter**: streamed live, tone selectable, downloadable
- **Interview prep**: likely questions with answer outlines built from the CV
- **Company research**: LangChain agent with a Tavily web-search tool (optional)
- Input validation, friendly API-failure messages, sample data included

## Stack
Python · Streamlit · LangChain · Google Gemini (`gemini-flash-lite-latest`) · Tavily (optional) · uv

## Setup
```bash
uv sync
cp .env.example .env      # then add your GOOGLE_API_KEY (and optionally TAVILY_API_KEY)
uv run streamlit run app.py
```
CLI research agent: `uv run python main.py "Company name"`

Without uv: `pip install -r requirements.txt` then `streamlit run app.py`.

## Try it
Pick a scenario in the sidebar, click **Load scenario**, then use each tab. Five test CV and job pairs are in `sample_data/test_cases/` (see its README for what to check).

## Design notes
- AI calls run only when a button is pressed, so changing a widget never triggers a paid request.
- CV and job text live in `st.session_state` only; nothing is cached or saved.
- CV and job text are treated as untrusted input; prompts forbid inventing facts.

## Known limitations
- Fit score is an AI estimate, not a hiring decision
- Pasted text only (no PDF upload)
- Research quality depends on Tavily search results
- Free API tiers have rate limits

## Contributor
Yasir (CloudWithYasApp)
