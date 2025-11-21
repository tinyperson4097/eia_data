#!/usr/bin/env python3
"""
Analyze the relationship between sales growth and retail price changes.

Performs three analyses:
1. Simple correlation analysis (scatter plots, correlations, regressions)
2. Time series by utility ownership type
5. Sector comparison

Creates visualizations:
- Scatter plots with trend lines by sector
- Dual-axis time series plots
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from pathlib import Path

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)


def load_data(csv_path='analysis_data_long.csv'):
    """Load the prepared analysis data."""
    print("Loading analysis data...")
    df = pd.read_csv(csv_path)
    print(f"Loaded {len(df)} observations")
    return df


def analysis_1_correlation(df, output_dir='analysis_output'):
    """
    Analysis 1: Simple correlation between sales growth and price changes.
    """
    print("\n" + "="*70)
    print("ANALYSIS 1: CORRELATION ANALYSIS")
    print("="*70)

    Path(output_dir).mkdir(exist_ok=True)

    # Remove rows with missing growth rates (first year for each utility)
    df_analysis = df.dropna(subset=['sales_pct_change_real', 'price_pct_change_real'])

    print(f"\nAnalyzing {len(df_analysis)} observations with valid growth rates")

    # Overall correlation
    print("\n--- Overall Correlation (All Sectors Combined) ---")

    corr_nominal = df_analysis['sales_pct_change_nominal'].corr(
        df_analysis['price_pct_change_nominal']
    )
    corr_real = df_analysis['sales_pct_change_real'].corr(
        df_analysis['price_pct_change_real']
    )

    print(f"Correlation (Nominal): {corr_nominal:.4f}")
    print(f"Correlation (Real/Inflation-Adjusted): {corr_real:.4f}")

    # Linear regression (Real values)
    x = df_analysis['sales_pct_change_real'].dropna()
    y = df_analysis['price_pct_change_real'][x.index]

    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)

    print(f"\nLinear Regression: Price Change ~ Sales Change")
    print(f"  Slope: {slope:.4f}")
    print(f"  Intercept: {intercept:.4f}")
    print(f"  R-squared: {r_value**2:.4f}")
    print(f"  P-value: {p_value:.4f}")
    print(f"  Interpretation: For every 1% increase in sales,")
    print(f"                  prices change by {slope:.4f}%")

    # Scatter plot with trend line (all data)
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # Nominal
    ax = axes[0]
    df_plot = df_analysis.dropna(subset=['sales_pct_change_nominal', 'price_pct_change_nominal'])
    ax.scatter(df_plot['sales_pct_change_nominal'],
              df_plot['price_pct_change_nominal'],
              alpha=0.5, s=30)

    # Add trend line
    z = np.polyfit(df_plot['sales_pct_change_nominal'],
                   df_plot['price_pct_change_nominal'], 1)
    p = np.poly1d(z)
    x_line = np.linspace(df_plot['sales_pct_change_nominal'].min(),
                        df_plot['sales_pct_change_nominal'].max(), 100)
    ax.plot(x_line, p(x_line), "r-", linewidth=2, label=f'Trend: y={z[0]:.3f}x+{z[1]:.3f}')

    ax.set_xlabel('Sales Growth (%, Nominal)', fontsize=12)
    ax.set_ylabel('Price Change (%, Nominal)', fontsize=12)
    ax.set_title(f'Sales vs Price Changes (Nominal)\nCorr = {corr_nominal:.3f}', fontsize=14)
    ax.legend()
    ax.grid(True, alpha=0.3)

    # Real
    ax = axes[1]
    df_plot = df_analysis.dropna(subset=['sales_pct_change_real', 'price_pct_change_real'])
    ax.scatter(df_plot['sales_pct_change_real'],
              df_plot['price_pct_change_real'],
              alpha=0.5, s=30, color='green')

    # Add trend line
    z = np.polyfit(df_plot['sales_pct_change_real'],
                   df_plot['price_pct_change_real'], 1)
    p = np.poly1d(z)
    x_line = np.linspace(df_plot['sales_pct_change_real'].min(),
                        df_plot['sales_pct_change_real'].max(), 100)
    ax.plot(x_line, p(x_line), "r-", linewidth=2, label=f'Trend: y={z[0]:.3f}x+{z[1]:.3f}')

    ax.set_xlabel('Sales Growth (%, Real)', fontsize=12)
    ax.set_ylabel('Price Change (%, Real)', fontsize=12)
    ax.set_title(f'Sales vs Price Changes (Inflation-Adjusted)\nCorr = {corr_real:.3f}', fontsize=14)
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(f'{output_dir}/1_correlation_overall.png', dpi=300, bbox_inches='tight')
    print(f"\nSaved: {output_dir}/1_correlation_overall.png")
    plt.close()

    # By sector scatter plots
    print("\n--- Correlation by Sector ---")
    sectors = df_analysis['sector'].unique()

    fig, axes = plt.subplots(2, 3, figsize=(18, 12))
    axes = axes.flatten()

    for idx, sector in enumerate(sorted(sectors)):
        df_sector = df_analysis[df_analysis['sector'] == sector]

        if len(df_sector) < 3:
            axes[idx].text(0.5, 0.5, f'{sector}\nInsufficient data',
                          ha='center', va='center', transform=axes[idx].transAxes)
            continue

        corr = df_sector['sales_pct_change_real'].corr(df_sector['price_pct_change_real'])

        axes[idx].scatter(df_sector['sales_pct_change_real'],
                         df_sector['price_pct_change_real'],
                         alpha=0.6, s=40)

        # Trend line
        df_plot = df_sector.dropna(subset=['sales_pct_change_real', 'price_pct_change_real'])
        if len(df_plot) >= 2:
            z = np.polyfit(df_plot['sales_pct_change_real'],
                          df_plot['price_pct_change_real'], 1)
            p = np.poly1d(z)
            x_line = np.linspace(df_plot['sales_pct_change_real'].min(),
                                df_plot['sales_pct_change_real'].max(), 100)
            axes[idx].plot(x_line, p(x_line), "r-", linewidth=2,
                          label=f'y={z[0]:.3f}x+{z[1]:.3f}')

        axes[idx].set_xlabel('Sales Growth (%, Real)')
        axes[idx].set_ylabel('Price Change (%, Real)')
        axes[idx].set_title(f'{sector.upper()}\nCorr = {corr:.3f}, N={len(df_sector)}')
        axes[idx].legend()
        axes[idx].grid(True, alpha=0.3)

        print(f"{sector}: Correlation = {corr:.4f}, N = {len(df_sector)}")

    # Hide extra subplots
    for idx in range(len(sectors), len(axes)):
        axes[idx].set_visible(False)

    plt.tight_layout()
    plt.savefig(f'{output_dir}/1_correlation_by_sector.png', dpi=300, bbox_inches='tight')
    print(f"Saved: {output_dir}/1_correlation_by_sector.png")
    plt.close()


def analysis_2_by_ownership(df, output_dir='analysis_output'):
    """
    Analysis 2: Time series by utility ownership type.
    """
    print("\n" + "="*70)
    print("ANALYSIS 2: TIME SERIES BY OWNERSHIP TYPE")
    print("="*70)

    Path(output_dir).mkdir(exist_ok=True)

    # Calculate average growth rates by ownership and year
    ownership_avg = df.groupby(['Class of Ownership', 'year']).agg({
        'sales_pct_change_real': 'mean',
        'price_pct_change_real': 'mean',
        'sales_real': 'sum',
        'price_real': 'mean'
    }).reset_index()

    print("\nAverage growth rates by ownership type:")
    summary = df.groupby('Class of Ownership').agg({
        'sales_pct_change_real': 'mean',
        'price_pct_change_real': 'mean'
    })
    print(summary)

    # Dual-axis time series by ownership
    ownership_types = ownership_avg['Class of Ownership'].unique()

    for ownership in ownership_types:
        df_own = ownership_avg[ownership_avg['Class of Ownership'] == ownership]

        fig, ax1 = plt.subplots(figsize=(14, 6))

        # Sales on left axis
        color = 'tab:blue'
        ax1.set_xlabel('Year', fontsize=12)
        ax1.set_ylabel('Total Sales (MWh, Real)', color=color, fontsize=12)
        ax1.plot(df_own['year'], df_own['sales_real'], color=color, marker='o',
                linewidth=2, markersize=6, label='Sales')
        ax1.tick_params(axis='y', labelcolor=color)
        ax1.grid(True, alpha=0.3)

        # Price on right axis
        ax2 = ax1.twinx()
        color = 'tab:red'
        ax2.set_ylabel('Average Price (c/kWh, Real)', color=color, fontsize=12)
        ax2.plot(df_own['year'], df_own['price_real'], color=color, marker='s',
                linewidth=2, markersize=6, label='Price')
        ax2.tick_params(axis='y', labelcolor=color)

        plt.title(f'{ownership}: Sales vs Price Over Time (Inflation-Adjusted)', fontsize=14)
        fig.tight_layout()
        plt.savefig(f'{output_dir}/2_timeseries_{ownership.replace(" ", "_")}.png',
                   dpi=300, bbox_inches='tight')
        print(f"Saved: {output_dir}/2_timeseries_{ownership.replace(' ', '_')}.png")
        plt.close()

    # Growth rates comparison
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    for ownership in ownership_types:
        df_own = ownership_avg[ownership_avg['Class of Ownership'] == ownership]

        axes[0].plot(df_own['year'], df_own['sales_pct_change_real'],
                    marker='o', linewidth=2, label=ownership)
        axes[1].plot(df_own['year'], df_own['price_pct_change_real'],
                    marker='s', linewidth=2, label=ownership)

    axes[0].set_xlabel('Year', fontsize=12)
    axes[0].set_ylabel('Sales Growth (%, Real)', fontsize=12)
    axes[0].set_title('Sales Growth Rate by Ownership Type', fontsize=14)
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    axes[0].axhline(y=0, color='black', linestyle='--', linewidth=1)

    axes[1].set_xlabel('Year', fontsize=12)
    axes[1].set_ylabel('Price Change (%, Real)', fontsize=12)
    axes[1].set_title('Price Change by Ownership Type', fontsize=14)
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)
    axes[1].axhline(y=0, color='black', linestyle='--', linewidth=1)

    plt.tight_layout()
    plt.savefig(f'{output_dir}/2_growth_rates_by_ownership.png', dpi=300, bbox_inches='tight')
    print(f"Saved: {output_dir}/2_growth_rates_by_ownership.png")
    plt.close()


def analysis_5_sector_comparison(df, output_dir='analysis_output'):
    """
    Analysis 5: Compare relationship across sectors.
    """
    print("\n" + "="*70)
    print("ANALYSIS 5: SECTOR COMPARISON")
    print("="*70)

    Path(output_dir).mkdir(exist_ok=True)

    # Remove missing values
    df_analysis = df.dropna(subset=['sales_pct_change_real', 'price_pct_change_real'])

    sectors = sorted(df_analysis['sector'].unique())

    print("\nCorrelation and regression by sector:")
    print("-" * 70)
    print(f"{'Sector':<10} {'N':<8} {'Corr':<8} {'Slope':<10} {'R²':<8} {'P-value'}")
    print("-" * 70)

    results = []

    for sector in sectors:
        df_sector = df_analysis[df_analysis['sector'] == sector]

        if len(df_sector) < 3:
            print(f"{sector:<10} {len(df_sector):<8} Insufficient data")
            continue

        corr = df_sector['sales_pct_change_real'].corr(df_sector['price_pct_change_real'])

        x = df_sector['sales_pct_change_real']
        y = df_sector['price_pct_change_real']

        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)

        print(f"{sector:<10} {len(df_sector):<8} {corr:<8.4f} {slope:<10.4f} "
              f"{r_value**2:<8.4f} {p_value:.4f}")

        results.append({
            'Sector': sector,
            'N': len(df_sector),
            'Correlation': corr,
            'Slope': slope,
            'R_squared': r_value**2,
            'P_value': p_value
        })

    # Save results table
    results_df = pd.DataFrame(results)
    results_df.to_csv(f'{output_dir}/5_sector_comparison_results.csv', index=False)
    print(f"\nSaved: {output_dir}/5_sector_comparison_results.csv")

    # Dual-axis time series by sector
    sector_avg = df.groupby(['sector', 'year']).agg({
        'sales_real': 'sum',
        'price_real': 'mean'
    }).reset_index()

    n_sectors = len(sectors)
    n_cols = 2
    n_rows = (n_sectors + 1) // 2

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(16, 5*n_rows))
    if n_rows == 1:
        axes = axes.reshape(1, -1)

    for idx, sector in enumerate(sectors):
        row = idx // n_cols
        col = idx % n_cols
        ax1 = axes[row, col]

        df_sec = sector_avg[sector_avg['sector'] == sector]

        # Sales on left axis
        color = 'tab:blue'
        ax1.set_xlabel('Year', fontsize=10)
        ax1.set_ylabel('Total Sales (MWh, Real)', color=color, fontsize=10)
        ax1.plot(df_sec['year'], df_sec['sales_real'], color=color, marker='o',
                linewidth=2, markersize=5)
        ax1.tick_params(axis='y', labelcolor=color)
        ax1.grid(True, alpha=0.3)

        # Price on right axis
        ax2 = ax1.twinx()
        color = 'tab:red'
        ax2.set_ylabel('Avg Price (c/kWh, Real)', color=color, fontsize=10)
        ax2.plot(df_sec['year'], df_sec['price_real'], color=color, marker='s',
                linewidth=2, markersize=5)
        ax2.tick_params(axis='y', labelcolor=color)

        ax1.set_title(f'{sector.upper()}: Sales vs Price Over Time', fontsize=12)

    # Hide extra subplots
    for idx in range(len(sectors), n_rows * n_cols):
        row = idx // n_cols
        col = idx % n_cols
        axes[row, col].set_visible(False)

    plt.tight_layout()
    plt.savefig(f'{output_dir}/5_timeseries_by_sector.png', dpi=300, bbox_inches='tight')
    print(f"Saved: {output_dir}/5_timeseries_by_sector.png")
    plt.close()


def main():
    """Run all analyses."""
    print("="*70)
    print("SALES VS. RETAIL PRICE ANALYSIS")
    print("="*70)

    # Load data
    df = load_data('/Users/felicia/Desktop/eia/analysis_data_long.csv')

    # Create output directory
    output_dir = '/Users/felicia/Desktop/eia/analysis_output'
    Path(output_dir).mkdir(exist_ok=True)

    # Run analyses
    analysis_1_correlation(df, output_dir)
    analysis_2_by_ownership(df, output_dir)
    analysis_5_sector_comparison(df, output_dir)

    print("\n" + "="*70)
    print("ANALYSIS COMPLETE!")
    print(f"All outputs saved to: {output_dir}/")
    print("="*70)


if __name__ == "__main__":
    main()
