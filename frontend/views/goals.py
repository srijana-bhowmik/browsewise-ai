import pandas as pd
import plotly.express as px
import streamlit as st

from api_client import ApiError, delete, post
from components.ui import fetch

st.title("Goals and progress")
with st.form("goal", clear_on_submit=True):
    a, b, c = st.columns(3)
    category = a.selectbox("Category", ["Entertainment", "Social Media", "Shopping", "Learning", "Programming",
                                        "Productivity", "Communication", "News", "Search"])
    direction = b.selectbox("Goal type", ["at_most", "at_least"], format_func=lambda v: v.replace("_", " "))
    minutes = c.number_input("Estimated minutes per active day", 1, 1440, 30)
    if st.form_submit_button("Add goal"):
        try:
            post("/api/goals", {"category": category, "direction": direction, "minutes_per_day": minutes})
        except ApiError as error:
            st.error(str(error))

days = st.radio("Compare periods of", [7, 30], horizontal=True, format_func=lambda d: f"{d} days")
data = fetch("/api/progress", days=days)
st.caption(f"Periods are counted back from your latest visit, {data['latest_date']}.")
if not data["goals"]:
    st.info("No goals yet. Add one above.")
for goal in data["goals"]:
    left, right = st.columns([5, 1])
    before = "no earlier data" if goal["previous"] is None else f"previous {goal['previous']}"
    left.write(f"**{goal['category']}**: {goal['direction'].replace('_', ' ')} {goal['minutes_per_day']:g} min. "
               f"Now {goal['current']}, {before}. {'✅ On target' if goal['met'] else '⚠️ Not yet'}")
    left.progress(min(1.0, goal["progress"]))
    if right.button("Remove", key=f"goal-{goal['id']}"):
        delete(f"/api/goals/{goal['id']}")
        st.rerun()

comparison = data["comparison"]
if not comparison["comparable"]:
    st.info("Not enough earlier history for a fair comparison.")
rows = [{"period": name, "category": category, "minutes": minutes}
        for name in ("previous", "current")
        for category, minutes in comparison[name]["minutes_per_active_day"].items()]
if rows:
    st.plotly_chart(px.bar(pd.DataFrame(rows), x="category", y="minutes", color="period", barmode="group",
                           title="Estimated minutes per active day"), use_container_width=True)

history = fetch("/api/analytics/overview")
st.plotly_chart(px.line(pd.DataFrame(history["weekly"]), x="week", y="estimated_minutes",
                        title="Weekly estimated minutes, all history"), use_container_width=True)

if st.button("Suggest improvements"):
    tips = fetch("/api/goals/suggestions")
    st.markdown("\n".join(f"- {t}" for t in tips["suggestions"]))
    st.caption(f"Source: {tips['mode']}")
