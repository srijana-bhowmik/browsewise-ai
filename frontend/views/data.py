import streamlit as st

from api_client import ApiError, delete, post
from components.ui import fetch

st.title("Data and privacy")
st.info("Reads visit times, URLs and page titles from a temporary copy of Chrome's history. "
        "Query strings are removed. Data stays in this app's local database until you delete it. "
        "If you configure a cloud LLM, it receives aggregates with site aliases, plus your masked chat text.")


def run(action, success):
    try:
        with st.spinner("Working..."):
            result = action()
        st.success(success(result))
    except ApiError as error:
        st.error(str(error))


st.subheader("Try it with synthetic data")
if st.button("Load sample data"):
    run(lambda: post("/api/history/sample"), lambda r: f"Loaded {r['new']} synthetic visits.")

st.subheader("Or use your Chrome history")
profiles = fetch("/api/history/profiles")
options = {f"{p['profile']}: {p['path']}": p["path"] for p in profiles}
choice = st.selectbox("Detected profiles", list(options) or ["None detected"])
custom = st.text_input("Or enter the full path to a History file")
consent = st.checkbox("I consent to BrowseWise reading this history on this computer")
if st.button("Import history", disabled=not consent, type="primary"):
    path = custom.strip() or options.get(choice, "")

    def import_history():
        post("/api/history/connect", {"path": path, "consent": consent})
        return post("/api/history/analyse")

    run(import_history, lambda r: f"Read {r['read']} visits, kept {r['kept']}, {r['new']} new.")

st.subheader("Delete application data")
sure = st.checkbox("Delete all imported visits, goals and chats")
if st.button("Delete my data", disabled=not sure):
    run(lambda: delete("/api/history/data"), lambda _: "Deleted. Chrome's own history is untouched.")
