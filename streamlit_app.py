import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Telco Data Pipeline Dashboard", layout="wide")
st.title("📡 Telco Data Pipeline - Overall Dashboard")

# Load all output files
alerts = pd.read_csv("output/cleaned_alerts.csv")
kpi = pd.read_csv("output/cleaned_kpi_wide.csv")
kpi["ENDTIME_UTC"] = pd.to_datetime(kpi["ENDTIME_UTC"])
tickets = pd.read_csv("output/ticket_impact_report.csv")
agg = pd.read_csv("output/kpi_aggregated_5m.csv")
anomalies = pd.read_csv("output/kpi_with_anomalies.csv")
anomalies["ENDTIME_UTC"] = pd.to_datetime(anomalies["ENDTIME_UTC"])

# Sidebar Summary
st.sidebar.header("📊 Pipeline Summary")
st.sidebar.metric("Total Alerts", len(alerts))
st.sidebar.metric("Total Tickets", len(tickets))
st.sidebar.metric("KPI Records", len(kpi))
st.sidebar.metric("ML Anomalies Detected", anomalies["is_anomaly"].sum())

tab1, tab2, tab3, tab4 = st.tabs(["KPI Trends", " Alerts", " Trouble Tickets", " ML Anomalies"])

with tab1:
    st.subheader("KPI Trends by Cell")
    col1, col2 = st.columns(2)
    with col1:
        fig1 = px.line(kpi, x="ENDTIME_UTC", y="4G_DL_THROUGHPUT_MBPS", color="OBJECT_NAME",
                       title="Downlink Throughput (Mbps)")
        st.plotly_chart(fig1, use_container_width=True)
    with col2:
        fig2 = px.line(kpi, x="ENDTIME_UTC", y="4G_DL_PRB_UTILIZATION_PCT", color="OBJECT_NAME",
                       title="PRB Utilization (%)")
        st.plotly_chart(fig2, use_container_width=True)

with tab2:
    st.subheader("Network Alerts Overview")
    col1, col2 = st.columns(2)
    with col1:
        st.dataframe(alerts[["host", "severity", "problem_name", "alert_type"]].head(10), use_container_width=True)
    with col2:
        severity_count = alerts['severity'].value_counts()
        fig = px.pie(values=severity_count.values, names=severity_count.index, title="Alert Severity Distribution")
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Trouble Tickets Impact")
    st.dataframe(tickets[["ticket_id", "priority", "status", "IMPACT_SCORE", "AFFECTED_CELLS"]], use_container_width=True)
    
    fig = px.bar(tickets, x="ticket_id", y="IMPACT_SCORE", color="priority", 
                 title="Ticket Impact Score by Priority")
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.subheader("ML Anomaly Detection")
    st.write(f"**Total Anomalies Detected:** {anomalies['is_anomaly'].sum()}")
    
    fig = px.line(anomalies, x="ENDTIME_UTC", y="4G_DL_THROUGHPUT_MBPS", 
                  color="OBJECT_NAME", title="Throughput with Anomalies Highlighted")
    
    anomaly_points = anomalies[anomalies["is_anomaly"]]
    fig.add_trace(go.Scatter(x=anomaly_points["ENDTIME_UTC"], 
                             y=anomaly_points["4G_DL_THROUGHPUT_MBPS"],
                             mode="markers", name="Anomaly",
                             marker=dict(color="red", size=10, symbol="x")))
    st.plotly_chart(fig, use_container_width=True)

st.caption("Telco Data Pipeline Dashboard | Built for Technical Assessment")