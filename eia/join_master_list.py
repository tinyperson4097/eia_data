#!/usr/bin/env python3
"""
Master list approach: Create complete list of entities first, then LEFT JOIN data.
This prevents row explosion and controls memory usage.
"""

import pandas as pd
from pathlib import Path
from convert_eia_tables import (
    convert_all_folders_to_dfs,
    normalize_entity_name,
    normalize_ownership
)


def join_with_master_list(all_data, output_path='combined_eia_data.csv'):
    """
    Join using master entity list:
    1. Collect all unique entities across all years/tables
    2. LEFT JOIN each year-table combination onto master list
    3. This controls row count and prevents explosion

    Args:
        all_data (dict): Nested dict from convert_all_folders_to_dfs
        output_path (str): Path for output CSV

    Returns:
        pd.DataFrame: Combined dataframe
    """
    # Table type mapping
    table_type_map = {
        6: 'res',
        7: 'comm',
        8: 'ind',
        9: 'transp',
        10: 'all'
    }

    print(f"\nStep 1: Collecting all unique entities...")
    print("=" * 70)

    # Collect all unique entities from all years and tables
    all_entities = []

    for folder_name, tables in all_data.items():
        for table_num, df in tables.items():
            entities = df[['Entity', 'State', 'Class of Ownership']].copy()
            entities['Entity_normalized'] = entities['Entity'].apply(normalize_entity_name)
            entities['Ownership_normalized'] = entities['Class of Ownership'].apply(normalize_ownership)
            all_entities.append(entities)

    # Concatenate and get unique
    all_entities_df = pd.concat(all_entities, ignore_index=True)
    master_list = all_entities_df.drop_duplicates(
        subset=['State', 'Entity_normalized', 'Ownership_normalized']
    ).reset_index(drop=True)

    # Keep the first non-null Entity and Class of Ownership for each normalized key
    master_list = master_list.groupby(
        ['State', 'Entity_normalized', 'Ownership_normalized'],
        as_index=False
    ).first()

    print(f"Found {len(master_list)} unique entities")
    print(f"  Columns: {list(master_list.columns)}")

    # Start result with master list
    result = master_list.copy()

    print(f"\nStep 2: Adding data from each year-table combination...")
    print("=" * 70)

    # Organize data by year for better progress tracking
    by_year = {}
    for folder_name, tables in all_data.items():
        year = folder_name[-4:]
        by_year[year] = tables

    # Process each year-table combination
    total_combinations = sum(len(tables) for tables in by_year.values())
    current = 0

    for year in sorted(by_year.keys()):
        tables = by_year[year]
        print(f"\nYear {year}:")

        for table_num in sorted(tables.keys()):
            if table_num not in table_type_map:
                continue

            table_type = table_type_map[table_num]
            df = tables[table_num].copy()

            # Add normalized columns
            df['Entity_normalized'] = df['Entity'].apply(normalize_entity_name)
            df['Ownership_normalized'] = df['Class of Ownership'].apply(normalize_ownership)

            # Select only data columns (not entity/state/ownership)
            data_cols = [col for col in df.columns if col not in
                        ['Entity', 'State', 'Class of Ownership',
                         'Entity_normalized', 'Ownership_normalized']]

            # Create subset with join keys + data columns
            df_subset = df[['State', 'Entity_normalized', 'Ownership_normalized'] + data_cols].copy()

            # Rename data columns with year_type prefix
            rename_dict = {col: f'{year}_{table_type}_{col}' for col in data_cols}
            df_subset = df_subset.rename(columns=rename_dict)

            # LEFT JOIN onto result
            before_cols = len(result.columns)
            result = result.merge(
                df_subset,
                on=['State', 'Entity_normalized', 'Ownership_normalized'],
                how='left'
            )

            current += 1
            print(f"  {table_type}: Added {len(data_cols)} columns "
                  f"({before_cols} → {len(result.columns)}) "
                  f"[{current}/{total_combinations}]")

        # Save checkpoint after each year
        checkpoint_path = f"checkpoint_year_{year}.csv"
        print(f"  Saving checkpoint: {checkpoint_path}")
        result.to_csv(checkpoint_path, index=False)

    print(f"\n" + "=" * 70)
    print(f"Final result: {len(result)} rows, {len(result.columns)} columns")

    # Reorder columns: join keys first, then data columns sorted
    join_cols = ['Entity', 'State', 'Class of Ownership', 'Entity_normalized', 'Ownership_normalized']
    data_cols = [col for col in result.columns if col not in join_cols]
    result = result[join_cols + sorted(data_cols)]

    # Save final CSV
    print(f"\nSaving to {output_path}...")
    result.to_csv(output_path, index=False)
    print(f"Saved!")

    return result


def process_with_master_list(base_dir='.', output_path='combined_eia_data.csv', state_filter=None):
    """
    Complete pipeline using master list approach.

    Args:
        base_dir (str): Base directory containing f* folders
        output_path (str): Output CSV path
        state_filter (str): Optional state code to filter (e.g., 'VA')

    Returns:
        pd.DataFrame: Combined dataframe
    """
    print("Step 1: Converting all Excel files to dataframes...")
    if state_filter:
        print(f"  FILTERING FOR STATE: {state_filter}")
    print("=" * 70)
    all_data = convert_all_folders_to_dfs(base_dir, state_filter=state_filter)

    print("\n" + "=" * 70)
    print("Step 2: Joining with master list approach...")
    if state_filter:
        print(f"  (All data already filtered for {state_filter})")
    print("=" * 70)
    result = join_with_master_list(all_data, output_path)

    print("\n" + "=" * 70)
    print("Complete!")
    print(f"Final dataset: {len(result)} rows × {len(result.columns)} columns")
    if state_filter:
        print(f"State filter: {state_filter} only")

    return result


if __name__ == "__main__":
    result = process_with_master_list(
        base_dir='/Users/felicia/Desktop/eia',
        output_path='/Users/felicia/Desktop/eia/combined_eia_data_VA.csv',
        state_filter='VA'
    )

    print("\nFirst 5 rows:")
    print(result.head())

    print("\nColumn names (first 30):")
    for i, col in enumerate(result.columns[:30]):
        print(f"  {i+1}. {col}")

    if len(result.columns) > 30:
        print(f"\n... and {len(result.columns) - 30} more columns")
