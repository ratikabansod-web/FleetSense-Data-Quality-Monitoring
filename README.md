# FleetSense – Data Quality Monitoring and Analytics Platform

## Project Overview

FleetSense is a data engineering and analytics project that processes NYC Yellow Taxi trip data, validates data quality, identifies problematic records, and generates analytical datasets for visualization.

The project demonstrates a batch data pipeline using Python, PyArrow, DuckDB, and Streamlit, with Power BI exports for business intelligence reporting.

## Key Features

- **Data Ingestion:** Reads large Parquet datasets using PyArrow.
- **Data Validation:** Checks missing values, invalid amounts, trip distances, timestamps, and other data quality conditions.
- **Data Quarantine:** Separates records that fail critical validation rules.
- **Data Processing:** Uses DuckDB to query and process large datasets efficiently.
- **Power BI Integration:** Exports summary CSV files for business reporting.
- **Interactive Dashboard:** Uses Streamlit to explore trip analytics and data quality metrics.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | Pandas, PyArrow |
| Query Engine | DuckDB |
| Data Storage | Parquet, CSV |
| Dashboard | Streamlit, Plotly |
| Business Intelligence | Power BI |
| Version Control | Git, GitHub |

## Project Architecture

```text
NYC Yellow Taxi Parquet Dataset
              |
              v
       Data Ingestion
          (PyArrow)
              |
              v
       Data Validation
          (DuckDB)
              |
       +------+------+
       |             |
       v             v
 Validated Data   Quarantined Data
       |
       v
 Analytical Processing
       |
       +------------------+
       |                  |
       v                  v
 Power BI Exports    Streamlit Dashboard
```

## Dataset

The project uses the NYC Yellow Taxi trip dataset for September 2026.

- Source format: Parquet
- Total source records: 3,876,044
- Total columns: 21

The original dataset is not included in this repository because of its size.

## Data Validation Results

The initial validation run produced:

| Metric | Records |
|---|---:|
| Total source records | 3,876,044 |
| September records | 3,876,022 |
| Validated records | 3,876,004 |
| Quarantined records | 18 |
| Out-of-period records | 22 |

Records are classified using the implemented validation rules. Some non-critical quality issues are flagged for investigation rather than automatically discarded.

## Project Structure

```text
FleetSense/
├── dashboard/
│   └── app.py
├── data/
│   ├── raw/
│   ├── processed/
│   ├── quarantine/
│   └── powerbi/
├── src/
│   ├── ingestion/
│   │   └── ingest.py
│   ├── validation/
│   │   └── validate.py
│   └── analytics/
│       └── export_powerbi.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/ratikabansod-web/FleetSense-Data-Quality-Monitoring.git
cd FleetSense
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add the source dataset

Download the NYC Yellow Taxi September 2026 Parquet dataset and place it at:

```text
data/raw/yellow_tripdata_2026-09.parquet
```

### 5. Run data ingestion

```bash
python -m src.ingestion.ingest
```

### 6. Run data validation

```bash
python -m src.validation.validate
```

### 7. Generate Power BI datasets

```bash
python -m src.analytics.export_powerbi
```

### 8. Launch the Streamlit dashboard

```bash
streamlit run dashboard/app.py
```

## Power BI Reports

The analytics pipeline exports the following datasets:

- Daily trip summary
- Hourly trip summary
- Payment summary
- Fare distribution
- Data quality summary
- Quarantine summary

These CSV files can be imported into Power BI Desktop to build interactive reports.

## Live Application

**Public Dashboard:** https://fleetsense-data-quality-monitoring.streamlit.app/

**GitHub Repository:** https://github.com/ratikabansod-web/FleetSense-Data-Quality-Monitoring

## Individual Contribution

I worked on the project implementation, including environment setup, data ingestion, data profiling, validation logic, quarantine handling, analytical exports, and dashboard development.

## Future Enhancements

- Automate data ingestion and validation.
- Add scheduled pipeline execution.
- Improve monitoring and alerting.
- Integrate cloud storage.
- Add advanced monitoring and cloud-based deployment enhancements.

---

**Project:** FleetSense – Data Quality Monitoring and Analytics Platform  
**Domain:** Data Engineering and Analytics  
**Status:** Deployed and publicly accessible
