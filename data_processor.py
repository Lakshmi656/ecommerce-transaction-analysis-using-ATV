import pandas as pd
import numpy as np
import os

def clean_data(file_path):
    """
    Cleans e-commerce transaction data:
    1. Removes duplicate records.
    2. Handles missing values.
    3. Converts data types (e.g. Order Date to datetime).
    Returns cleaned DataFrame and a dictionary of cleaning stats.
    """
    # 1. Load data
    _, ext = os.path.splitext(file_path)
    if ext.lower() == '.csv':
        df = pd.read_csv(file_path)
    elif ext.lower() in ['.xls', '.xlsx']:
        df = pd.read_excel(file_path)
    else:
        raise ValueError("Unsupported file format. Please upload CSV or Excel.")
        
    initial_rows = len(df)
    
    # 2. Drop duplicate rows
    df_no_dups = df.drop_duplicates().copy()
    duplicates_removed = initial_rows - len(df_no_dups)
    
    # 3. Handle missing values
    # Let's count missing values per column before filling
    missing_counts = df_no_dups.isnull().sum().to_dict()
    
    # For critical columns, we should make sure we have values.
    # We will fill missing 'Payment Method' with 'Unknown'
    if 'Payment Method' in df_no_dups.columns:
        df_no_dups.loc[:, 'Payment Method'] = df_no_dups['Payment Method'].fillna('Unknown').replace('', 'Unknown')
        
    # We will fill missing 'City' with 'Unknown'
    if 'City' in df_no_dups.columns:
        df_no_dups.loc[:, 'City'] = df_no_dups['City'].fillna('Unknown').replace('', 'Unknown')
        
    # Clean customer names
    if 'Customer Name' in df_no_dups.columns:
        df_no_dups.loc[:, 'Customer Name'] = df_no_dups['Customer Name'].fillna('Anonymous').replace('', 'Anonymous')
        
    # Ensure Quantity and Unit Price are numeric
    df_no_dups.loc[:, 'Quantity'] = pd.to_numeric(df_no_dups['Quantity'], errors='coerce').fillna(1).astype(int)
    df_no_dups.loc[:, 'Unit Price'] = pd.to_numeric(df_no_dups['Unit Price'], errors='coerce').fillna(0.0).astype(float)
    
    # Re-calculate Total Amount to ensure accuracy
    df_no_dups.loc[:, 'Total Amount'] = df_no_dups['Quantity'] * df_no_dups['Unit Price']
    df_no_dups.loc[:, 'Total Amount'] = df_no_dups['Total Amount'].round(2)
    
    # 4. Handle date conversions
    if 'Order Date' in df_no_dups.columns:
        df_no_dups['Order Date'] = pd.to_datetime(df_no_dups['Order Date'], errors='coerce')
        # If dates parsing failed, fill those rows with the current timestamp.
        df_no_dups['Order Date'] = df_no_dups['Order Date'].fillna(pd.Timestamp.now())
        # Force a proper datetime64 dtype after fillna.
        df_no_dups['Order Date'] = df_no_dups['Order Date'].astype('datetime64[ns]')
        df_no_dups['Order Date_str'] = df_no_dups['Order Date'].dt.strftime('%Y-%m-%d %H:%M:%S')
    else:
        df_no_dups['Order Date'] = pd.Timestamp.now()
        df_no_dups['Order Date_str'] = df_no_dups['Order Date'].strftime('%Y-%m-%d %H:%M:%S')
        
    cleaned_rows = len(df_no_dups)
    
    stats = {
        "initial_rows": initial_rows,
        "duplicates_removed": duplicates_removed,
        "missing_values": sum(missing_counts.values()),
        "cleaned_rows": cleaned_rows,
        "total_revenue": float(df_no_dups['Total Amount'].sum()),
        "total_transactions": len(df_no_dups),
        "atv": float(df_no_dups['Total Amount'].sum() / len(df_no_dups)) if len(df_no_dups) > 0 else 0.0
    }
    
    return df_no_dups, stats

def compute_metrics(df):
    """
    Computes high-level KPIs and trends from clean DataFrame.
    """
    if df.empty:
        return {}
        
    total_revenue = float(df['Total Amount'].sum())
    total_transactions = len(df)
    atv = total_revenue / total_transactions if total_transactions > 0 else 0.0
    total_customers = int(df['Customer ID'].nunique())
    
    metrics = {
        "total_revenue": total_revenue,
        "total_transactions": total_transactions,
        "atv": atv,
        "total_customers": total_customers
    }
    
    return metrics
