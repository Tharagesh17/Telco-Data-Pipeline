# Telco Data Pipeline - Complete Project Explanation

## PROJECT PURPOSE

This is a data engineering pipeline that processes telecommunications network data. It takes raw input from monitoring systems, network alerts, and operational tickets, cleans and transforms that data, then makes it available through multiple interfaces for analysis and reporting.

A telecommunications company has monitoring systems that generate large amounts of data about network performance, alerts about problems, and ticket records about incidents. This project automates the processing of that data to turn it into useful insights.

---

## PROJECT ARCHITECTURE

The project has these main components:

```
input (raw data) 
    ↓
Task 1 (Data Cleaning) 
    ↓
Task 2 (Data Extraction) 
    ↓
Task 3 (Data Enrichment & Aggregation) 
    ↓
Storage (PostgreSQL, SQLite, CSV files)
    ↓
Access (API, Dashboard, Jupyter)
```

---

## FOLDER STRUCTURE AND PURPOSE

```
/data/                    Raw input files from monitoring systems
/output/                  Cleaned and processed output files
/api/                     FastAPI REST API service
/docs/                    Architecture documentation
/scripts/                 Jupyter notebook with complete pipeline
/tests/                   Unit tests for data validation
```

---

## INPUT DATA FILES (in /data/)

### network_alerts.json
Raw alerts from network monitoring system. Each alert has:
- alertid: unique identifier
- eventid: event reference
- message: detailed alert information with regex-extractable fields
- subject: alert title

Why this matters: Network teams need to know when problems occur. This file captures those problems.

### kpi_metrics.csv
Key Performance Indicator data from cellular network equipment. Contains:
- endtime_utc: timestamp when measurement was taken
- object_name: which cell tower or network equipment
- kpi_name: what was measured (throughput, PRB utilization, connected users)
- value: the measured value

Why this matters: Network performance is measured constantly. More throughput is better, but if PRB utilization is too high, the network is overloaded.

### topology.csv
Physical network layout showing which equipment connects to what:
- hostname: device name
- ip_address: IP address
- destination_node: what other devices it connects to

Why this matters: When an alert happens, you need to know what other equipment might be affected (blast radius).

### trouble_tickets.csv
Operational tickets created when issues occur:
- ticket_id: unique identifier
- description: detailed problem description
- priority: High, Medium, Low
- status: Open, Resolved, In Progress

Why this matters: Operations teams need to track what incidents happened and which ones impact the most users.

---

## OUTPUT FILES (in /output/)

These are created after processing the input data:

### cleaned_alerts.csv
Takes raw alerts and extracts structured data:
- alert_id: from input alertid
- event_id: from input eventid
- timestamp: extracted from message using regex
- host: extracted from message like "Host: SWITCH-ACC-01"
- severity: extracted like "Severity: High"
- problem_name: problem description
- alert_type: "Problem" or "Resolved" based on subject

Purpose: Structured format that databases can use. Input was JSON with unstructured text, output is structured rows and columns.

### cleaned_kpi_wide.csv
Takes long format KPI data and pivots it to wide format:
- Input: Multiple rows per timestamp (one per metric)
- Output: One row per timestamp with all metrics as columns

Before:
```
time=10:00, cell=Alpha, kpi=DL_THROUGHPUT, value=142
time=10:00, cell=Alpha, kpi=UL_THROUGHPUT, value=67.8
time=10:00, cell=Alpha, kpi=PRB_UTIL, value=45.23
```

After:
```
time=10:00, cell=Alpha, DL_THROUGHPUT=142, UL_THROUGHPUT=67.8, PRB_UTIL=45.23
```

Purpose: Easier analysis. Negative values (invalid measurements) are removed because throughput cannot be negative.

### extracted_ticket_data.csv
Extracts information from unstructured ticket descriptions:
- TICKET_ID: identifier
- AFFECTED_CELLS: regex finds patterns like "Cell_Alpha_001" or "BTS-7742"
- AFFECTED_DEVICES: regex finds device names like "SWITCH-ACC-01"
- AFFECTED_USERS: regex finds numbers mentioned as "1200 users affected"
- MEASUREMENTS: JSON with signal strength values (RSRP, RSRQ, SINR)
- ROOT_CAUSE: extracted cause of problem
- FINANCIAL_IMPACT: any dollar amounts mentioned

