import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui import fetch, kpis, period

st.title("Overview")
data = fetch("/api/analytics/overview", **period())
if data["source"] == "sample":
    st.caption("Showing synthetic sample data.")
kpis([("Visits", data["total_visits"]), ("Unique sites", data["unique_sites"]),
      ("Est. minutes / day", data["estimated_minutes_per_day"]),
      ("Productivity score", "n/a" if data["score"] is None else data["score"])])
with st.expander("How is this calculated?"):
    st.write(data["score_method"])
    st.write("Durations are estimates from gaps between visits, not measured active time.")
if data["unknown_share_percent"] > 30:
    st.warning(f"{data['unknown_share_percent']}% of estimated time is uncategorised, so the score is unreliable.")

left, right = st.columns(2)
left.plotly_chart(px.line(pd.DataFrame(data["daily"]), x="date", y="visits", title="Daily visits"), use_container_width=True)
right.plotly_chart(px.bar(pd.DataFrame(data["weekly"]), x="week", y="visits", title="Weekly visits"), use_container_width=True)
left.plotly_chart(px.bar(pd.DataFrame(data["hourly"]), x="hour", y="visits", title="Visits by hour"), use_container_width=True)
shares = data["group_share_percent"]
right.plotly_chart(px.pie(names=list(shares), values=list(shares.values()), hole=0.55,
                          title="Estimated time by group"), use_container_width=True)
