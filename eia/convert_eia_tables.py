#!/usr/bin/env python3
"""
Script to convert EIA Excel tables (table6-10) to clean CSV format.
Handles multi-row headers and title rows.
"""

import pandas as pd
import os
from pathlib import Path


def convert_eia_table_to_csv(input_path, output_path=None, skip_rows='auto'):
    """
    Convert EIA Excel table to clean CSV format.
    Handles variable number of columns and different header formats across years.

    Args:
        input_path (str): Path to input Excel file
        output_path (str): Path to output CSV file. If None, uses same name with .csv extension
        skip_rows (int or 'auto'): Number of rows to skip, or 'auto' to detect automatically

    Returns:
        pd.DataFrame: The cleaned dataframe
    """
    # First, read the file to detect structure
    df_raw = pd.read_excel(input_path, header=None)

    # Auto-detect header row if skip_rows is 'auto'
    header_row_idx = None
    if skip_rows == 'auto':
        skip_rows, header_row_idx = detect_header_row(df_raw)

    # Read again with proper skip
    df = pd.read_excel(input_path, header=None, skiprows=skip_rows)

    # Define standard column name mappings (not currently used but kept for reference)
    column_mapping = {
        'entity': 'Entity',
        'state': 'State',
        'class of ownership': 'Class of Ownership',
        'ownership': 'Ownership',
        'number of consumers': 'Number of Consumers',
        'consumers': 'Number of Consumers',
        'customers (count)': 'Number of Consumers',
        'revenue (thousand dollars)': 'Revenue (thousand dollars)',
        'revenues (thousand dollars)': 'Revenue (thousand dollars)',
        'revenues (thousands dollars)': 'Revenue (thousand dollars)',
        'revenue': 'Revenue (thousand dollars)',
        'sales (megawatthours)': 'Sales (megawatthours)',
        'sales': 'Sales (megawatthours)',
        'average retail price (c/kwh)': 'Average Retail Price (c/kWh)',
        'average retail price (cents/kwh)': 'Average Retail Price (c/kWh)',
        'average price (cents/kwh)': 'Average Retail Price (c/kWh)',
        'retail price': 'Average Retail Price (c/kWh)',
    }

    # Get actual number of columns in data
    num_cols = len(df.columns)

    # Try to extract actual column names from the header row
    actual_headers = None
    if header_row_idx is not None and header_row_idx < len(df_raw):
        actual_headers = [str(h).strip() for h in df_raw.iloc[header_row_idx].tolist()]
    elif skip_rows > 0:
        # Fallback: try to guess header row from skip_rows
        guess_header_idx = skip_rows - 1
        if guess_header_idx < len(df_raw):
            actual_headers = [str(h).strip() for h in df_raw.iloc[guess_header_idx].tolist()]

    # Use actual headers if available and clean them up with standard names
    if actual_headers and len(actual_headers) == num_cols:
        column_names = []
        for header in actual_headers:
            header_lower = header.lower()
            # Try to match to standard names
            if 'entity' in header_lower:
                column_names.append('Entity')
            elif header_lower == 'state':
                column_names.append('State')
            elif 'ownership' in header_lower:
                column_names.append('Class of Ownership')
            elif 'customer' in header_lower or 'consumer' in header_lower:
                column_names.append('Number of Consumers')
            elif 'revenue' in header_lower:
                column_names.append('Revenue (thousand dollars)')
            elif 'sales' in header_lower or 'megawatthour' in header_lower:
                column_names.append('Sales (megawatthours)')
            elif 'price' in header_lower and 'average' in header_lower:
                column_names.append('Average Retail Price (c/kWh)')
            elif header_lower not in ['nan', 'none', ''] and header != 'nan':
                # Keep the original name for unrecognized columns
                column_names.append(header)
            else:
                column_names.append(f'Column_{len(column_names)+1}')
    else:
        # Fallback to base names for older format
        base_names = [
            'Entity',
            'State',
            'Class of Ownership',
            'Number of Consumers',
            'Revenue (thousand dollars)',
            'Sales (megawatthours)',
            'Average Retail Price (c/kWh)'
        ]
        column_names = base_names[:num_cols]
        if num_cols > 7:
            for i in range(7, num_cols):
                column_names.append(f'Column_{i+1}')

    # Assign column names
    df.columns = column_names

    # Remove any completely empty rows
    df = df.dropna(how='all')

    # Determine output path
    if output_path is None:
        input_file = Path(input_path)
        output_path = input_file.with_suffix('.csv')

    # Save to CSV
    df.to_csv(output_path, index=False)

    print(f"Converted {input_path} -> {output_path}")
    print(f"  Rows: {len(df)}, Columns: {len(df.columns)}")
    if num_cols > 7:
        print(f"  Note: Extra columns detected ({num_cols} total)")

    return df


