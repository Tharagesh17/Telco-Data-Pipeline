from fastapi import FastAPI
import pandas as pd
from pathlib import Path
from typing import Optional

app = FastAPI(
    title="Telco Data Pipeline API",
    description="REST API for cleaned telco data, alerts, KPIs, and anomalies",
    version="1.0"
)

BASE = Path(__file__).parent.parent
OUTPUT = BASE / "output"

@app.get("/")
def home():
    return {
        "message": "Telco Data Pipeline API is running",
        "endpoints": {
            "/alerts": "Get latest alerts",
            "/kpi/{cell_name}": "Get KPI data for a cell",
            "/anomalies": "Get ML detected anomalies",
            "/tickets": "Get trouble tickets with impact score"
        }
    }

@app.get("/alerts")
def get_alerts(limit: int = 50):
    df = pd.read_csv(OUTPUT / "cleaned_alerts.csv")
    return df.head(limit).to_dict(orient="records")

@app.get("/kpi/{cell_name}")
def get_kpi(cell_name: str, limit: Optional[int] = 100):
    df = pd.read_csv(OUTPUT / "cleaned_kpi_wide.csv")
    result = df[df["OBJECT_NAME"] == cell_name].head(limit)
    return result.to_dict(orient="records")

@app.get("/anomalies")
def get_anomalies():
    df = pd.read_csv(OUTPUT / "kpi_with_anomalies.csv")
    anomalies = df[df["is_anomaly"] == True]
    return anomalies.to_dict(orient="records")

@app.get("/tickets")
def get_tickets():
    df = pd.read_csv(OUTPUT / "ticket_impact_report.csv")
    return df.to_dict(orient="records")

@app.get("/health")
def health_check():
    return {"status": "healthy"}