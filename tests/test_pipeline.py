import pytest
import pandas as pd
import re
import json
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "output"

# ── Task 1A Tests ─────────────────────────────────────────────
def test_alert_host_extraction():
    msg = "Host: SWITCH-ACC-01\r\nSeverity: High"
    assert re.search(r"Host:\s*(\S+)", msg).group(1) == "SWITCH-ACC-01"

def test_alert_severity_extraction():
    msg = "Severity: Disaster"
    assert re.search(r"Severity:\s*(\S+)", msg).group(1) == "Disaster"

def test_alert_type_classification():
    assert "Resolved" in "Resolved in 5m: Link down"
    assert "Problem" in "Problem: VPN down"

# ── Task 1B Tests ─────────────────────────────────────────────
def test_kpi_negative_values_removed():
    df = pd.read_csv(OUTPUT / "cleaned_kpi_wide.csv")
    assert (df["4G_DL_THROUGHPUT_MBPS"].dropna() >= 0).all()

# ── Task 2A Tests ─────────────────────────────────────────────
def test_ticket_cell_extraction():
    df = pd.read_csv(OUTPUT / "extracted_ticket_data.csv")
    assert any("Cell_Beta_002" in str(cell) for cell in df["AFFECTED_CELLS"])

def test_ticket_measurements_json():
    df = pd.read_csv(OUTPUT / "extracted_ticket_data.csv")
    assert df["MEASUREMENTS"].notna().any()

# ── Task 3B Tests ─────────────────────────────────────────────
def test_kpi_aggregation():
    df = pd.read_csv(OUTPUT / "kpi_aggregated_5m.csv")
    assert "cell_load_category" in df.columns
    assert len(df) > 0

# ── ML Bonus Test ─────────────────────────────────────────────
def test_ml_anomaly_column_exists():
    df = pd.read_csv(OUTPUT / "kpi_with_anomalies.csv")
    assert "is_anomaly" in df.columns

if __name__ == "__main__":
    pytest.main(["-v"])