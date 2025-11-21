#!/usr/bin/env python3
"""
Compare specific investor-owned utilities:
- Virginia Electric and Power Company
- Appalachian Power Company
- Kentucky utilities
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from pathlib import Path

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (14, 8)


def load_and_filter_data(csv_path='analysis_data_long.csv'):
    """Load data and filter for the three utilities."""
    print("Loading data...")
    df = pd.read_csv(csv_path)

    # Filter for investor-owned only
    df = df[df['Class of Ownership'] == 'Investor Owned'].copy()

    print(f"\nAll investor-owned utilities in VA:")
    print(df['Entity'].unique())

    # Define the utilities we want to compare
    # Using entity names that should match after normalization
    target_utilities = {
        'Virginia Electric and Power': ['Virginia Electric and Power',
                                        'Virginia Electric & Power',
                                        'Virginia Electric and Power Co'],
        'Appalachian Power': ['Appalachian Power',
                              'Appalachian Power Co',
                              'Appalachian Power Company'],
        'Kentucky': ['Kentucky Power',
                    'Kentucky Utilities',
                    'Kentucky Power Co']
    }

    # Create a mapping of entities to display names
    df['Utility'] = None

    for display_name, variants in target_utilities.items():
        for variant in variants:
            mask = df['Entity'].str.contains(variant, case=False, na=False)
            df.loc[mask, 'Utility'] = display_name

    # Filter to only these utilities
    df_filtered = df[df['Utility'].notna()].copy()

    print(f"\nFiltered to {len(df_filtered)} observations")
    print(f"Utilities found:")
    for utility in df_filtered['Utility'].unique():
        count = len(df_filtered[df_filtered['Utility'] == utility])
        entities = df_filtered[df_filtered['Utility'] == utility]['Entity'].unique()
        print(f"  {utility}: {count} obs")
        print(f"    Entities: {entities}")

    return df_filtered


def create_scatter_plots(df, output_dir='analysis_output'):
    """Create scatter plots with each utility labeled separately."""
    print("\n" + "="*70)
    print("CREATING SCATTER PLOTS BY UTILITY")
    print("="*70)

    Path(output_dir).mkdir(exist_ok=True)

    utilities = df['Utility'].unique()
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c']

    # Create both REAL and NOMINAL versions
    for value_type in ['real', 'nominal']:
        sales_col = f'sales_pct_change_{value_type}'
        price_col = f'price_pct_change_{value_type}'

        # Remove rows with missing growth rates
        df_plot = df.dropna(subset=[sales_col, price_col])

        if len(df_plot) == 0:
            print(f"No data available for {value_type} scatter plots!")
            continue

        # Overall scatter with utilities labeled
        fig, axes = plt.subplots(1, 2, figsize=(16, 7))

        # Plot 1: All sectors combined
        ax = axes[0]

        for utility, color in zip(utilities, colors):
            df_util = df_plot[df_plot['Utility'] == utility]
            ax.scatter(df_util[sales_col],
                      df_util[price_col],
                      alpha=0.7, s=60, label=utility, color=color)

            # Add trend line for each utility
            if len(df_util) >= 2:
                z = np.polyfit(df_util[sales_col], df_util[price_col], 1)
                p = np.poly1d(z)
                x_line = np.linspace(df_util[sales_col].min(),
                                    df_util[sales_col].max(), 100)
                ax.plot(x_line, p(x_line), color=color, linewidth=2, linestyle='--',
                       alpha=0.7)

        label_suffix = "Real" if value_type == "real" else "Nominal"
        ax.set_xlabel(f'Sales Growth (%, {label_suffix})', fontsize=12)
        ax.set_ylabel(f'Price Change (%, {label_suffix})', fontsize=12)
        ax.set_title(f'Sales vs Price Changes: All Sectors ({label_suffix})',
                    fontsize=14, fontweight='bold')
        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3)
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5, alpha=0.5)
        ax.axvline(x=0, color='black', linestyle='-', linewidth=0.5, alpha=0.5)

        # Plot 2: Residential sector only
        ax = axes[1]
        df_res = df_plot[df_plot['sector'] == 'res']

        for utility, color in zip(utilities, colors):
            df_util = df_res[df_res['Utility'] == utility]
            if len(df_util) == 0:
                continue
            ax.scatter(df_util[sales_col],
                      df_util[price_col],
                      alpha=0.7, s=60, label=utility, color=color)

            # Add trend line
            if len(df_util) >= 2:
                z = np.polyfit(df_util[sales_col], df_util[price_col], 1)
                p = np.poly1d(z)
                x_line = np.linspace(df_util[sales_col].min(),
                                    df_util[sales_col].max(), 100)
                ax.plot(x_line, p(x_line), color=color, linewidth=2, linestyle='--',
                       alpha=0.7)

        ax.set_xlabel(f'Sales Growth (%, {label_suffix})', fontsize=12)
        ax.set_ylabel(f'Price Change (%, {label_suffix})', fontsize=12)
        ax.set_title(f'Sales vs Price Changes: Residential Sector ({label_suffix})',
                    fontsize=14, fontweight='bold')
        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3)
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5, alpha=0.5)
        ax.axvline(x=0, color='black', linestyle='-', linewidth=0.5, alpha=0.5)

        plt.tight_layout()
        plt.savefig(f'{output_dir}/investor_owned_scatter_{value_type}.png',
                   dpi=300, bbox_inches='tight')
        print(f"Saved: {output_dir}/investor_owned_scatter_{value_type}.png")
        plt.close()

    # Create separate scatter for each sector
    sectors = df_plot['sector'].unique()
    n_sectors = len(sectors)

    if n_sectors > 1:
        n_cols = 3
        n_rows = (n_sectors + n_cols - 1) // n_cols

        fig, axes = plt.subplots(n_rows, n_cols, figsize=(18, 6*n_rows))
        if n_rows == 1:
            axes = axes.reshape(1, -1)
        axes = axes.flatten()

        for idx, sector in enumerate(sorted(sectors)):
            ax = axes[idx]
            df_sector = df_plot[df_plot['sector'] == sector]

            for utility, color in zip(utilities, colors):
                df_util = df_sector[df_sector['Utility'] == utility]
                if len(df_util) == 0:
                    continue

                ax.scatter(df_util['sales_pct_change_real'],
                          df_util['price_pct_change_real'],
                          alpha=0.7, s=60, label=utility, color=color)

                # Add trend line
                if len(df_util) >= 2:
                    z = np.polyfit(df_util['sales_pct_change_real'],
                                  df_util['price_pct_change_real'], 1)
                    p = np.poly1d(z)
                    x_line = np.linspace(df_util['sales_pct_change_real'].min(),
                                        df_util['sales_pct_change_real'].max(), 100)
                    ax.plot(x_line, p(x_line), color=color, linewidth=2,
                           linestyle='--', alpha=0.7)

            ax.set_xlabel('Sales Growth (%, Real)', fontsize=10)
            ax.set_ylabel('Price Change (%, Real)', fontsize=10)
            ax.set_title(f'{sector.upper()}', fontsize=12, fontweight='bold')
            ax.legend(fontsize=9)
            ax.grid(True, alpha=0.3)
            ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5, alpha=0.5)
            ax.axvline(x=0, color='black', linestyle='-', linewidth=0.5, alpha=0.5)

        # Hide extra subplots
        for idx in range(len(sectors), len(axes)):
            axes[idx].set_visible(False)

        plt.tight_layout()
        plt.savefig(f'{output_dir}/investor_owned_scatter_by_sector.png',
                   dpi=300, bbox_inches='tight')
        print(f"Saved: {output_dir}/investor_owned_scatter_by_sector.png")
        plt.close()


def create_time_series(df, output_dir='analysis_output'):
    """Create time series comparisons."""
    print("\n" + "="*70)
    print("CREATING TIME SERIES PLOTS")
    print("="*70)

    Path(output_dir).mkdir(exist_ok=True)

    utilities = df['Utility'].unique()
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c']
    sectors = sorted(df['sector'].unique())

    # Create both REAL and NOMINAL versions
    for value_type in ['real', 'nominal']:
        label_suffix = "Real" if value_type == "real" else "Nominal"

        # Time series by sector
        for sector in sectors:
            df_sector = df[df['sector'] == sector]

            fig, axes = plt.subplots(2, 2, figsize=(16, 12))

            # Sales over time
            ax = axes[0, 0]
            for utility, color in zip(utilities, colors):
                df_util = df_sector[df_sector['Utility'] == utility].sort_values('year')
                ax.plot(df_util['year'], df_util[f'sales_{value_type}'],
                       marker='o', linewidth=2, label=utility, color=color)
            ax.set_ylabel(f'Sales (MWh, {label_suffix})', fontsize=12)
            ax.set_title('Total Sales Over Time', fontsize=13, fontweight='bold')
            ax.legend()
            ax.grid(True, alpha=0.3)

            # Price over time
            ax = axes[0, 1]
            for utility, color in zip(utilities, colors):
                df_util = df_sector[df_sector['Utility'] == utility].sort_values('year')
                ax.plot(df_util['year'], df_util[f'price_{value_type}'],
                       marker='s', linewidth=2, label=utility, color=color)
            ax.set_ylabel(f'Price (c/kWh, {label_suffix})', fontsize=12)
            ax.set_title('Average Retail Price Over Time', fontsize=13, fontweight='bold')
            ax.legend()
            ax.grid(True, alpha=0.3)

            # Sales growth rate
            ax = axes[1, 0]
            for utility, color in zip(utilities, colors):
                df_util = df_sector[df_sector['Utility'] == utility].sort_values('year')
                ax.plot(df_util['year'], df_util[f'sales_pct_change_{value_type}'],
                       marker='o', linewidth=2, label=utility, color=color)
            ax.set_xlabel('Year', fontsize=12)
            ax.set_ylabel(f'Sales Growth (%, {label_suffix})', fontsize=12)
            ax.set_title('Sales Growth Rate', fontsize=13, fontweight='bold')
            ax.legend()
            ax.grid(True, alpha=0.3)
            ax.axhline(y=0, color='black', linestyle='--', linewidth=1)

            # Price change rate
            ax = axes[1, 1]
            for utility, color in zip(utilities, colors):
                df_util = df_sector[df_sector['Utility'] == utility].sort_values('year')
                ax.plot(df_util['year'], df_util[f'price_pct_change_{value_type}'],
                       marker='s', linewidth=2, label=utility, color=color)
            ax.set_xlabel('Year', fontsize=12)
            ax.set_ylabel(f'Price Change (%, {label_suffix})', fontsize=12)
            ax.set_title('Price Change Rate', fontsize=13, fontweight='bold')
            ax.legend()
            ax.grid(True, alpha=0.3)
            ax.axhline(y=0, color='black', linestyle='--', linewidth=1)

            plt.suptitle(f'{sector.upper()} Sector: Investor-Owned Utilities ({label_suffix})',
                        fontsize=16, fontweight='bold', y=1.00)
            plt.tight_layout()
            plt.savefig(f'{output_dir}/investor_owned_timeseries_{sector}_{value_type}.png',
                       dpi=300, bbox_inches='tight')
            print(f"Saved: {output_dir}/investor_owned_timeseries_{sector}_{value_type}.png")
            plt.close()

        # Dual-axis plots
        for sector in sectors:
            df_sector = df[df['sector'] == sector]

            fig, axes = plt.subplots(1, len(utilities), figsize=(18, 6))
            if len(utilities) == 1:
                axes = [axes]

            for idx, (utility, color) in enumerate(zip(utilities, colors)):
                df_util = df_sector[df_sector['Utility'] == utility].sort_values('year')

                if len(df_util) == 0:
                    axes[idx].text(0.5, 0.5, f'{utility}\nNo data',
                                  ha='center', va='center', transform=axes[idx].transAxes)
                    continue

                ax1 = axes[idx]

                # Sales on left axis
                color_sales = '#1f77b4'
                ax1.set_xlabel('Year', fontsize=11)
                ax1.set_ylabel(f'Sales (MWh, {label_suffix})', color=color_sales, fontsize=11)
                ax1.plot(df_util['year'], df_util[f'sales_{value_type}'],
                        color=color_sales, marker='o', linewidth=2.5, markersize=6)
                ax1.tick_params(axis='y', labelcolor=color_sales)
                ax1.grid(True, alpha=0.3)

                # Price on right axis
                ax2 = ax1.twinx()
                color_price = '#ff7f0e'
                ax2.set_ylabel(f'Price (c/kWh, {label_suffix})', color=color_price, fontsize=11)
                ax2.plot(df_util['year'], df_util[f'price_{value_type}'],
                        color=color_price, marker='s', linewidth=2.5, markersize=6)
                ax2.tick_params(axis='y', labelcolor=color_price)

                ax1.set_title(utility, fontsize=12, fontweight='bold')

            plt.suptitle(f'{sector.upper()} Sector: Sales vs Price Over Time ({label_suffix})',
                        fontsize=15, fontweight='bold')
            plt.tight_layout()
            plt.savefig(f'{output_dir}/investor_owned_dual_axis_{sector}_{value_type}.png',
                       dpi=300, bbox_inches='tight')
            print(f"Saved: {output_dir}/investor_owned_dual_axis_{sector}_{value_type}.png")
            plt.close()


def print_statistics(df):
    """Print comparison statistics."""
    print("\n" + "="*70)
    print("STATISTICAL COMPARISON")
    print("="*70)

    utilities = df['Utility'].unique()
    results = []

    # Do statistics for both real and nominal
    for value_type in ['real', 'nominal']:
        sales_col = f'sales_pct_change_{value_type}'
        price_col = f'price_pct_change_{value_type}'

        df_analysis = df.dropna(subset=[sales_col, price_col])

        if len(df_analysis) == 0:
            continue

        print(f"\n{value_type.upper()} VALUES:")
        print("Correlation between sales growth and price changes:")
        print("-" * 70)
        print(f"{'Utility':<30} {'Sector':<10} {'Corr':<10} {'N':<8} {'Slope'}")
        print("-" * 70)

        for utility in utilities:
            df_util = df_analysis[df_analysis['Utility'] == utility]

            # Overall correlation
            corr_overall = df_util[sales_col].corr(df_util[price_col])

            x = df_util[sales_col]
            y = df_util[price_col]

            if len(x) >= 2:
                slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
                print(f"{utility:<30} {'ALL':<10} {corr_overall:<10.4f} {len(x):<8} {slope:.4f}")

            # By sector
            for sector in sorted(df_util['sector'].unique()):
                df_sec = df_util[df_util['sector'] == sector]

                if len(df_sec) < 2:
                    continue

                corr = df_sec[sales_col].corr(df_sec[price_col])

                x = df_sec[sales_col]
                y = df_sec[price_col]

                slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)

                print(f"{'':<30} {sector:<10} {corr:<10.4f} {len(x):<8} {slope:.4f}")

                results.append({
                    'Utility': utility,
                    'Sector': sector,
                    'Value_Type': value_type,
                    'Correlation': corr,
                    'N': len(x),
                    'Slope': slope,
                    'R_squared': r_value**2,
                    'P_value': p_value
                })

    return pd.DataFrame(results)


def main():
    """Run investor-owned utility comparison."""
    print("="*70)
    print("INVESTOR-OWNED UTILITIES COMPARISON")
    print("="*70)

    # Load and filter data
    df = load_and_filter_data('/Users/felicia/Desktop/eia/analysis_data_long.csv')

    if len(df) == 0:
        print("\nNo data found for the specified utilities!")
        return

    # Create output directory
    output_dir = '/Users/felicia/Desktop/eia/analysis_output'
    Path(output_dir).mkdir(exist_ok=True)

    # Create visualizations
    create_scatter_plots(df, output_dir)
    create_time_series(df, output_dir)

    # Print statistics
    results = print_statistics(df)

    # Save results
    results.to_csv(f'{output_dir}/investor_owned_comparison.csv', index=False)
    print(f"\nSaved: {output_dir}/investor_owned_comparison.csv")

    print("\n" + "="*70)
    print("COMPARISON COMPLETE!")
    print(f"All outputs saved to: {output_dir}/")
    print("="*70)


if __name__ == "__main__":
    main()
