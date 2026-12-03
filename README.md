# Dashboard Persediaan & Forecasting

Undergraduate thesis (skripsi) project: an inventory dashboard with daily sales forecasting for an
apparel retailer. Raw stock and sales CSVs are loaded into a SQLite star-schema data warehouse, and a
Streamlit app shows inventory KPIs, a linear-regression forecast, and reorder-point / EOQ calculations
per SKU.

## Data flow

```
StockData.csv ──► extract_transform_load.py ──► dw_persediaan.db ──► dashboard.py (Streamlit)
                  (clean, build star schema)     (Fact_Inventory +      ├─ KPI tab
                                                  4 dimensions)         ├─ Forecasting tab
                                                                        └─ EOQ / ROP / Safety Stock tab
```

The sales data is derived from the stock file (transaction type `Sale`), so the ETL only needs the stock CSV.

## Setup

Requires Python 3.11+ (developed on 3.13).

```bash
python -m venv .venv
.venv\Scripts\activate          # Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
```

## Run

1. Build the database. It is not stored in git, so do this after every fresh clone.
   ```bash
   python extract_transform_load.py StockData.csv
   ```
   Optional second argument: output database path. The ETL prints a data-quality report
   (rows read, duplicates removed, missing values, rows dropped).
2. Start the dashboard:
   ```bash
   streamlit run dashboard.py
   ```
3. Explore the data and evaluate the forecasting model (optional):
   ```bash
   jupyter notebook notebooks/01_eda.ipynb
   jupyter notebook notebooks/02_forecasting_evaluation.ipynb
   ```

## Project layout

| File                                        | Role                                                                                  |
| ------------------------------------------- | ------------------------------------------------------------------------------------- |
| `extract_transform_load.py`                 | ETL: cleans the raw CSV and rebuilds `dw_persediaan.db` (drops and recreates tables)  |
| `sql/star_schema.sql`                       | Star schema DDL (4 dimensions + `Fact_Inventory`), run by the ETL script              |
| `sql/sales_transactions.sql`                | Sale rows joined to their dimensions, loaded by `data_access.read_sales`              |
| `sql/stock_movements.sql`                   | Stock In/Out rows with balance, loaded by `data_access.read_stock`                    |
| `dashboard.py`                              | Streamlit entry point: sidebar filters, data loading, tab wiring                      |
| `dashboard_tabs.py`                         | The three tab bodies (`render_kpi`, `render_forecast`, `render_eoq`)                  |
| `inventory_calculations.py`                 | Safety stock, ROP, EOQ, deadstock and KPI calculations (no Streamlit)                 |
| `forecasting_model.py`                      | Linear regression, error metrics, time-based holdout backtest                         |
| `data_access.py`                            | Runs the `sql/` queries (`read_sales`, `read_stock`) for the dashboard and notebooks  |
| `config.py`                                 | Paths, color palette, z-score table, default SKU                                      |
| `dashboard_components.py`                   | Number formatting, KPI card, chart styling                                            |
| `dashboard_style.css`                       | Theme (palette values are filled in from `config.py`)                                 |
| `notebooks/01_eda.ipynb`                    | EDA: trend, weekly pattern, categories, demand sparsity (Syntetos-Boylan), stock      |
| `notebooks/02_forecasting_evaluation.ipynb` | Holdout evaluation of linear regression (scikit-learn)                                |
| `data_olahan/`                              | Notebook evaluation tables (not in git; rerun the notebook to rebuild)                |
| `archive/`                                  | Alternate raw CSVs and `data_olahan_lama/` (outputs of an earlier preprocessing step) |
| `referensi/`                                | Journal articles used as thesis references                                            |

## Data files

`StockData.csv` (in the project root) and `archive/StockData1.csv` hold the same records in two
versions, and `archive/DataPenjualan.csv` / `archive/DataPenjualan1.csv` are the matching sales files. The `1` files are clean (50,000 stock rows, no blanks or duplicates). The
others have 921 duplicate rows and about 1,380 rows with a blank date, category, item name or
quantity. The ETL repairs what it can and drops the rest, so loading the dirty file gives roughly
2% fewer rows than the clean one. Pick the file that matches your intent when running the ETL.

`archive/data_olahan_lama/` holds star-schema, KPI and preprocessing-report exports from an earlier
preprocessing step that is no longer in the repo. They were built from the clean 50,000-row file with
an older schema (`Fact_StockMovement` rather than `Fact_Inventory`). Nothing reads them, and current
code cannot rebuild them; they are kept as a record.

## Forecasting model

The dashboard fits a linear trend (`numpy.polyfit`, degree 1) on the selected SKU's daily sales for the
selected date range and extrapolates it for the chosen horizon. The MAE, RMSE and MASE in the
Forecasting tab come from a holdout backtest (`backtest_linear`): a second model is fit on all but the
last `H` days (`H` = the chosen horizon), forecasts those `H` days, and is scored against actual sales.
The forecast itself is still fit on all the data. If the history is not longer than `H`, no metrics are shown.

The notebook does the same evaluation for every SKU with scikit-learn's `LinearRegression` on the day
index (`train_test_split(..., shuffle=False)`, last 30 days as test). It checks that the sklearn fit
matches `fit_linear()` exactly, so its accuracy figures apply to the dashboard's model.

Sales are sparse: a typical SKU sells on about 5% of days. Across 292 SKUs with at least 30 selling
days, the median test MAE is 0.190, RMSE 0.386 and MASE 1.089; 117 SKUs have MASE below 1.
Intermittent-demand methods (Croston, SBA) are the natural next step.
