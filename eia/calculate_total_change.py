#!/usr/bin/env python3
"""
Calculate total change from 2007 to 2024 for each utility-sector combination.
Creates 4 metrics for each variable (customers, revenue, sales, price):
- Nominal unit change
- Real unit change
- Nominal percent change
- Real percent change
"""

import pandas as pd
import numpy as np


def calculate_total_change(input_csv='analysis_data_long.csv',
                          output_csv='total_change_2007_2024.csv'):
    """
    Calculate total change from 2007 to 2024.
    """
    print("Loading data...")
    df = pd.read_csv(input_csv)

    print(f"Loaded {len(df)} rows")
    print(f"Years available: {sorted(df['year'].unique())}")

    # Filter for 2007 and 2024 only
    df_2007 = df[df['year'] == 2007].copy()
    df_2024 = df[df['year'] == 2024].copy()

    print(f"\n2007 observations: {len(df_2007)}")
    print(f"2024 observations: {len(df_2024)}")

    # Merge on entity and sector
    df_merged = df_2007.merge(
        df_2024,
        on=['Entity', 'State', 'Class of Ownership',
            'Entity_normalized', 'Ownership_normalized', 'sector'],
        how='outer',
        suffixes=('_2007', '_2024')
    )

    print(f"\nMerged: {len(df_merged)} utility-sector combinations")

    # Keep only rows with data in at least one year
    df_merged = df_merged[
        df_merged['year_2007'].notna() | df_merged['year_2024'].notna()
    ].copy()

    print(f"After filtering: {len(df_merged)} combinations with data")

    # Variables to calculate changes for
    variables = ['customers', 'revenue', 'sales', 'price']

    results = []

    for _, row in df_merged.iterrows():
        record = {
            'Entity': row['Entity'],
            'State': row['State'],
            'Class of Ownership': row['Class of Ownership'],
            'Entity_normalized': row['Entity_normalized'],
            'Ownership_normalized': row['Ownership_normalized'],
            'sector': row['sector']
        }

        for var in variables:
            # Get values
            nominal_2007 = row.get(f'{var}_nominal_2007', np.nan)
            nominal_2024 = row.get(f'{var}_nominal_2024', np.nan)
            real_2007 = row.get(f'{var}_real_2007', np.nan)
            real_2024 = row.get(f'{var}_real_2024', np.nan)

            # Calculate nominal changes
            if pd.notna(nominal_2007) and pd.notna(nominal_2024):
                record[f'{var}_nominal_unit_change'] = nominal_2024 - nominal_2007
                record[f'{var}_nominal_pct_change'] = ((nominal_2024 - nominal_2007) / nominal_2007) * 100
            else:
                record[f'{var}_nominal_unit_change'] = np.nan
                record[f'{var}_nominal_pct_change'] = np.nan

            # Calculate real (inflation-adjusted) changes
            if pd.notna(real_2007) and pd.notna(real_2024):
                record[f'{var}_real_unit_change'] = real_2024 - real_2007
                record[f'{var}_real_pct_change'] = ((real_2024 - real_2007) / real_2007) * 100
            else:
                record[f'{var}_real_unit_change'] = np.nan
                record[f'{var}_real_pct_change'] = np.nan

            # Also include 2007 and 2024 values for reference
            record[f'{var}_2007_nominal'] = nominal_2007
            record[f'{var}_2024_nominal'] = nominal_2024
            record[f'{var}_2007_real'] = real_2007
            record[f'{var}_2024_real'] = real_2024

        # Add CPI values for reference
        record['cpi_2007'] = row.get('cpi_2007', np.nan)
        record['cpi_2024'] = row.get('cpi_2024', np.nan)

        # Calculate total inflation rate over the period
        if pd.notna(record['cpi_2007']) and pd.notna(record['cpi_2024']):
            record['total_inflation_2007_2024'] = ((record['cpi_2024'] - record['cpi_2007']) / record['cpi_2007']) * 100
        else:
            record['total_inflation_2007_2024'] = np.nan

        results.append(record)

    # Create DataFrame
    df_results = pd.DataFrame(results)

    # Reorder columns for readability
    id_cols = ['Entity', 'State', 'Class of Ownership',
               'Entity_normalized', 'Ownership_normalized', 'sector']

    info_cols = ['cpi_2007', 'cpi_2024', 'total_inflation_2007_2024']

    # For each variable, group related columns
    var_cols = []
    for var in variables:
        var_cols.extend([
            f'{var}_2007_nominal',
            f'{var}_2024_nominal',
            f'{var}_nominal_unit_change',
            f'{var}_nominal_pct_change',
            f'{var}_2007_real',
            f'{var}_2024_real',
            f'{var}_real_unit_change',
            f'{var}_real_pct_change'
        ])

    df_results = df_results[id_cols + info_cols + var_cols]

    # Save to CSV
    print(f"\nSaving to {output_csv}...")
    df_results.to_csv(output_csv, index=False)

    # Print summary statistics
    print("\n" + "="*70)
    print("SUMMARY STATISTICS")
    print("="*70)

    print(f"\nTotal utility-sector combinations: {len(df_results)}")
    print(f"Unique entities: {df_results['Entity_normalized'].nunique()}")
    print(f"Sectors: {df_results['sector'].unique()}")

    print(f"\nTotal inflation 2007-2024: {df_results['total_inflation_2007_2024'].iloc[0]:.2f}%")

    print("\nAverage changes (all utilities, all sectors):")
    print("-" * 70)

    for var in variables:
        print(f"\n{var.upper()}:")

        nominal_unit = df_results[f'{var}_nominal_unit_change'].mean()
        nominal_pct = df_results[f'{var}_nominal_pct_change'].mean()
        real_unit = df_results[f'{var}_real_unit_change'].mean()
        real_pct = df_results[f'{var}_real_pct_change'].mean()

        print(f"  Nominal: {nominal_unit:,.2f} units ({nominal_pct:.2f}%)")
        print(f"  Real:    {real_unit:,.2f} units ({real_pct:.2f}%)")

    print("\n" + "="*70)
    print(f"Saved to {output_csv}")
    print("="*70)

    # Show sample rows
    print("\nSample rows:")
    print(df_results[['Entity', 'sector',
                      'sales_2007_nominal', 'sales_2024_nominal',
                      'sales_nominal_pct_change',
                      'price_2007_nominal', 'price_2024_nominal',
                      'price_nominal_pct_change']].head(10))

    return df_results


if __name__ == "__main__":
    df = calculate_total_change(
        input_csv='/Users/felicia/Desktop/eia/analysis_data_long.csv',
        output_csv='/Users/felicia/Desktop/eia/total_change_2007_2024.csv'
    )
