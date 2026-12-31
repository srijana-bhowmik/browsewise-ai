import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui import fetch, kpis, period

st.title("ML behaviour analysis")
chosen = period()
clusters_tab, change_tab, sequence_tab, classifier_tab = st.tabs(["Session clusters", "Changes", "Sequence model", "Classifier"])

with clusters_tab:
    result = fetch("/api/ml/clusters", **chosen)
    if not result["available"]:
        st.info(result["reason"])
    else:
        e = result["evaluation"]
        kpis([("Clusters", result["k"]), ("Silhouette", e["silhouette"]), ("Davies-Bouldin", e["davies_bouldin"]),
              ("Stability (ARI)", e["stability_ari"]), ("Agreement with GMM", e["gmm_agreement_ari"])])
        if e["silhouette"] < 0.25 or e["gmm_agreement_ari"] < 0.3:
            st.warning("Weak cluster structure: treat these groups as rough descriptions, not distinct behaviour types.")
        st.caption("Silhouette near 0 means weak separation. These scores measure structure, not correctness.")
        st.dataframe(result["clusters"], hide_index=True, use_container_width=True)
        st.plotly_chart(px.scatter(pd.DataFrame(result["points"]), x="x", y="y", color="cluster",
                                   title="Sessions projected to 2D (PCA)"), use_container_width=True)
        importance = result["feature_importance"]
        st.plotly_chart(px.bar(x=list(importance.values()), y=list(importance), orientation="h",
                               title="Features that separate the clusters (surrogate tree)"), use_container_width=True)

with change_tab:
    result = fetch("/api/ml/behaviour", **chosen)
    st.subheader("Weekday vs weekend (daily averages)")
    rows = [{"metric": k, **v} for k, v in result["weekday_weekend"]["metrics"].items()]
    if rows:
        st.dataframe(rows, hide_index=True)
        st.caption("p_value comes from a permutation test. A large value means the gap may be chance.")
    else:
        st.info("Need at least two weekdays and two weekend days.")
    st.subheader("Unusual days")
    if result["unusual_days"]:
        st.dataframe(result["unusual_days"], hide_index=True)
    else:
        st.info("No unusual days found, or fewer than 14 days of data.")

with sequence_tab:
    result = fetch("/api/ml/sequence", **chosen)
    if not result["available"]:
        st.info(result["reason"])
    else:
        st.plotly_chart(px.bar(x=list(result["accuracy"]), y=list(result["accuracy"].values()),
                               title="Next-category accuracy on the latest sessions"), use_container_width=True)
        st.write(f"Selected: **{result['selected']}**. {result.get('note', '')}")
        st.plotly_chart(px.imshow(result["transition_matrix"], x=result["labels"], y=result["labels"],
                                  labels={"x": "next", "y": "current"}, title="Markov transition probabilities"),
                        use_container_width=True)

with classifier_tab:
    result = fetch("/api/ml/classifier")
    st.caption(result["note"])
    st.dataframe([{"model": k, **v} for k, v in result["scores"].items()], hide_index=True)
    st.plotly_chart(px.imshow(result["confusion_matrix"], x=result["classes"], y=result["classes"], text_auto=True,
                              labels={"x": "predicted", "y": "actual"}, title=f"Confusion matrix: {result['selected']}"),
                    use_container_width=True)
    label = st.selectbox("Most influential features for", result["classes"])
    st.write(", ".join(result["top_features"][label]))
