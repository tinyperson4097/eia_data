# EIA Electricity Data Analysis

Analysis of EIA electricity sales, revenue, customer counts, and retail prices for Virginia utilities (2007-2024).

## Overview

This project processes raw EIA (Energy Information Administration) data to analyze relationships between electricity sales growth and retail price changes. All data is processed with both nominal and inflation-adjusted (real) values using CPI-U indices chained to base year 1982-1984=100.

## Data Flow

```
Excel files (f*/table*.xls)
         ↓
    [join_master_list.py]
         ↓
    combined_eia_data_VA.csv + inflation.csv
         ↓
    [prepare_analysis_data.py]
         ↓
    analysis_data_long.csv
         ↓
    ┌─────────┬──────────┬──────────┐
    ↓         ↓          ↓          ↓
[analyze] [calculate] [compare]
    ↓         ↓          ↓
  PNGs     CSV       PNGs+CSV
```

## Quick Start

Run scripts in order:

```bash
# 1. Combine all raw EIA data
python join_master_list.py

# 2. Transform and calculate inflation adjustments
python prepare_analysis_data.py

# 3. Run analyses
python analyze_sales_vs_rates.py
python calculate_total_change.py
python compare_investor_owned.py
```

---

## Scripts

### 1. convert_eia_tables.py

**Purpose:** Converts raw EIA Excel files to clean CSV format

**What it does:**
- Auto-detects header rows in variable EIA formats
- Normalizes entity names (e.g., "City of Richmond" → "Richmond")
- Standardizes ownership types (Municipal, State, Public → "Public")
- Handles tables 6-10 (residential, commercial, industrial, transportation, all sectors)

**Input files:**
- Excel files in folders named `f*` (e.g., `f8612007`, `f8612023`)
- Looks for `table6.xls`, `table7.xls`, `table8.xls`, `table9.xls`, `table10.xls`

**Output files:**
- None directly (utility module used by other scripts)

**How to run:**
```bash
# Standalone demo
python convert_eia_tables.py

# Or specify directory
python convert_eia_tables.py /Users/felicia/Desktop/eia/f8612007
```

**Notes:** This is primarily a utility script. Functions are imported by `join_master_list.py`.

---

### 2. join_master_list.py

**Purpose:** Combines all years of EIA data into single wide-format dataset

**What it does:**
- Creates master list of all unique entities across years
- Uses LEFT JOIN to prevent row explosion
- Renames columns with `{year}_{sector}_{metric}` format
- Filters for Virginia (VA) utilities only
- Saves checkpoints after each year

**Input files:**
- All folders starting with `f*` in base directory
- Excel tables 6-10 in each folder

**Output files:**
- **`combined_eia_data_VA.csv`** - Wide format with ~1,000+ columns
  - Example columns: `2007_res_Sales (megawatthours)`, `2008_res_Revenue (thousand dollars)`
- **`checkpoint_year_YYYY.csv`** - Progress checkpoints for each year

**How to run:**
```bash
python join_master_list.py
```

**Configuration:** Edit lines 179-183 to change:
```python
result = process_with_master_list(
    base_dir='/Users/felicia/Desktop/eia',
    output_path='/Users/felicia/Desktop/eia/combined_eia_data_VA.csv',
    state_filter='VA'  # Change to 'MD', 'NC', etc., or None for all states
)
```

**Output dimensions:** ~50 entities × ~1,000 columns (18 years × 5 sectors × 7 metrics)

---

### 3. prepare_analysis_data.py

**Purpose:** Transforms data to long format and calculates inflation adjustments

**What it does:**
- Converts wide format to long format (one row per entity-year-sector)
- Loads CPI-U data from `inflation.csv` (1982-1984=100 base)
- Calculates inflation-adjusted (real) values
- Computes year-over-year growth rates (nominal and real)
- Creates 4 versions of each metric:
  - Nominal value
  - Real (inflation-adjusted) value
  - Nominal percent change
  - Real percent change

**Input files:**
- **`combined_eia_data_VA.csv`** (from join_master_list.py)
- **`inflation.csv`** - CPI-U annual averages from BLS

**Output files:**
- **`analysis_data_long.csv`** - Long format with columns:
  - **Entity identifiers:** Entity, State, Class of Ownership, Entity_normalized, Ownership_normalized, sector, year
  - **Metrics (4 versions each):**
    - `customers_nominal`, `customers_real`, `customers_pct_change_nominal`, `customers_pct_change_real`
    - `revenue_nominal`, `revenue_real`, `revenue_pct_change_nominal`, `revenue_pct_change_real`
    - `sales_nominal`, `sales_real`, `sales_pct_change_nominal`, `sales_pct_change_real`
    - `price_nominal`, `price_real`, `price_pct_change_nominal`, `price_pct_change_real`
  - **Inflation data:** `cpi`, `inflation_rate`

