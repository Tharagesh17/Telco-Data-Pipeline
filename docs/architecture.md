# Task 5 — Scalable Telco Data Pipeline Architecture

## 1. Architecture Diagram

![Scalable Telco Data Pipeline Architecture](architecture-diagram.png)

*High-level architecture showing data flow from sources to serving layer.*

## 2. Technology Choices & Justification

| Layer                | Technology                    | Justification |
|----------------------|-------------------------------|-------------|
| Message Queue        | Apache Kafka                  | High throughput, fault-tolerant, replay capability |
| Stream Processing    | Apache Flink                  | True streaming with event-time semantics |
| Batch Processing     | Apache Spark                  | Excellent for complex transformations |
| Orchestration        | Apache Airflow                | Mature DAG scheduling |
| Time-Series DB       | TimescaleDB (PostgreSQL)      | Optimized for KPI metrics |
| Data Lake            | S3 + Delta Lake               | ACID, schema evolution |
| Dashboard            | Streamlit + Grafana           | Rich interactive visualizations |

## 3. Data Quality Strategy

- Schema validation at ingestion
- Great Expectations for DQ checks
- Dead Letter Queue (DLQ) for failed records
- Duplicate detection using unique keys
- NLP microservice for unstructured ticket text

## 4. Scalability

- Horizontal scaling of Flink/Spark workers
- Partitioning by date + cell/site
- Retention: 90 days raw, 2 years aggregated
- Designed to handle **millions of records per day**

---

This architecture is production-ready and can scale with growing telco data volume.