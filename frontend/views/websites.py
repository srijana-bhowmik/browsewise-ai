import pandas as pd
import plotly.express as px
import streamlit as st

from api_client import ApiError, post
from components.ui import fetch, period

st.title("Website intelligence")
chosen = period()
data = fetch("/api/analytics/websites", **chosen)
table = pd.DataFrame(data["sites"])

left, right = st.columns([2, 1])
search = left.text_input("Search domain")
categories = right.multiselect("Category", sorted(table["category"].unique()))
if search:
    table = table[table["domain"].str.contains(search.lower(), regex=False)]
if categories:
    table = table[table["category"].isin(categories)]
if table.empty:
    st.info("No websites match these filters.")
    st.stop()

st.plotly_chart(px.bar(table.head(15), x="visits", y="domain", color="category", orientation="h", title="Most visited")
                .update_yaxes(categoryorder="total ascending"), use_container_width=True)
st.dataframe(table, hide_index=True, use_container_width=True)

st.subheader("Potentially distracting")
st.dataframe(table[table["group"] == "distracting"].head(10), hide_index=True, use_container_width=True)

domain = st.selectbox("Trend for", table["domain"])
trend = fetch("/api/analytics/trend", domain=domain, **chosen)
st.plotly_chart(px.line(pd.DataFrame(trend), x="date", y="visits", title=f"Daily visits: {domain}"), use_container_width=True)

with st.form("fix"):
    category = st.selectbox(f"Correct the category of {domain}", data["categories"])
    if st.form_submit_button("Save correction"):
        try:
            post("/api/analytics/category", {"domain": domain, "category": category})
            st.success("Saved.")
        except ApiError as error:
            st.error(str(error))

st.subheader("Sites often used together")
if data["groups"]:
    st.dataframe([{"sites": " + ".join(g["sites"]), "shared sessions": g["shared_sessions"],
                   "similarity": g["similarity"]} for g in data["groups"]], hide_index=True)
else:
    st.info("Not enough overlapping sessions yet.")