Purpose: Turn narrative text into data. Humans write descriptions like "Cell_Alpha_001 experienced high load with 1200 affected users due to increased traffic". We extract the meaningful parts.

### enriched_alerts.csv
Combines cleaned alerts with topology data using a SQL JOIN:
```
SELECT a.*, t.ip_address, t.destination_node
FROM alerts a
LEFT JOIN topology t ON a.host = t.hostname
```

New columns:
- ip_address: IP of the affected device
- destination_node: what other devices might be affected
- topology_found: boolean if topology data existed for this host

Purpose: Context enrichment. Not only do we know there's an alert on SWITCH-ACC-01, but now we also know what IP it has and what devices connect to it.

### kpi_aggregated_5m.csv
Groups and aggregates KPI data:

Process:
1. Set timestamp as index
2. Group by cell name (object_name)
3. Resample to 5-minute intervals
4. Apply aggregation functions:
   - DL/UL Throughput: MEAN (average over 5 minutes)
   - PRB Utilization: MAX (peak usage in 5 minutes)
   - Connected Users: MAX (peak at any moment in 5 minutes)
5. Create cell_load_category using PRB values:
   - Low: 0-50%
   - Medium: 50-80%
   - High: 80-90%
   - Critical: >90%

Purpose: Raw KPI data comes in 1-minute intervals creating 1000s of rows. We aggregate to 5-minute summary with load classification.

### kpi_with_anomalies.csv
Applies machine learning to detect abnormal network behavior:

Algorithm: IsolationForest (unsupervised anomaly detection)
```
for each cell:
    collect all KPI measurements for that cell
    fit IsolationForest model to detect outliers
    mark rows where is_anomaly = True
    add anomaly_score (higher = more unusual)
```

New columns:
- is_anomaly: boolean True if row is unusual
- anomaly_score: numeric score (0-1) of how unusual

Purpose: Automatically find unusual behavior without manual rule-setting. If a cell suddenly drops to 1 Mbps or jumps to 999 Mbps, it gets flagged.

---

## HOW THE CODE RUNS - STEP BY STEP

### Step 1: Load Requirements
File: requirements.txt
```
pandas              Data manipulation library
scikit-learn        Machine learning including IsolationForest
fastapi             REST API framework
uvicorn             API server
sqlalchemy          Database connection abstraction
psycopg2-binary     PostgreSQL driver
streamlit           Dashboard framework
plotly              Interactive visualization
```

When run: `pip install -r requirements.txt` installs these.

### Step 2: Docker Setup
Files: Dockerfile, docker-compose.yml

Dockerfile builds an image:
```
FROM python:3.11-slim       Install Python 3.11 in a container
WORKDIR /app                Set working directory
COPY requirements.txt .      Copy dependencies file
RUN pip install ...          Install dependencies in container
COPY . .                     Copy all code into container
CMD ["python", "run_pipeline.py"]   Run pipeline on startup
```

docker-compose.yml orchestrates two containers:
```
postgres service:
  - Uses postgres:16-alpine (database)
  - Sets POSTGRES_DB=telco (creates telco database)
  - Sets credentials postgres/postgres
  - Maps port 5432 for external access
  - Uses named volume postgres_data for persistence

pipeline service:
  - Builds using Dockerfile
  - Depends on postgres (waits for it to start)
  - Shares environment variables with postgres
  - Mounts ./data:/app/data (maps data folder)
  - Mounts ./output:/app/output (maps output folder)
  - Runs python run_pipeline.py
```

When run: `docker-compose up --build`
- Builds the image
- Starts postgres container
- Waits for postgres to be ready
- Starts pipeline container which runs the Python script
- Creates all output files and loads them into PostgreSQL

### Step 3: Pipeline Execution
File: run_pipeline.py

The script does this in order:

#### TASK 1A: Extract and clean network alerts

```python
Input: data/network_alerts.json (unstructured)

Process:
1. Read JSON file
2. For each alert record:
   - Extract message field
   - Use regex to find Host: pattern -> host
   - Use regex to find Severity: pattern -> severity
   - Use regex to find Problem name: pattern -> problem_name
   - Use regex to find timestamp pattern -> timestamp
   - Check if subject starts with "Resolved" -> alert_type
3. Build DataFrame from all extracted rows
4. Write to CSV

Output: output/cleaned_alerts.csv (structured)
```

