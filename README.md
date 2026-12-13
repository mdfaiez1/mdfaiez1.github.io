# Mohammad Faiez – Data Analyst Portfolio

Live site: https://USERNAME.github.io

Five case studies. Each page covers the business question, the data, the method, the analysis step by step, findings and recommendations, with the code and data to download.

| Case study | Tools | Data |
|---|---|---|
| [Dubai Property Sales 2026](projects/dubai-property.html) | SQL (DuckDB), Python | Real Dubai Land Department data, 149,150 sales |
| [Hotel Cancellations Dashboard](projects/hotel-cancellations.html) | Advanced Excel | Real public data (Antonio, Almeida & Nunes, 2019) |
| [Revenue Drop & Funnel Diagnostics](projects/revenue-drop.html) | SQL (DuckDB), Python | Synthetic e-commerce data (generator included) |
| [Membership Churn & Early Warning](projects/membership-churn.html) | Python, scikit-learn | Synthetic membership data (generator included) |
| [Retail Margin Leak Audit](projects/retail-margin.html) | Python, DAX / Power BI model | Synthetic retail data (generator included) |

## MSc projects (University of Birmingham, 2025)
| Project | Tools |
|---|---|
| [Retail Customer Segmentation](projects/uni-segmentation.html) | R: t-test, factor analysis, k-means |
| [Job-Change Prediction](projects/uni-job-change.html) | R: logistic regression, Random Forest |
| [Operations Analytics in Excel](projects/uni-operations.html) | Excel, Solver, VBA, simulation |
| [Stadium Build Project Review](projects/uni-stadium.html) | Project simulation, earned value, risk log |

Each project folder in `files/` has the full report as a PDF. Certifications are on [certifications.html](certifications.html), grouped by skill.

## Reproduce an analysis
1. `pip install pandas matplotlib duckdb scikit-learn`
2. In a project's `files/` folder, unzip the data (or run `generate_data.py`) into a `data/` folder.
3. Open the notebook, or run the SQL in `analysis.sql` with DuckDB.

## Folders
- `projects/` – one page per case study and MSc project
- `certifications.html` – certificates grouped into technical, data science and AI, and business skills
- `assets/img/` – charts, screenshots and diagrams
- `files/` – SQL, DAX, notebooks, scripts, the Excel workbook and datasets


Contact: md_faiez@icloud.com · linkedin.com/in/mdfaiez
