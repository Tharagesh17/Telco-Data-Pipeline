# Telco Data Pipeline — Technical Assessment

**Complete End-to-End Data Engineering Solution**

This project demonstrates a full production-grade data pipeline for a telecommunications company, processing network alerts, KPI metrics, topology data, and trouble tickets.

---

## 📋 Project Overview

- **Position**: Data Engineer
- **All Tasks Completed**: Task 1 to Task 5
- **Bonus Completed**: Containerization (Docker + PostgreSQL) + Automated Testing
- **Extra Features**: ML Anomaly Detection + Interactive Streamlit Dashboard

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the full pipeline
python run_pipeline.py

# 3. Run automated tests
pytest tests/test_pipeline.py -v

# 4. Launch Interactive Dashboard
streamlit run streamlit_app.py

# 5. Docker + PostgreSQL (Bonus A)
docker-compose up --build

📁 Project Structure
textTelco-Data-Pipeline/
├── data/                          # Raw input files
├── output/                        # All generated results
├── tests/test_pipeline.py         # Automated unit tests (8+ tests)
├── scripts/                       # Task-wise scripts
├── streamlit_app.py               # Interactive Dashboard
├── run_pipeline.py                # Full pipeline runner
├── Dockerfile
├── docker-compose.yml             # Docker + PostgreSQL
├── requirements.txt
├── README.md
└── architecture.md                # Task 5 Design

✅ Delivered Outputs
File,Description
cleaned_alerts.csv,Cleaned network alerts with proper timestamp & extraction
cleaned_kpi_wide.csv,Pivoted KPI metrics (wide format)
enriched_alerts.csv,Alerts enriched with network topology
extracted_ticket_data.csv,Structured extraction from free-text tickets
ticket_impact_report.csv,"Impact scoring, category validation & alert matching"
kpi_aggregated_5m.csv,5-minute KPI rollup with load categories
kpi_with_anomalies.csv,KPI data with ML anomaly detection

🧪 Automated Testing (Bonus B)

8+ unit tests covering alert parsing, KPI cleaning, ticket extraction, aggregation logic, and ML anomaly detection
All tests PASSED

Run with: pytest tests/test_pipeline.py -v

🐳 Docker + PostgreSQL (Bonus A)
Fully containerized pipeline with PostgreSQL backend.
Bashdocker-compose up --build

📊 Interactive Dashboard
Launch with:
Bashstreamlit run streamlit_app.py
Features:

KPI Trends with Plotly
Alert Severity Distribution
Trouble Ticket Impact Analysis
ML Anomaly Highlighting