def detect_header_row(df):
    """
    Detect which row contains the actual data headers.

    Args:
        df (pd.DataFrame): Raw dataframe with no headers set

    Returns:
        tuple: (skip_rows, header_row_idx) - number of rows to skip and index of header row
    """
    # Look for the row containing 'Entity' or 'entity' in first column
    for idx in range(min(10, len(df))):
        first_col = str(df.iloc[idx, 0]).strip().lower()
        if 'entity' in first_col:
            # Found the header row
            header_row_idx = idx
            skip_count = idx + 1  # Skip through header row itself

            # Check if the next row contains units (like "(thousand dollars)")
            if idx + 1 < len(df):
                next_row_first = str(df.iloc[idx + 1, 0]).strip().lower()
                # If next row's first column is NaN or starts with '(' it's likely a units row
                if next_row_first in ['nan', 'none', ''] or next_row_first.startswith('('):
                    skip_count += 1  # Skip the units row too

            return skip_count, header_row_idx

    # Default to 6 for older format (2 title rows + 3 header rows + 1 unit row)
    # Assume header is at row 4 in this case
    return 6, 4


def convert_multiple_tables(input_dir, table_numbers=[6, 7, 8, 9, 10], output_dir=None):
    """
    Convert multiple EIA tables from a directory.
    Automatically detects file format (.xls or .xlsx) and naming convention.

    Args:
        input_dir (str): Directory containing the Excel files
        table_numbers (list): List of table numbers to convert
        output_dir (str): Directory for output CSVs. If None, uses input_dir

    Returns:
        dict: Dictionary mapping table numbers to dataframes
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir) if output_dir else input_path

    # Create output directory if it doesn't exist
    output_path.mkdir(parents=True, exist_ok=True)

    results = {}

    for table_num in table_numbers:
        # Try different file naming patterns and extensions
        possible_files = [
            input_path / f"table{table_num}.xls",
            input_path / f"table{table_num}.xlsx",
            input_path / f"table_{table_num}.xls",
            input_path / f"table_{table_num}.xlsx",
        ]

        input_file = None
        for f in possible_files:
            if f.exists():
                input_file = f
                break

        if input_file is None:
            print(f"Warning: table{table_num} not found in {input_dir}, skipping...")
            continue

        # Output file uses underscore naming for newer format
        if '_' in input_file.stem:
            output_file = output_path / f"table_{table_num}.csv"
        else:
            output_file = output_path / f"table{table_num}.csv"

        try:
            df = convert_eia_table_to_csv(str(input_file), str(output_file))
            results[table_num] = df
            print()
        except Exception as e:
            print(f"Error converting table{table_num}: {e}\n")

    return results


def main():
    """
    Main function to demonstrate usage.
    """
    import sys

    # Allow user to specify directory as command-line argument
    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
    else:
        # Default example
        input_dir = '/Users/felicia/Desktop/eia/f8612007'

    print(f"Converting EIA Tables 6-10 from {input_dir}")
    print("=" * 70)
    print()

    results = convert_multiple_tables(input_dir)

    print("=" * 70)
    print(f"Conversion complete! Processed {len(results)} tables.")
    print()

    # Display summary statistics
    if results:
        print("Summary:")
        for table_num, df in results.items():
            ownership_col = None
            for col in df.columns:
                if 'ownership' in col.lower():
                    ownership_col = col
                    break

            state_col = 'State' if 'State' in df.columns else None

            print(f"  Table {table_num}: {len(df)} rows, {len(df.columns)} columns")
            if ownership_col:
                print(f"    Ownership types: {df[ownership_col].nunique()}")
            if state_col:
                print(f"    States: {df[state_col].nunique()}")
            print()


def normalize_entity_name(name):
    """
    Normalize entity names to handle 'City of XX', 'Town of XX', 'XX - (VA)', and 'XX' as equivalent.
    Also handles specific edge cases.

    Args:
        name (str): Entity name

    Returns:
        str: Normalized entity name
    """
    if pd.isna(name):
        return name

    name_str = str(name).strip()

    # Hard-coded specific cases
    specific_mappings = {
        'Mecklenburg Electric Coop, Inc': 'Mecklenburg Electric Cooperative',
        'Mecklenburg Electric Cooperative': 'Mecklenburg Electric Cooperative',
    }

    # Check for exact match in specific mappings first
    if name_str in specific_mappings:
        name_str = specific_mappings[name_str]

    # Remove " - (VA)" or "- (VA)" suffix if present (with or without space before hyphen)
    if name_str.endswith(' - (VA)'):
        name_str = name_str[:-7].strip()
    elif name_str.endswith('- (VA)'):
        name_str = name_str[:-6].strip()

    # Handle "XX City of" pattern -> normalize to just "XX"
    if name_str.endswith(' City of'):
        name_str = name_str[:-8].strip()

    # Remove "City of " or "Town of " prefixes
    if name_str.startswith('City of '):
        name_str = name_str[8:].strip()
    elif name_str.startswith('Town of '):
        name_str = name_str[8:].strip()

    return name_str


def normalize_ownership(ownership):
    """
    Normalize ownership types: Public, State, and Municipal are considered equivalent.

    Args:
        ownership (str): Ownership type

    Returns:
        str: Normalized ownership type
    """
    if pd.isna(ownership):
        return ownership

    ownership_str = str(ownership).strip()

    # Normalize to 'Public' for Public, State, or Municipal
    if ownership_str in ['State', 'Municipal']:
        return 'Public'

    return ownership_str


def convert_all_folders_to_dfs(base_dir='.', table_numbers=[6, 7, 8, 9, 10], state_filter=None):
    """
    Convert tables from all subfolders matching pattern 'f*'.

    Args:
        base_dir (str): Base directory to search for folders
        table_numbers (list): List of table numbers to convert
        state_filter (str): Optional state code to filter (e.g., 'VA')

    Returns:
        dict: Nested dict structure {folder_name: {table_num: dataframe}}
    """
    base_path = Path(base_dir)
    all_data = {}

    # Find all folders starting with 'f' (like f8612007, f8612023, etc.)
    folders = sorted([f for f in base_path.iterdir() if f.is_dir() and f.name.startswith('f')])

    print(f"Found {len(folders)} folders to process")
    if state_filter:
        print(f"Filtering for state: {state_filter}")
    print("=" * 70)

    for folder in folders:
        folder_name = folder.name
        print(f"\nProcessing {folder_name}...")

        folder_data = {}

        for table_num in table_numbers:
            # Try different file naming patterns
            possible_files = [
                folder / f"table{table_num}.xls",
                folder / f"table{table_num}.xlsx",
                folder / f"table_{table_num}.xls",
                folder / f"table_{table_num}.xlsx",
            ]

            input_file = None
            for f in possible_files:
                if f.exists():
                    input_file = f
                    break

            if input_file is None:
                continue

            try:
                # Convert but don't save to CSV - just return dataframe
                df = convert_eia_table_to_csv(str(input_file), output_path=None, skip_rows='auto')
                # Don't actually write CSV - modify function to skip that
                # For now, read it back
                # Actually, let me modify to support df-only mode

                # Quick workaround: read the excel directly with our logic
                df_raw = pd.read_excel(str(input_file), header=None)
                skip_rows, header_row_idx = detect_header_row(df_raw)
                df = pd.read_excel(str(input_file), header=None, skiprows=skip_rows)

                # Apply column naming logic
                num_cols = len(df.columns)
                actual_headers = None
                if header_row_idx is not None and header_row_idx < len(df_raw):
                    actual_headers = [str(h).strip() for h in df_raw.iloc[header_row_idx].tolist()]

                if actual_headers and len(actual_headers) == num_cols:
                    column_names = []
                    for header in actual_headers:
                        header_lower = header.lower()
                        if 'entity' in header_lower:
                            column_names.append('Entity')
                        elif header_lower == 'state':
                            column_names.append('State')
                        elif 'ownership' in header_lower:
                            column_names.append('Class of Ownership')
                        elif 'customer' in header_lower or 'consumer' in header_lower:
                            column_names.append('Number of Consumers')
                        elif 'revenue' in header_lower:
                            column_names.append('Revenue (thousand dollars)')
                        elif 'sales' in header_lower or 'megawatthour' in header_lower:
                            column_names.append('Sales (megawatthours)')
                        elif 'price' in header_lower and 'average' in header_lower:
                            column_names.append('Average Retail Price (c/kWh)')
                        elif header_lower not in ['nan', 'none', ''] and header != 'nan':
                            column_names.append(header)
                        else:
                            column_names.append(f'Column_{len(column_names)+1}')
                else:
                    base_names = [
                        'Entity',
                        'State',
                        'Class of Ownership',
                        'Number of Consumers',
                        'Revenue (thousand dollars)',
                        'Sales (megawatthours)',
                        'Average Retail Price (c/kWh)'
                    ]
                    column_names = base_names[:num_cols]
                    if num_cols > 7:
                        for i in range(7, num_cols):
                            column_names.append(f'Column_{i+1}')

                df.columns = column_names
                df = df.dropna(how='all')

                # Filter by state if specified
                if state_filter and 'State' in df.columns:
                    original_rows = len(df)
                    df = df[df['State'] == state_filter].copy()
                    if len(df) < original_rows:
                        print(f"  Table {table_num}: {original_rows} → {len(df)} rows (filtered for {state_filter}), {len(df.columns)} columns")
                    else:
                        print(f"  Table {table_num}: {len(df)} rows, {len(df.columns)} columns")
                else:
                    print(f"  Table {table_num}: {len(df)} rows, {len(df.columns)} columns")

                # Only add if there's data after filtering
                if len(df) > 0:
                    folder_data[table_num] = df

            except Exception as e:
                print(f"  Table {table_num}: Error - {e}")

        if folder_data:
            all_data[folder_name] = folder_data

    return all_data


def join_all_tables(all_data, output_path='combined_eia_data.csv'):
    """
    Join all tables from all folders on normalized state, entity, and ownership.
    Renames columns with year_type prefix.

    OPTIMIZED: Groups by table type first, then merges - much faster!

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

    # Group dataframes by table type for efficient merging
    by_table_type = {table_num: [] for table_num in table_type_map.keys()}

    print(f"\nPreparing data for joining...")

    for folder_name, tables in all_data.items():
        # Extract year (last 4 characters)
        year = folder_name[-4:]

        for table_num, df in tables.items():
            if table_num not in table_type_map:
                continue

            table_type = table_type_map[table_num]

            # Create a copy to avoid modifying original
            df_copy = df.copy()

            # Add normalized columns for joining
            df_copy['Entity_normalized'] = df_copy['Entity'].apply(normalize_entity_name)
            df_copy['Ownership_normalized'] = df_copy['Class of Ownership'].apply(normalize_ownership)

            # Rename data columns with year_type prefix (keep join keys as-is)
            rename_dict = {}
            for col in df_copy.columns:
                if col not in ['Entity', 'State', 'Class of Ownership',
                              'Entity_normalized', 'Ownership_normalized']:
                    rename_dict[col] = f'{year}_{table_type}_{col}'

            df_copy = df_copy.rename(columns=rename_dict)

            # Store with metadata
            by_table_type[table_num].append((year, df_copy))

    # Now merge within each table type
    print(f"Merging by table type...")
    merged_by_type = {}

    for table_num, table_type in table_type_map.items():
        dfs_for_type = by_table_type[table_num]

        if not dfs_for_type:
            print(f"  {table_type}: No data")
            continue

        print(f"  {table_type}: Merging {len(dfs_for_type)} years...", end=' ')

        # Sort by year for consistent column ordering
        dfs_for_type.sort(key=lambda x: x[0])

        # Start with first year
        result = dfs_for_type[0][1].copy()

        # Merge all other years for this table type
        for year, df in dfs_for_type[1:]:
            result = result.merge(
                df,
                on=['State', 'Entity_normalized', 'Ownership_normalized'],
                how='outer',
                suffixes=('', '_dup')
            )

        # Clean up duplicate Entity/Ownership columns
        entity_cols = [col for col in result.columns if col.startswith('Entity') and col != 'Entity_normalized']
        if len(entity_cols) > 1:
            result['Entity'] = result[entity_cols].bfill(axis=1).iloc[:, 0]
            result = result.drop(columns=[col for col in entity_cols if col != 'Entity'])

        ownership_cols = [col for col in result.columns if 'Class of Ownership' in col and 'normalized' not in col]
        if len(ownership_cols) > 1:
            result['Class of Ownership'] = result[ownership_cols].bfill(axis=1).iloc[:, 0]
            result = result.drop(columns=[col for col in ownership_cols if col != 'Class of Ownership'])

        merged_by_type[table_type] = result
        print(f"{len(result)} rows, {len(result.columns)} columns")

    # Now merge the different table types together
    print(f"\nMerging table types together...")

    if not merged_by_type:
        print("No data to merge!")
        return pd.DataFrame()

    # Start with first table type
    table_types = list(merged_by_type.keys())
    result = merged_by_type[table_types[0]].copy()

    # Merge remaining table types
    for i, table_type in enumerate(table_types[1:], 1):
        print(f"  Merging {table_type} ({i}/{len(table_types)-1})...", end=' ')
        result = result.merge(
            merged_by_type[table_type],
            on=['State', 'Entity_normalized', 'Ownership_normalized'],
            how='outer',
            suffixes=('', '_dup')
        )
        print(f"{len(result)} rows")

    # Final cleanup of any remaining duplicate columns
    entity_cols = [col for col in result.columns if col.startswith('Entity') and col != 'Entity_normalized']
    if len(entity_cols) > 1:
        result['Entity'] = result[entity_cols].bfill(axis=1).iloc[:, 0]
        result = result.drop(columns=[col for col in entity_cols if col != 'Entity'])

    ownership_cols = [col for col in result.columns if 'Class of Ownership' in col and 'normalized' not in col]
    if len(ownership_cols) > 1:
        result['Class of Ownership'] = result[ownership_cols].bfill(axis=1).iloc[:, 0]
        result = result.drop(columns=[col for col in ownership_cols if col != 'Class of Ownership'])

    print(f"\nFinal result: {len(result)} rows, {len(result.columns)} columns")

    # Reorder columns: join keys first, then data columns
    join_cols = ['Entity', 'State', 'Class of Ownership', 'Entity_normalized', 'Ownership_normalized']
    data_cols = [col for col in result.columns if col not in join_cols]
    result = result[join_cols + sorted(data_cols)]

    # Save to CSV
    print(f"Saving to {output_path}...")
    result.to_csv(output_path, index=False)
    print(f"Saved!")

    return result


def process_all_and_join(base_dir='.', output_path='combined_eia_data.csv'):
    """
    Complete pipeline: convert all folders and join into single CSV.

    Args:
        base_dir (str): Base directory containing f* folders
        output_path (str): Output CSV path

    Returns:
        pd.DataFrame: Combined dataframe
    """
    print("Step 1: Converting all Excel files to dataframes...")
    print("=" * 70)
    all_data = convert_all_folders_to_dfs(base_dir)

    print("\n" + "=" * 70)
    print("Step 2: Joining all dataframes...")
    print("=" * 70)
    result = join_all_tables(all_data, output_path)

    print("\n" + "=" * 70)
    print("Complete!")
    print(f"Final dataset: {len(result)} rows × {len(result.columns)} columns")

    return result


if __name__ == "__main__":
    main()