**How to run:**
```bash
python prepare_analysis_data.py
```

**Configuration:** Edit lines 263-267:
```python
df = prepare_analysis_data(
    input_csv='/Users/felicia/Desktop/eia/combined_eia_data_VA.csv',
    output_csv='/Users/felicia/Desktop/eia/analysis_data_long.csv',
    inflation_csv='/Users/felicia/Desktop/eia/inflation.csv'
)
```

**Output dimensions:** ~4,500 rows (50 entities × 18 years × 5 sectors)

**Inflation adjustment methodology:**
- Source: BLS CPI-U (Consumer Price Index for All Urban Consumers)
- Base: 1982-1984 = 100 (chained)
- Formula: `real_value = nominal_value × (CPI_2024 / CPI_year)`
- Adjusted: Revenue, Price (dollar values)
- Not adjusted: Sales, Customers (quantities)

---

### 4. analyze_sales_vs_rates.py

**Purpose:** Correlation analysis and visualizations of sales vs. price relationships

**What it does:**
- Calculates correlation between sales growth and price changes
- Performs linear regression (slope, R², p-values)
- Creates scatter plots with trend lines
- Generates time series by ownership type and sector
- Analyzes both nominal and real (inflation-adjusted) values

**Input files:**
- **`analysis_data_long.csv`** (from prepare_analysis_data.py)

**Output files:**
Creates **`analysis_output/`** directory with:
- **`1_correlation_overall.png`** - Scatter plots (nominal & real)
- **`1_correlation_by_sector.png`** - 6 sector-specific scatter plots
- **`2_timeseries_{ownership_type}.png`** - Dual-axis time series
- **`2_growth_rates_by_ownership.png`** - Growth rate comparisons
- **`5_sector_comparison_results.csv`** - Statistical results table
- **`5_timeseries_by_sector.png`** - Sector-level time series

**How to run:**
```bash
python analyze_sales_vs_rates.py
```

**Configuration:** Edit lines 377-381:
```python
df = load_data('/Users/felicia/Desktop/eia/analysis_data_long.csv')
output_dir = '/Users/felicia/Desktop/eia/analysis_output'
```

**Analyses performed:**
1. **Correlation Analysis:** Overall and by-sector correlations between sales growth and price changes
2. **Time Series by Ownership:** Investor-owned vs. Cooperative vs. Public utilities
3. **Sector Comparison:** Residential, commercial, industrial, transportation, and all sectors

---

### 5. calculate_total_change.py

**Purpose:** Calculate total change from 2007 to 2024 for each utility-sector

**What it does:**
- Filters data to 2007 and 2024 only
- Calculates 4 change metrics per variable:
  - Nominal unit change (e.g., +5,000 MWh)
  - Nominal percent change (e.g., +15.3%)
  - Real unit change (inflation-adjusted)
  - Real percent change (inflation-adjusted)
- Computes total inflation rate over period

**Input files:**
- **`analysis_data_long.csv`** (from prepare_analysis_data.py)

**Output files:**
- **`total_change_2007_2024.csv`** - Contains for each utility-sector:
  - 2007 values (nominal & real)
  - 2024 values (nominal & real)
  - Unit changes
  - Percent changes
  - For all 4 variables: customers, revenue, sales, price
  - CPI values and total inflation rate

**How to run:**
```bash
python calculate_total_change.py
```

**Configuration:** Edit lines 177-180:
```python
df = calculate_total_change(
    input_csv='/Users/felicia/Desktop/eia/analysis_data_long.csv',
    output_csv='/Users/felicia/Desktop/eia/total_change_2007_2024.csv'
)
```

**Output columns (per variable):**
- `{var}_2007_nominal`, `{var}_2024_nominal`
- `{var}_2007_real`, `{var}_2024_real`
- `{var}_nominal_unit_change`, `{var}_nominal_pct_change`
- `{var}_real_unit_change`, `{var}_real_pct_change`

---

### 6. compare_investor_owned.py

**Purpose:** Compare specific investor-owned utilities in Virginia

**What it does:**
- Filters for three investor-owned utilities:
  - Virginia Electric and Power Company (Dominion)
  - Appalachian Power Company
  - Kentucky utilities
- Creates scatter plots with each utility labeled separately
- Generates time series comparisons
- Calculates correlation and regression statistics by utility

**Input files:**
- **`analysis_data_long.csv`** (from prepare_analysis_data.py)

**Output files:**
Creates **`analysis_output/`** directory with:
- **`investor_owned_scatter_real.png`** - Real value scatter plots
- **`investor_owned_scatter_nominal.png`** - Nominal value scatter plots
- **`investor_owned_scatter_by_sector.png`** - All sectors separately
- **`investor_owned_timeseries_{sector}_real.png`** - Time series (real)
- **`investor_owned_timeseries_{sector}_nominal.png`** - Time series (nominal)
- **`investor_owned_dual_axis_{sector}_real.png`** - Sales vs price dual-axis
- **`investor_owned_dual_axis_{sector}_nominal.png`** - Sales vs price dual-axis
- **`investor_owned_comparison.csv`** - Statistical comparison table

