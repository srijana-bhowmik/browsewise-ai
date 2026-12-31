"""Shared styling and widgets."""
from html import escape

import streamlit as st

from api_client import ApiError, get

CSS = """
<style>
.block-container {padding-top: 2.5rem; max-width: 1250px;}
.kpi {border: 1px solid rgba(128,128,128,.25); border-radius: 14px; padding: 16px 18px; margin-bottom: 12px;
      background: linear-gradient(135deg, rgba(99,102,241,.12), rgba(99,102,241,.02));}
.kpi-label {font-size: .8rem; opacity: .7; text-transform: uppercase; letter-spacing: .05em;}
.kpi-value {font-size: 1.8rem; font-weight: 700;}
</style>
"""


def style() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def kpis(items: list[tuple[str, object]]) -> None:
    for column, (label, value) in zip(st.columns(len(items)), items):
        column.markdown(f'<div class="kpi"><div class="kpi-label">{escape(label)}</div>'
                        f'<div class="kpi-value">{escape(str(value))}</div></div>', unsafe_allow_html=True)


def fetch(path: str, **params):
    """GET with a spinner; show the error and stop the page on failure."""
    try:
        with st.spinner("Loading..."):
            return get(path, **params)
    except ApiError as error:
        st.warning(str(error))
        st.stop()


def period() -> dict:
    with st.sidebar:
        chosen = st.date_input("Date range", value=[], help="Leave empty for all data")
    if isinstance(chosen, (list, tuple)) and len(chosen) == 2:
        return {"start": chosen[0].isoformat(), "end": chosen[1].isoformat()}
    return {}
