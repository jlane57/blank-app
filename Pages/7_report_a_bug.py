import time

import requests
import streamlit as st

from bug_reports import (
    BUG_REPORT_COOLDOWN_SECONDS,
    bug_report_cooldown_remaining,
    submit_bug_report,
)
from spreadsheet_config import get_optional_secret

st.markdown(
    """
    <style>
    [data-testid="stForm"] {
        flex: 1;
        display: flex;
        flex-direction: column;
        min-height: clamp(26rem, 62svh, 52rem);
        border: 1px solid rgba(25, 57, 84, 0.2);
        border-top: 5px solid #F58220;
        border-radius: 0.75rem;
        background: rgba(255, 255, 255, 0.55);
        padding: clamp(1rem, 3vw, 2rem);
    }

    [data-testid="stTextArea"] textarea {
        min-height: clamp(14rem, 42svh, 30rem);
        width: 100%;
        border: 1px solid rgba(25, 57, 84, 0.4);
        border-radius: 0.5rem;
        font-size: 1rem;
    }

    [data-testid="stTextArea"] textarea:focus {
        border-color: #F58220;
        box-shadow: 0 0 0 1px #F58220;
    }

    [data-testid="stFormSubmitButton"] button {
        min-height: 3rem;
        border: 1px solid #F58220;
        border-radius: 0.5rem;
        background: #F58220;
        color: #102A43;
        font-weight: 800;
    }

    [data-testid="stFormSubmitButton"] button:hover {
        border-color: #B94E00;
        background: #FFB15C;
        color: #102A43;
    }

    @media (max-width: 768px) {
        [data-testid="stForm"] {
            padding: 0.65rem;
        }

        [data-testid="stFormSubmitButton"] button {
            width: 100%;
            min-height: 3.25rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Report a Bug or Suggest a Feature")

bug_report_url = get_optional_secret("BUG_REPORT_WEB_APP_URL")
bug_report_secret = get_optional_secret("BUG_REPORT_SECRET")
configured = bool(bug_report_url and bug_report_secret)
if not configured:
    st.info("Bug reporting is not configured yet. Ask an administrator to finish setup.")

with st.form("bug_report_form", clear_on_submit=False):
    st.write(
        "Anonymously report a website error, bug, or time inaccuracy, "
        "or share feedback and suggest a new feature."
    )
    st.caption("Please avoid including personal or sensitive information.")
    st.caption(
        f"Please wait {BUG_REPORT_COOLDOWN_SECONDS} seconds between report submissions."
    )
    report_message = st.text_area(
        "What would you like us to know?",
        placeholder="Describe the issue or suggestion here.",
        max_chars=1000,
        key="bug_report_message",
    )
    report_submitted = st.form_submit_button(
        "Submit Anonymous Report",
        disabled=not configured,
    )

if report_submitted:
    submitted_at = time.monotonic()
    report_has_text = bool(report_message.strip())
    cooldown_remaining = (
        bug_report_cooldown_remaining(
            st.session_state.get("bug_report_last_submission"),
            now=submitted_at,
        )
        if report_has_text
        else 0
    )
    if cooldown_remaining:
        st.error(
            f"Please wait {cooldown_remaining} seconds before submitting another report."
        )
    else:
        if report_has_text:
            st.session_state.bug_report_last_submission = submitted_at
        try:
            with st.spinner("Submitting..."):
                submit_bug_report(report_message, bug_report_url, bug_report_secret)
        except (requests.RequestException, RuntimeError, ValueError) as error:
            st.error(f"Could not submit the report: {error}")
        else:
            st.success("Thank you. Your anonymous report was submitted.")