Why regex?
Raw message looks like:
```
Host: SWITCH-ACC-01
Problem name: Interface ge-0/0/12(to_CORE-SW1): Link down
Severity: High
Date: 2025.03.05 10:00:00
```

Regex extracts the values between the labels. This is common in data engineering because monitoring systems output unstructured text that needs parsing.

#### TASK 1B: Clean and pivot KPI metrics

```python
Input: data/kpi_metrics.csv (long format, 100s of rows)

Process:
1. Read CSV
2. Convert 'value' column to numeric (handles strings)
3. Remove invalid data: if KPI type should be positive (Throughput, PRB, Users) but value < 0, set to None
4. Pivot the table:
   - Index: [timestamp, cell_name]
   - Columns: KPI names (DL_Throughput, UL_Throughput, etc)
   - Values: the measurement values
5. Rename columns to standard names
6. Write to CSV

Input format (long):
ENDTIME_UTC      OBJECT_NAME      KPI_NAME                    VALUE
2025-03-05       Cell_Alpha_001   4G_DL_THROUGHPUT_MBPS       142
2025-03-05       Cell_Alpha_001   4G_UL_THROUGHPUT_MBPS       67.8
2025-03-05       Cell_Alpha_001   4G_DL_PRB_UTILIZATION_PCT   45.23

Output format (wide):
ENDTIME_UTC      OBJECT_NAME      4G_DL_THROUGHPUT_MBPS   4G_UL_THROUGHPUT_MBPS   4G_DL_PRB_UTILIZATION_PCT
2025-03-05       Cell_Alpha_001   142                     67.8                     45.23
```

Why pivot?
- Long format is how databases store data (normalized)
- Wide format is what analysts need for calculations
- Pivot operation is a standard data transformation
```

#### TASK 2A: Extract information from trouble tickets

```python
Input: data/trouble_tickets.csv with narrative descriptions

Process:
1. Read CSV
2. For each description, apply regex patterns:
   
   extract_cells() finds patterns like:
   - Cell_Alpha_001, Cell_Beta_002 (pattern: Cell_[A-Za-z0-9_]+)
   - BTS-7742 (pattern: BTS-\d+)
   Result: "Cell_Alpha_001, Cell_Beta_002"
   
   extract_devices() finds patterns like:
   - SWITCH-ACC-01, SWITCH-CORE-01 (pattern: SWITCH-[A-Z0-9-]+)
   - SERVER-GPU-01 (pattern: SERVER-[A-Z0-9-]+)
   Result: "SWITCH-ACC-01, SERVER-GPU-01"
   
   extract_users() finds patterns like:
   - "1200 users affected" (pattern: (\d{3,})\s*users)
   - "approximately 500 subscribers" (pattern: (\d+)\s*subscribers)
   Result: "1200"

3. Create new columns with extracted data
4. Write to CSV

Output: output/extracted_ticket_data.csv
```

#### TASK 3A: Enrich alerts with topology data

This uses a SQL JOIN operation translated to pandas:

```python
Input: 
- cleaned_alerts.csv with host names
- topology.csv with network connections

Process:
1. Read both CSV files
2. Aggregate topology data by hostname:
   - For each unique hostname in topology
   - Keep first ip_address value (one address per device)
   - Combine all destination_nodes (what this device connects to)
   Result: one row per device with aggregated connections

3. Merge (JOIN) alerts with aggregated topology:
   - alerts.merge(topology, left_on='host', right_on='hostname', how='left')
   - LEFT JOIN because not all alerted hosts may be in topology
   - This preserves all alerts even if topology data missing

4. Add topology_found column: boolean if hostname matched

5. Remove hostname column (redundant now)

6. Write to CSV

SQL equivalent:
SELECT a.*, 
       t.ip_address, 
       t.destination_node,
       CASE WHEN t.hostname IS NOT NULL THEN 1 ELSE 0 END as topology_found
FROM alerts a
LEFT JOIN topology t ON a.host = t.hostname
```

#### TASK 3B: Aggregate KPI data to 5-minute intervals

```python
Input: cleaned_kpi_wide.csv (1-minute data)

Process:
1. Read CSV, convert ENDTIME_UTC to datetime
2. Set timestamp as index (required for resampling)
3. Group by OBJECT_NAME (cell name)
4. Resample to 5-minute intervals:
   - '5min' means every 5 minutes
