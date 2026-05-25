import pandas as pd
import json
import re
import os
from datetime import datetime
from sqlalchemy import create_engine
from pathlib import Path

BASE = Path("/app")
DATA = BASE / "data"
OUTPUT = BASE / "output"
OUTPUT.mkdir(exist_ok=True)

print("🚀 Starting Telco Data Pipeline in Docker...")

# ===================== TASK 1A =====================
print("Running Task 1A...")
with open(DATA / "network_alerts.json", encoding="utf-8") as f:
    records = json.load(f).get("result", [])

rows = []
for rec in records:
    message = str(rec.get("message", ""))
    subject = str(rec.get("subject", ""))
    host = re.search(r"Host:\s*(\S+)", message)
    severity = re.search(r"Severity:\s*(\S+)", message)
    problem_name = re.search(r"Problem name:\s*(.+?)(?:\r|\n|$)", message)

    rows.append({
        "alert_id": rec.get("alertid"),
        "event_id": rec.get("eventid"),
        "timestamp": re.search(r"(\d{4}\.\d{2}\.\d{2}\s+\d{2}:\d{2}:\d{2})", message),
        "host": host.group(1).strip() if host else None,
        "severity": severity.group(1).strip() if severity else None,
        "problem_name": problem_name.group(1).strip() if problem_name else subject,
        "alert_type": "Resolved" if subject.lower().startswith("resolved") else "Problem"
    })

df_alerts = pd.DataFrame(rows)
df_alerts.to_csv(OUTPUT / "cleaned_alerts.csv", index=False)
print("Task 1A completed")

# ===================== TASK 1B =====================
print("Running Task 1B...")
df = pd.read_csv(DATA / "kpi_metrics.csv")
df["value"] = pd.to_numeric(df["value"], errors='coerce')
df.loc[(df["kpi_name"].str.contains("Throughput|PRB|Connected", na=False)) & (df["value"] < 0), "value"] = None

df_wide = df.pivot_table(index=["endtime_utc", "object_name"], columns="kpi_name", values="value").reset_index()
df_wide.columns = ['ENDTIME_UTC', 'OBJECT_NAME', '4G_DL_THROUGHPUT_MBPS', '4G_UL_THROUGHPUT_MBPS', '4G_DL_PRB_UTILIZATION_PCT', '4G_CONNECTED_USERS']
df_wide.to_csv(OUTPUT / "cleaned_kpi_wide.csv", index=False)
print("Task 1B completed")

# ===================== TASK 2A =====================
print("Running Task 2A...")
df_tickets = pd.read_csv(DATA / "trouble_tickets.csv")

def extract_cells(text): return ", ".join(re.findall(r"(Cell_[A-Za-z0-9_]+|BTS-\d+)", str(text)))
def extract_devices(text): return ", ".join(re.findall(r"(SWITCH-[A-Z0-9-]+|SERVER-[A-Z0-9-]+|FIREWALL-[A-Z0-9-]+)", str(text)))
def extract_users(text):
    m = re.search(r"(\d{3,})\s*(?:subscribers?|users?|affected)", str(text), re.I)
    return m.group(1) if m else "N/A"

df_tickets['AFFECTED_CELLS'] = df_tickets['description'].apply(extract_cells)
df_tickets['AFFECTED_DEVICES'] = df_tickets['description'].apply(extract_devices)
df_tickets['AFFECTED_USERS'] = df_tickets['description'].apply(extract_users)
df_tickets.to_csv(OUTPUT / "extracted_ticket_data.csv", index=False)
print("Task 2A completed")

# ===================== TASK 3A & 3B =====================
print("Running Task 3...")
alerts = pd.read_csv(OUTPUT / "cleaned_alerts.csv")
topology = pd.read_csv(DATA / "topology.csv")
topo_agg = topology.groupby('hostname').agg({'ip_address':'first', 'destination_node': lambda x: ', '.join(x.dropna().unique())}).reset_index()
enriched = alerts.merge(topo_agg, left_on='host', right_on='hostname', how='left')
enriched['topology_found'] = enriched['hostname'].notna()
enriched.drop(columns=['hostname'], errors='ignore', inplace=True)
enriched.to_csv(OUTPUT / "enriched_alerts.csv", index=False)

kpi = pd.read_csv(OUTPUT / "cleaned_kpi_wide.csv")
kpi['ENDTIME_UTC'] = pd.to_datetime(kpi['ENDTIME_UTC'])
kpi = kpi.set_index('ENDTIME_UTC')
agg = kpi.groupby('OBJECT_NAME').resample('5min').agg({
    '4G_DL_THROUGHPUT_MBPS':'mean',
    '4G_UL_THROUGHPUT_MBPS':'mean',
    '4G_DL_PRB_UTILIZATION_PCT':'max',
    '4G_CONNECTED_USERS':'max'
}).reset_index()
agg['cell_load_category'] = pd.cut(agg['4G_DL_PRB_UTILIZATION_PCT'], bins=[-float('inf'),50,80,90,float('inf')], labels=['Low','Medium','High','Critical'])
agg.to_csv(OUTPUT / "kpi_aggregated_5m.csv", index=False)
print("Task 3 completed")

print("✅ All tasks completed successfully!")

# ===================== LOAD ALL TABLES TO POSTGRES =====================
print("Loading all tables into PostgreSQL...")

engine = create_engine("postgresql+psycopg2://postgres:postgres@postgres:5432/telco")

pd.read_csv(OUTPUT / "cleaned_alerts.csv").to_sql('alerts', engine, if_exists='replace', index=False)
pd.read_csv(OUTPUT / "cleaned_kpi_wide.csv").to_sql('kpi_data', engine, if_exists='replace', index=False)
pd.read_csv(OUTPUT / "enriched_alerts.csv").to_sql('enriched_alerts', engine, if_exists='replace', index=False)
pd.read_csv(OUTPUT / "extracted_ticket_data.csv").to_sql('tickets', engine, if_exists='replace', index=False)
pd.read_csv(OUTPUT / "kpi_aggregated_5m.csv").to_sql('kpi_aggregated', engine, if_exists='replace', index=False)

print("✅ All tables loaded into PostgreSQL")
print("🎉 Pipeline finished successfully!")