#!/usr/bin/env python3
"""
Prepare data for sales vs. retail price analysis.
Transforms wide format to long format and calculates growth rates.
"""

import pandas as pd
import numpy as np


def load_cpi_data(inflation_csv='inflation.csv'):
    """
    Load CPI data from inflation.csv file.

    Args:
        inflation_csv (str): Path to inflation.csv file

    Returns:
        dict: Dictionary mapping year to annual average CPI value
    """
    print(f"Loading CPI data from {inflation_csv}...")

    # Read the inflation CSV
    df_cpi = pd.read_csv(inflation_csv)

    # Create dictionary mapping year to annual average CPI
    # The 'Avg' column contains the annual average values
    cpi_dict = {}

    for _, row in df_cpi.iterrows():
        year = row['Year']
        avg_cpi = row['Avg']

        # Skip rows with non-numeric year or avg values
        try:
            year_int = int(year)
            avg_float = float(avg_cpi)
            cpi_dict[year_int] = avg_float
        except (ValueError, TypeError):
            continue

    print(f"Loaded CPI data for {len(cpi_dict)} years ({min(cpi_dict.keys())}-{max(cpi_dict.keys())})")
    print(f"CPI base year: 1982-1984 = 100")

    return cpi_dict


def prepare_analysis_data(input_csv='combined_eia_data_VA.csv',
                          output_csv='analysis_data_long.csv',
                          inflation_csv='inflation.csv'):
    """
    Transform wide format data to long format and calculate growth rates.

    Creates 4 versions of each metric (Revenue, Customers, Sales, Price):
    1. Nominal value
    2. Real value (inflation-adjusted to 2024 dollars)
    3. Nominal percent change (year-over-year growth rate)
    4. Real percent change (inflation-adjusted growth rate)

    Args:
        input_csv (str): Path to combined EIA data
        output_csv (str): Path for output CSV
        inflation_csv (str): Path to inflation.csv with CPI data
    """

    print("Loading data...")
    df = pd.read_csv(input_csv)

    # Load CPI data from inflation.csv
    CPI_DATA = load_cpi_data(inflation_csv)

    print(f"Loaded {len(df)} rows, {len(df.columns)} columns")

    # Get join columns
    join_cols = ['Entity', 'State', 'Class of Ownership',
                'Entity_normalized', 'Ownership_normalized']

    # Extract year-sector-metric data
    data_cols = [col for col in df.columns if col not in join_cols]

    print(f"\nFound {len(data_cols)} data columns")
    print(f"Sample columns: {data_cols[:5]}")

    print("\nTransforming to long format...")

    # Parse column names to extract year, sector, and metric
    records = []

    for _, row in df.iterrows():
        entity_info = {col: row[col] for col in join_cols}

        # Group columns by year-sector
        year_sector_data = {}

        for col in data_cols:
            # Column format: YYYY_SECTOR_MetricName
            parts = col.split('_')
            if len(parts) >= 3:
                year = parts[0]
                sector = parts[1]
                metric = '_'.join(parts[2:])  # Metric might have underscores

                key = (year, sector)
                if key not in year_sector_data:
                    year_sector_data[key] = {}

                year_sector_data[key][metric] = row[col]

        # Create records
        for (year, sector), metrics in year_sector_data.items():
            record = entity_info.copy()
            record['year'] = int(year)
            record['sector'] = sector

            # Add metrics (convert to float, default to NaN if missing)
            # Handle variations in column names across different years

            # Customers - consistent across all years
            record['customers_nominal'] = metrics.get('Number of Consumers', np.nan)

            # Revenue - two possible names
            revenue = metrics.get('Revenue (thousand dollars)')
            if pd.isna(revenue) or revenue is None:
                revenue = metrics.get('(thousand dollars)')  # 2008-2010 format
            record['revenue_nominal'] = revenue if revenue is not None else np.nan

            # Sales - consistent across all years
            record['sales_nominal'] = metrics.get('Sales (megawatthours)', np.nan)

            # Price - three possible names
            price = metrics.get('Average Retail Price (c/kWh)')  # 2011+ format
            if pd.isna(price) or price is None:
                price = metrics.get('Retail Price')  # 2007 format
            if pd.isna(price) or price is None:
                price = metrics.get('(cents/kWh)')  # 2008-2010 format
            record['price_nominal'] = price if price is not None else np.nan

            records.append(record)

    # Create long dataframe
    df_long = pd.DataFrame(records)

    print(f"Created long format: {len(df_long)} rows")

    # Check data types before conversion
    print("\nData types before conversion:")
    print(df_long[['customers_nominal', 'revenue_nominal', 'sales_nominal', 'price_nominal']].dtypes)

    print("\nSample values:")
    print(df_long[['year', 'sector', 'customers_nominal', 'revenue_nominal',
                   'sales_nominal', 'price_nominal']].head(10))

    # Convert numeric columns to float (handle any string values)
    print("\nConverting to numeric types...")
    numeric_cols = ['customers_nominal', 'revenue_nominal', 'sales_nominal', 'price_nominal']
    for col in numeric_cols:
        df_long[col] = pd.to_numeric(df_long[col], errors='coerce')

    print("\nData types after conversion:")
    print(df_long[numeric_cols].dtypes)
    print(f"\nMissing values per column:")
    print(df_long[numeric_cols].isna().sum())

    # Add CPI and calculate real (inflation-adjusted) values
    print("\nCalculating inflation-adjusted values...")
    print("-" * 70)
    print("INFLATION ADJUSTMENT METHODOLOGY:")
    print("  - Using CPI-U (Consumer Price Index for All Urban Consumers)")
    print("  - Source: U.S. Bureau of Labor Statistics via inflation.csv")
    print("  - CPI base year (chained): 1982-1984 = 100")

    # Determine the most recent year in the CPI data for adjustment
    max_year = max(CPI_DATA.keys())
    base_cpi = CPI_DATA[max_year]

    print(f"  - Adjustment base year: {max_year} (CPI = {base_cpi:.3f})")
    print(f"  - Formula: real_value = nominal_value × (CPI_{max_year} / CPI_year)")
    print("  - Adjusted values: Revenue and Price")
    print("  - Non-adjusted values: Sales and Customers (quantities, not dollars)")
    print("-" * 70)

    df_long['cpi'] = df_long['year'].map(CPI_DATA)

    # Calculate real values (adjusted to 2024 dollars)
    # REVENUE and PRICE are dollar values - need inflation adjustment
    df_long['revenue_real'] = df_long['revenue_nominal'] * (base_cpi / df_long['cpi'])
    df_long['price_real'] = df_long['price_nominal'] * (base_cpi / df_long['cpi'])

    # Customers and Sales don't need inflation adjustment (quantities, not dollars)
    # But we'll create the columns for consistency
    df_long['customers_real'] = df_long['customers_nominal']
    df_long['sales_real'] = df_long['sales_nominal']

    # Sort by entity and year
    df_long = df_long.sort_values(['Entity', 'sector', 'year']).reset_index(drop=True)

    # Calculate percent changes (growth rates)
    print("\nCalculating year-over-year growth rates...")

    metrics = ['customers', 'revenue', 'sales', 'price']

    for metric in metrics:
        nominal_col = f'{metric}_nominal'
        real_col = f'{metric}_real'

        # Calculate percent change for each entity-sector group
        df_long[f'{metric}_pct_change_nominal'] = df_long.groupby(
            ['Entity_normalized', 'Ownership_normalized', 'sector']
        )[nominal_col].pct_change() * 100

        df_long[f'{metric}_pct_change_real'] = df_long.groupby(
            ['Entity_normalized', 'Ownership_normalized', 'sector']
        )[real_col].pct_change() * 100

    # Calculate inflation rate for reference
    df_long['inflation_rate'] = df_long.groupby(
        ['Entity_normalized', 'Ownership_normalized', 'sector']
    )['cpi'].pct_change() * 100

    # Save to CSV
    print(f"\nSaving to {output_csv}...")
    df_long.to_csv(output_csv, index=False)

    # Print summary statistics
    print("\n" + "="*70)
    print("SUMMARY STATISTICS")
    print("="*70)

    print(f"\nTotal observations: {len(df_long)}")
    print(f"Unique entities: {df_long['Entity_normalized'].nunique()}")
    print(f"Years: {df_long['year'].min()} - {df_long['year'].max()}")
    print(f"Sectors: {df_long['sector'].unique()}")

    print("\nCPI values used for inflation adjustment:")
    for year in sorted(df_long['year'].unique()):
        if year in CPI_DATA:
            cpi = CPI_DATA[year]
            inflation_factor = (base_cpi / cpi)
            print(f"  {year}: CPI = {cpi:.3f}, Multiplier to {max_year}$ = {inflation_factor:.4f}")

    # Calculate total inflation from earliest to latest year in data
    min_year = min([y for y in df_long['year'].unique() if y in CPI_DATA])
    if min_year in CPI_DATA and max_year in CPI_DATA:
        total_inflation = ((base_cpi - CPI_DATA[min_year]) / CPI_DATA[min_year]) * 100
        print(f"\nTotal inflation {min_year}-{max_year}: {total_inflation:.2f}%")

    print("\nOwnership distribution:")
    print(df_long['Class of Ownership'].value_counts())

    print("\nObservations per sector:")
    print(df_long['sector'].value_counts())

    print("\nSample of growth rates (nominal):")
    print(df_long[['Entity', 'year', 'sector',
                   'sales_pct_change_nominal', 'price_pct_change_nominal']].head(20))

    print(f"\n{output_csv} created successfully!")

    return df_long


if __name__ == "__main__":
    df = prepare_analysis_data(
        input_csv='/Users/felicia/Desktop/eia/combined_eia_data_VA.csv',
        output_csv='/Users/felicia/Desktop/eia/analysis_data_long.csv',
        inflation_csv='/Users/felicia/Desktop/eia/inflation.csv'
    )