5. Apply aggregations to each 5-min bucket:
   - DL/UL Throughput: .mean() (average over 5 min)
   - PRB Utilization: .max() (peak in 5 min)
   - Connected Users: .max() (peak in 5 min)
6. Reset index (convert index back to columns)
7. Create load categories using pd.cut():
   - Bins: [-inf, 50, 80, 90, inf]
   - Labels: Low, Medium, High, Critical
   - This classifies each cell by PRB usage level

Example:
Input (1-min):
time=10:00, cell=Alpha, DL_TP=140, PRB=44
time=10:01, cell=Alpha, DL_TP=145, PRB=49
time=10:02, cell=Alpha, DL_TP=142, PRB=48
time=10:03, cell=Alpha, DL_TP=149, PRB=50
time=10:04, cell=Alpha, DL_TP=143, PRB=48

Output (5-min aggregated):
time=10:00-10:05, cell=Alpha, AVG_DL_TP=143.8, MAX_PRB=50, CATEGORY=Medium
```

#### Load all into PostgreSQL

```python
For each output CSV file:
1. Read CSV with pandas
2. Connect to PostgreSQL using SQLAlchemy
3. to_sql() creates table and inserts data
4. if_exists='replace' means overwrite if table exists

Tables created:
- alerts (from cleaned_alerts.csv)
- kpi_data (from cleaned_kpi_wide.csv)
- enriched_alerts (from enriched_alerts.csv)
- tickets (from extracted_ticket_data.csv)
- kpi_aggregated (from kpi_aggregated_5m.csv)
```

---

## SQL JOINS EXPLAINED

### What is a JOIN?

A JOIN combines data from two tables based on a matching condition. Think of it like matching records in two lists based on a common key.

### LEFT JOIN Used in Task 3A

```
SELECT alerts.*, topology.ip_address, topology.destination_node
FROM alerts
LEFT JOIN topology ON alerts.host = topology.hostname
```

LEFT means: keep all rows from the left table (alerts) even if no match in right table (topology).

Example:

Alerts table:
```
alert_id   host              severity
1          SWITCH-ACC-01     High
2          UNKNOWN-DEVICE    Medium
3          SWITCH-ACC-01     Warning
```

Topology table:
```
hostname          ip_address        destination_node
SWITCH-ACC-01     10.1.1.1          SWITCH-CORE-01
SWITCH-CORE-01    10.1.1.2          ROUTER-MAIN
```

Result of LEFT JOIN:
```
alert_id   host              severity   ip_address   destination_node
1          SWITCH-ACC-01     High       10.1.1.1     SWITCH-CORE-01
2          UNKNOWN-DEVICE    Medium     NULL         NULL
3          SWITCH-ACC-01     Warning    10.1.1.1     SWITCH-CORE-01
```

Note: alert_id 2 stayed in results even though UNKNOWN-DEVICE is not in topology table.

### Other JOIN types not used here:

INNER JOIN: Only rows that match in both tables. Would lose UNKNOWN-DEVICE.
RIGHT JOIN: Keep all from right table. Not needed here.
FULL OUTER JOIN: Keep all from both tables. Not used here.

---

## REST API EXPLAINED

File: api/main.py

A REST API is a way to access data through HTTP requests. Instead of reading CSV files, users make requests like:

```
GET http://localhost:8000/alerts
GET http://localhost:8000/kpi/Cell_Alpha_001
GET http://localhost:8000/anomalies
```

### Endpoints:

```
GET /
Returns information about available endpoints

GET /alerts?limit=50
Returns up to 50 cleaned alerts as JSON
Uses pd.read_csv() to load the CSV file
Uses to_dict(orient='records') to convert to JSON
orient='records' means each row becomes a JSON object

GET /kpi/{cell_name}?limit=100
Returns KPI data for specific cell (e.g., /kpi/Cell_Alpha_001)
Filters dataframe by cell_name
Returns up to 100 records

GET /anomalies
Returns all rows where is_anomaly == True
Shows only unusual measurements

GET /tickets
Returns all trouble tickets

GET /health
Simple check that API is running (used for monitoring)
```

Why REST API?
- Allows external systems to access data
- Better than sharing CSV files directly
- Can filter, limit results
- Standard web interface (HTTP)
- Multiple tools can consume the same data

Running the API:
```
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

---

## DOCKER EXPLAINED

Docker is containerization - packaging code with everything it needs to run.

