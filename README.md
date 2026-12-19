# End-to-End Autonomous Driving HD Map QA Pipeline (nuScenes)

A **Data Engineering & Analytics** portfolio project that builds an automated ETL and Data Quality Gatekeeper pipeline, transforming raw, **nested JSON** HD Map files into an analytics-ready **Data Warehouse** using the **Medallion Architecture (Bronze → Silver → Gold)** with Python, Google BigQuery, and Looker Studio.

---

## 🎯 Problem Statement
The raw autonomous driving dataset consists of 4 city-level HD Map JSON files (`boston-seaport.json`, `singapore-hollandvillage.json`, `singapore-onenorth.json`, and `singapore-queenstown.json`) from the nuScenes Map Expansion Pack (v1.3) with several data engineering and quality challenges:
1. **Deeply Nested Relational JSON:** Geometry primitives (`node`, `line`, `polygon`) and road-surface layers (`stop_line`, `ped_crossing`, `lane_divider`, `road_divider`, `road_segment`, `walkway`, `carpark_area`) are linked via nested token arrays rather than flat tables.
2. **Implicit Polygon Closure:** Almost all polygons (17,696 of 17,699) do not repeat the starting node at the end of `exterior_node_tokens`, requiring QA rules to be calibrated to source-system specifications to avoid false positives.
3. **Geometry & Referential Integrity Risks:** Broken geometry (degenerate lines/polygons with too few nodes) or orphaned token references can silently break downstream HD mapping and autonomous driving models.

---

## 🏗️ Pipeline Architecture
```text
Raw Nested JSON (Local / nuScenes v1.3)
   │
   ▼  (Python: Pandas Flattening, Geometry & Topology QA Checks)
Silver Layer (Parquet Files + QA Defect Report)
   │
   ▼  (BigQuery Load & SQL Transformation)
Gold Layer (Clustered City-Level QA Summary & Feature Inventory)
   │
   ▼  (BI / Data Visualization)
Looker Studio QA Dashboard (KPI Scorecards, Feature Inventory & City Breakdown)
```

---

## 🛠️ Tech Stack
- **Programming Language:** Python 3.x (Pandas, PyArrow, `uv`)
- **Data Warehouse:** Google BigQuery
- **BI & Visualization:** Looker Studio
- **Storage Format:** Apache Parquet (optimized for size and read performance)
- **Methodology:** Medallion Architecture & Automated Data Quality Gatekeeping

---

## 📂 Repository Structure
```text
nuscenes-hdmap-qa-pipeline/
├── data/                        # Place the 4 raw nuScenes JSON files here
├── docs/
│   └── dashboard_preview.png    # Looker Studio QA dashboard screenshot
├── output_parquet/              # Cleaned Parquet files & QA report (Silver Layer)
├── scripts/
│   ├── inspect_map.py           # Exploratory script for JSON layer keys & counts
│   └── etl_qa_pipeline.py       # Python script for flattening, QA checks & Parquet export
├── sql/
│   └── 01_gold_qa_summary.sql   # BigQuery query to build the Gold Layer table
├── .gitignore                   # Excludes raw .json, .zip, and generated .parquet files
└── README.md                    # Project documentation
```

---

## 🚀 How to Run the Pipeline Locally
1. Clone this repository:
   ```bash
   git clone [https://github.com/nurullitahs/nuscenes-hdmap-qa-pipeline.git](https://github.com/nurullitahs/nuscenes-hdmap-qa-pipeline.git)
   cd nuscenes-hdmap-qa-pipeline
   ```
2. Install the required dependencies (or run directly with `uv`):
   ```bash
   pip install pandas pyarrow
   ```
3. Ensure the four nuScenes Map Expansion v1.3 `.json` files are placed inside the `data/` folder, then inspect and run the ETL + QA script:
   ```bash
   uv run scripts/inspect_map.py
   uv run --with pandas --with pyarrow scripts/etl_qa_pipeline.py
   ```
4. The cleaned `.parquet` output files and `qa_defect_report.parquet` will be automatically saved in the `output_parquet/` folder, ready to be uploaded to Google Cloud Storage (GCS) or BigQuery.

---

## 📈 QA Dashboard (Looker Studio)
An interactive dashboard connected directly to BigQuery Gold tables (`gold_city_qa_summary` and `qa_defect_report`) visualizes total map features, overall polygon pass rate, and city-level defect isolation.

![nuScenes HD Map QA Dashboard](docs/dashboard_preview.png)

### City-Level Polygon QA Summary
| City | Total Features | Total Polygons | Avg Nodes / Poly | Degenerate Polygons | Pass Rate (%) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `boston-seaport` | 3,667 | 6,504 | 11.14 | 0 | 100.00% |
| `singapore-onenorth` | 2,740 | 4,886 | 13.85 | 1 | 99.98% |
| `singapore-queenstown` | 1,698 | 3,569 | 12.34 | 0 | 100.00% |
| `singapore-hollandvillage` | 1,320 | 2,738 | 11.63 | 0 | 100.00% |

**Key Analytical Takeaways:**
- **High Overall Data Quality:** Across the 4 mapped districts, the pipeline recorded a **99.99% average polygon pass rate** with **0 orphaned token references**.
- **Defect Isolated to Highest-Complexity District:** The single `degenerate_polygon` defect occurred in **`singapore-onenorth`**, which also exhibits the highest average geometric complexity (**13.85 nodes per polygon**).
- **Scale Leader:** **`boston-seaport`** holds the largest inventory (**3,667 total features** and **6,504 polygons**) while maintaining a **100% pass rate**.

---

## 📊 Validation & Optimization Results
| Metric | Value | Technical Notes |
| :--- | :--- | :--- |
| **Total Records Processed** | 130,864 nodes / 16,410 lines / 17,699 polygons / 9,425 features | Processed across 4 cities (Boston & 3 Singapore districts) |
| **Gold Table Polygons** | 17,697 polygons | Reflected in `gold_city_qa_summary` and Looker Studio KPI scorecard |
| **Referential Integrity** | 0 orphaned or missing refs | 100% valid `node_token`, `line_token`, and `polygon_token` links |
| **Geometry Defects Found** | 1 `degenerate_polygon` | Isolated in `singapore-onenorth` (fewer than 3 exterior nodes) |
| **Average Pass Rate** | 99.99% | Across all 4 mapped districts |
| **Query Optimization** | Clustering | `gold_city_qa_summary` is clustered by `city` to reduce bytes scanned and query costs in BigQuery |

---

## 👤 Contributor
Created by **Nurullita Hidayah** — *Aspiring Data Engineer*
[LinkedIn](https://www.linkedin.com/in/nurullitahs/) | [GitHub](https://github.com/nurullitahs/)