**How to run:**
```bash
python compare_investor_owned.py
```

**Configuration:** Edit line 412:
```python
df = load_and_filter_data('/Users/felicia/Desktop/eia/analysis_data_long.csv')
```

**Utilities compared:**
- Virginia Electric and Power (Dominion Energy)
- Appalachian Power
- Kentucky Power/Utilities

---

## File Descriptions

### Input Files

| File | Description | Source |
|------|-------------|--------|
| `f*/table6.xls` | Residential sector data | EIA Form 861 |
| `f*/table7.xls` | Commercial sector data | EIA Form 861 |
| `f*/table8.xls` | Industrial sector data | EIA Form 861 |
| `f*/table9.xls` | Transportation sector data | EIA Form 861 |
| `f*/table10.xls` | All sectors combined | EIA Form 861 |
| `inflation.csv` | CPI-U annual averages (1982-84=100) | BLS |

### Intermediate Files

| File | Rows | Columns | Description |
|------|------|---------|-------------|
| `combined_eia_data_VA.csv` | ~50 | ~1,000 | Wide format, all years combined |
| `checkpoint_year_YYYY.csv` | ~50 | varies | Progress checkpoints |

### Output Files

| File | Rows | Columns | Description |
|------|------|---------|-------------|
| `analysis_data_long.csv` | ~4,500 | 28 | Long format with inflation adjustments |
| `total_change_2007_2024.csv` | ~250 | 35 | 2007-2024 total changes |

### Analysis Output Files

Located in `analysis_output/`:
- **15 PNG files** - Visualizations from analyze_sales_vs_rates.py
- **14 PNG files** - Visualizations from compare_investor_owned.py
- **2 CSV files** - Statistical results tables

---

## Data Dictionary

### Sectors
- **res** - Residential
- **comm** - Commercial
- **ind** - Industrial
- **transp** - Transportation
- **all** - All sectors combined

### Metrics
- **Number of Consumers** - Customer count
- **Revenue (thousand dollars)** - Total revenue in thousands
- **Sales (megawatthours)** - Total electricity sales in MWh
- **Average Retail Price (c/kWh)** - Cents per kilowatt-hour

### Ownership Types
- **Investor Owned** - For-profit utilities
- **Cooperative** - Member-owned cooperatives
- **Public** - Municipal, state, or federal utilities

### Value Types
- **nominal** - Actual dollar values (not adjusted for inflation)
- **real** - Inflation-adjusted to 2024 dollars using CPI-U
- **pct_change_nominal** - Year-over-year percent change (nominal)
- **pct_change_real** - Year-over-year percent change (real)

---

## Requirements

```bash
pip install pandas numpy matplotlib seaborn scipy openpyxl
```

### Python Packages
- **pandas** - Data manipulation
- **numpy** - Numerical operations
- **matplotlib** - Plotting
- **seaborn** - Statistical visualizations
- **scipy** - Statistical analysis
- **openpyxl** - Excel file reading

---

## Notes

### Inflation Adjustment
- All real (inflation-adjusted) values use CPI-U from BLS
- Base year: 1982-1984 = 100 (chained indices)
- Adjustment year: 2024 (most recent available)
- Only revenue and price are adjusted (quantities like sales/customers are not)

### Entity Name Normalization
- "City of Richmond" → "Richmond"
- "Richmond - (VA)" → "Richmond"
- "Mecklenburg Electric Coop, Inc" → "Mecklenburg Electric Cooperative"

### Ownership Normalization
- Municipal, State → "Public"
- Investor Owned remains "Investor Owned"
- Cooperative remains "Cooperative"

### Missing Data
- Growth rates are NaN for first year of each entity-sector (no prior year)
- Some utilities don't report all sectors
- CPI data available 1913-2024

---

## Troubleshooting

**Missing f* folders:**
- Ensure all folders like `f8612007`, `f8612008`, ..., `f8612024` exist
- Each folder should contain `table6.xls` through `table10.xls`

**Missing inflation.csv:**
- Download CPI-U data from BLS
- Format: Year, Jan, Feb, ..., Dec, Avg columns

**Memory issues:**
- Use state filtering: `state_filter='VA'` in join_master_list.py
- Process one state at a time for large datasets

**Encoding errors:**
- Excel files should be .xls or .xlsx format
- Ensure openpyxl is installed for .xlsx support

---

## Contact

For questions about EIA data: https://www.eia.gov/electricity/data/eia861/

For questions about CPI data: https://www.bls.gov/cpi/

---

## License

Data sources:
- EIA Form 861: Public domain (U.S. government)
- CPI-U: Public domain (U.S. Bureau of Labor Statistics)

Code: MIT License