### Why Docker?

Without Docker:
- Developer A has Python 3.9, runs fine
- Developer B has Python 3.11, breaks
- Production has different PostgreSQL version
- "Works on my machine" problem

With Docker:
- Everything runs in isolated container
- Same Python version for everyone
- Same PostgreSQL version for everyone
- Reproducible everywhere

### Dockerfile Line by Line:

```
FROM python:3.11-slim
- Start with official Python 3.11 image
- 'slim' version is smaller than full version
- All Linux dependencies for Python already there

WORKDIR /app
- Inside container, create /app directory
- All commands after this run in /app

COPY requirements.txt .
- Copy requirements.txt from host to container
- . means current directory (/app)

RUN pip install --no-cache-dir -r requirements.txt
- Install Python packages
- --no-cache-dir saves disk space (don't keep pip cache)

COPY . .
- Copy entire local folder into container /app

RUN mkdir -p output
- Create output directory in container

CMD ["python", "run_pipeline.py"]
- Default command when container starts
- Runs the pipeline script
```

### docker-compose.yml Line by Line:

```yaml
version: '3.8'
- Docker Compose format version

services:
- Define containers to run

  postgres:
  - Service name
  
    image: postgres:16-alpine
    - Use official PostgreSQL 16 image
    - alpine is minimal Linux (small size)
    
    container_name: telco-postgres
    - Friendly name for this container
    
    environment:
    - Set environment variables inside container
      POSTGRES_DB: telco
      - Create database named 'telco' on startup
      POSTGRES_USER: postgres
      - Admin username
      POSTGRES_PASSWORD: postgres
      - Admin password
      
    ports:
      - "5432:5432"
      - Port mapping: host_port:container_port
      - Allows connecting from localhost:5432
      
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - Named volume for persistence
      - Data survives if container stops

  pipeline:
  - Service name
  
    build: .
    - Build image using Dockerfile in current folder
    
    container_name: telco-pipeline
    - Friendly name
    
    depends_on:
      - postgres
    - Don't start until postgres is ready
    
    environment:
    - Pass environment vars to container
      - POSTGRES_HOST=postgres
      - Use 'postgres' hostname (DNS inside Docker network)
      
    volumes:
      - ./data:/app/data
      - Map host ./data to container /app/data
      - Pipeline reads from here
      
      - ./output:/app/output
      - Map host ./output to container /app/output
      - Pipeline writes here
      
    command: python run_pipeline.py
    - Override default CMD from Dockerfile

volumes:
  postgres_data:
  - Define named volume for persistence
```

### Running Commands:

```bash
docker-compose up --build
- Build images and start all services
- Runs in foreground (see output)
- Ctrl+C stops everything

docker-compose down
- Stop and remove all containers
- Volumes persist by default

docker-compose logs pipeline
- View logs from pipeline service

docker exec -it telco-postgres psql -U postgres
- Open PostgreSQL shell in running container
```

---

## TESTING EXPLAINED

File: test_pipeline.py

Tests verify that processing worked correctly.

### Test 1: Alert Host Extraction

```python
def test_alert_host_extraction():
    msg = "Host: SWITCH-ACC-01\r\nSeverity: High"
    assert re.search(r"Host:\s*(\S+)", msg).group(1) == "SWITCH-ACC-01"
```

What it does:
- Create sample message
- Run regex pattern
- Assert (verify) that result is "SWITCH-ACC-01"
- If assertion fails, test fails

Purpose: Ensure regex correctly extracts host names.

### Test 2: KPI Negative Values Removed

```python
def test_kpi_negative_values_removed():
    df = pd.read_csv(OUTPUT / "cleaned_kpi_wide.csv")
    assert (df["4G_DL_THROUGHPUT_MBPS"].dropna() >= 0).all()
```

What it does:
- Load cleaned KPI file
- Check that all throughput values (ignoring NaN) are >= 0
- Assert passes only if all are non-negative

Purpose: Ensure data cleaning removed invalid negative values.

### Test 3: Ticket Cell Extraction

```python
def test_ticket_cell_extraction():
    df = pd.read_csv(OUTPUT / "extracted_ticket_data.csv")
    assert any("Cell_Beta_002" in str(cell) for cell in df["AFFECTED_CELLS"])
```

What it does:
- Load extracted tickets
- Check if at least one row has "Cell_Beta_002" in AFFECTED_CELLS
- Assert passes if found at least one

