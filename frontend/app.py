import streamlit as st

from components.ui import style

st.set_page_config(page_title="BrowseWise AI", page_icon="🧭", layout="wide")
style()
pages = [
    st.Page("views/overview.py", title="Overview", icon="📊", default=True),
    st.Page("views/websites.py", title="Websites", icon="🌐"),
    st.Page("views/ml_analysis.py", title="ML analysis", icon="🧠"),
    st.Page("views/insights.py", title="AI insights", icon="✨"),
    st.Page("views/chat.py", title="Chat", icon="💬"),
    st.Page("views/goals.py", title="Goals", icon="🎯"),
    st.Page("views/data.py", title="Data and privacy", icon="🔒"),
]
st.navigation(pages).run()
