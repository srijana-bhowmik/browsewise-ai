import streamlit as st

from api_client import ApiError, post
from components.ui import fetch

st.title("Ask about your browsing")
st.caption("Visits are measured. Durations are estimates. Avoid typing private details.")
for message in fetch("/api/ai/history"):
    st.chat_message(message["role"]).markdown(message["content"])

question = st.chat_input("Which three websites have the largest share of my visits?")
if question:
    st.chat_message("user").write(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Analysing..."):
                result = post("/api/ai/chat", {"question": question})
            st.markdown(result["answer"])
            st.caption(f"Answered by: {result['mode']}")
            with st.expander("Data used"):
                st.json(result["data_used"])
        except ApiError as error:
            st.error(str(error))