Purpose: Ensure regex correctly extracts cell names from descriptions.

### Running Tests:

```bash
pytest test_pipeline.py -v
- Run all tests with verbose output
- Shows which tests pass/fail
```

---

## STREAMLIT DASHBOARD EXPLAINED

File: streamlit_app.py

Streamlit is a framework for building interactive dashboards quickly.

### Key Components:

```python
st.set_page_config(page_title="...", layout="wide")
- Set page title and use wide layout

st.title("Telco Data Pipeline Dashboard")
- Large heading

st.sidebar.header("Pipeline Summary")
st.sidebar.metric("Total Alerts", len(alerts))
- Right sidebar with metrics
- Shows: Total Alerts: 15

st.tabs(["Tab1", "Tab2", ...])
- Create tabbed interface
- Users click tabs to switch views

with tab1:
    st.subheader("KPI Trends by Cell")
    - Code inside runs when tab1 is active
    
    col1, col2 = st.columns(2)
    - Split view into 2 columns
    
    with col1:
        fig1 = px.line(kpi, ...)
        - Create line chart with Plotly
        
        st.plotly_chart(fig1, use_container_width=True)
        - Display chart using full column width

st.dataframe(...)
- Display table

st.caption(...)
- Small text at bottom
```

### Running Dashboard:

```bash
streamlit run streamlit_app.py
- Starts dashboard on localhost:8501
- Hot reload (refreshes when code changes)
```

---

## DATA ENGINEERING PROCESS - TRANSFORM RAW TO USEFUL

The entire pipeline follows the data engineering pattern:

### Stage 1: Ingestion (Extract)
Take data from source systems:
- Read JSON from monitoring API
- Read CSV from database exports
- Data is raw, unstructured, may have errors

### Stage 2: Transformation
Clean and reshape data:
- Remove invalid values (negative throughput)
- Parse unstructured text (regex extraction)
- Normalize formats (datetime parsing)
- Pivot long to wide format
- Aggregate to useful time periods
- Enrich with additional context (joins)

### Stage 3: Loading
Store processed data:
- PostgreSQL (permanent storage)
- CSV files (for sharing)
- SQLite (lightweight queries)

### Stage 4: Access
Make data available:
- API (programmatic access)
- Dashboard (visual exploration)
- Raw files (direct access)
- Database (structured queries)

---

## COMMON ISSUES AND SOLUTIONS

### Issue: "Port 5432 already in use"
Solution: PostgreSQL already running or previous container still using port
```bash
docker-compose down -v    (remove all containers and volumes)
docker ps -a              (see all containers)
docker rm container_name  (remove specific container)
```

### Issue: "File not found" errors
Solution: Working directory or paths incorrect
- Check that data folder is at root level
- Check paths use forward slashes / not backslashes \

### Issue: API returns 500 error
Solution: Output files missing or corrupted
- Run pipeline to regenerate output files
- Check permissions on output folder

### Issue: Tests fail
Solution: Data processing didn't work correctly
- Check docker-compose logs for errors
- Verify input data is in /data/ folder
- Check regex patterns are correct

---

## SUMMARY OF KEY CONCEPTS

**ETL**: Extract (read data) -> Transform (clean/process) -> Load (store data)

**Regex**: Pattern matching to extract information from text
- Host:\s*(\S+) means "find Host: followed by whitespace, then capture non-whitespace"

**Pivot**: Convert long format to wide format (denormalize for analysis)

**Aggregation**: Combine many rows into fewer rows (1440 min data -> 288 5-min data)

**Join**: Combine data from two tables based on matching key

**Anomaly Detection**: Find unusual patterns without predefined rules using IsolationForest

**Container**: Isolated environment with code and dependencies

**API**: Network interface to access data programmatically

**Dashboard**: Visual interface to explore data

---

## FILES AND WHAT THEY DO

```
requirements.txt          - Python packages needed
dockerfile                - Instructions to build container image
docker-compose.yml        - Instructions to run multiple containers
run_pipeline.py           - Main data processing script
api/main.py               - REST API endpoints
streamlit_app.py          - Interactive dashboard
test_pipeline.py          - Unit tests
scripts/Telco Data Pipeline.ipynb  - Interactive notebook version
data/                     - Input files
output/                   - Result files
telco.db                  - SQLite database
```

