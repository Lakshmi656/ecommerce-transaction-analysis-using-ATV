import sqlite3
import pandas as pd
import os

DB_FILE = "ecommerce_analysis.db"

def get_connection(db_path=DB_FILE):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path=DB_FILE):
    """
    Initializes the SQLite database tables.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    # Create transactions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        transaction_id TEXT,
        customer_id TEXT,
        customer_name TEXT,
        product_id TEXT,
        product_name TEXT,
        category TEXT,
        quantity INTEGER,
        unit_price REAL,
        total_amount REAL,
        order_date TEXT,
        payment_method TEXT,
        city TEXT
    )
    """)
    
    # Create import stats table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS import_stats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_name TEXT,
        import_date TEXT,
        initial_rows INTEGER,
        duplicates_removed INTEGER,
        missing_values INTEGER,
        cleaned_rows INTEGER,
        total_revenue REAL,
        atv REAL
    )
    """)
    
    conn.commit()
    conn.close()

def clear_db(db_path=DB_FILE):
    """
    Clears transactions table.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions")
    conn.commit()
    conn.close()

def insert_transactions(df, file_name, stats, db_path=DB_FILE):
    """
    Clears database and inserts new dataframe transactions along with its statistics.
    """
    init_db(db_path)
    clear_db(db_path)
    
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    # Insert transactions
    # Use pandas to_sql to insert efficiently
    # We rename columns or select the right columns to match database schema
    # The Order Date is stored as string in 'Order Date_str'
    df_to_insert = df[[
        'Transaction ID', 'Customer ID', 'Customer Name', 'Product ID', 'Product Name',
        'Category', 'Quantity', 'Unit Price', 'Total Amount', 'Order Date_str',
        'Payment Method', 'City'
    ]].copy()
    
    df_to_insert.columns = [
        'transaction_id', 'customer_id', 'customer_name', 'product_id', 'product_name',
        'category', 'quantity', 'unit_price', 'total_amount', 'order_date',
        'payment_method', 'city'
    ]
    
    df_to_insert.to_sql('transactions', conn, if_exists='append', index=False)
    
    # Insert import stats
    import_date = pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute("""
    INSERT INTO import_stats (file_name, import_date, initial_rows, duplicates_removed, missing_values, cleaned_rows, total_revenue, atv)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        file_name, import_date, stats['initial_rows'], stats['duplicates_removed'],
        stats['missing_values'], stats['cleaned_rows'], stats['total_revenue'], stats['atv']
    ))
    
    conn.commit()
    conn.close()

def get_kpis(db_path=DB_FILE):
    """
    Returns high-level KPIs from database.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
    SELECT 
        COALESCE(SUM(total_amount), 0) as total_revenue,
        COUNT(transaction_id) as total_transactions,
        COALESCE(SUM(total_amount) / NULLIF(COUNT(transaction_id), 0), 0) as atv,
        COUNT(DISTINCT customer_id) as total_customers,
        COALESCE(SUM(quantity), 0) as total_items_sold
    FROM transactions
    """)
    
    row = cursor.fetchone()
    conn.close()
    
    return {
        "total_revenue": float(row["total_revenue"]),
        "total_transactions": int(row["total_transactions"]),
        "atv": float(row["atv"]),
        "total_customers": int(row["total_customers"]),
        "total_items_sold": int(row["total_items_sold"])
    }

def get_monthly_revenue_trend(db_path=DB_FILE):
    """
    Returns monthly revenue and transaction counts for timeline charts.
    """
    conn = get_connection(db_path)
    query = """
    SELECT 
        strftime('%Y-%m', order_date) as month_key,
        SUM(total_amount) as total_revenue,
        COUNT(transaction_id) as txn_count,
        SUM(total_amount) / COUNT(transaction_id) as monthly_atv
    FROM transactions
    GROUP BY month_key
    ORDER BY month_key ASC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df.to_dict(orient='records')

def get_category_sales(db_path=DB_FILE):
    """
    Returns category-wise breakdown.
    """
    conn = get_connection(db_path)
    query = """
    SELECT 
        category,
        SUM(total_amount) as total_revenue,
        COUNT(transaction_id) as txn_count,
        SUM(total_amount) / COUNT(transaction_id) as atv
    FROM transactions
    GROUP BY category
    ORDER BY total_revenue DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df.to_dict(orient='records')

def get_customer_spending_distribution(db_path=DB_FILE):
    """
    Returns the distribution of customer spending.
    """
    conn = get_connection(db_path)
    query = """
    SELECT 
        customer_id,
        SUM(total_amount) as total_spending
    FROM transactions
    GROUP BY customer_id
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df['total_spending'].tolist()

def get_top_customers(limit=10, db_path=DB_FILE):
    """
    Returns top N customers by total spending.
    """
    conn = get_connection(db_path)
    query = f"""
    SELECT 
        customer_id,
        customer_name,
        SUM(total_amount) as total_spending,
        COUNT(transaction_id) as order_count,
        SUM(total_amount) / COUNT(transaction_id) as customer_atv
    FROM transactions
    GROUP BY customer_id
    ORDER BY total_spending DESC
    LIMIT {limit}
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df.to_dict(orient='records')

def get_bottom_customers(limit=10, db_path=DB_FILE):
    """
    Returns bottom N customers by total spending.
    """
    conn = get_connection(db_path)
    query = f"""
    SELECT 
        customer_id,
        customer_name,
        SUM(total_amount) as total_spending,
        COUNT(transaction_id) as order_count,
        SUM(total_amount) / COUNT(transaction_id) as customer_atv
    FROM transactions
    GROUP BY customer_id
    ORDER BY total_spending ASC
    LIMIT {limit}
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df.to_dict(orient='records')

def get_payment_method_analysis(db_path=DB_FILE):
    """
    Returns payment method split.
    """
    conn = get_connection(db_path)
    query = """
    SELECT 
        payment_method,
        SUM(total_amount) as total_revenue,
        COUNT(transaction_id) as txn_count
    FROM transactions
    GROUP BY payment_method
    ORDER BY total_revenue DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df.to_dict(orient='records')

def get_city_sales(db_path=DB_FILE):
    """
    Returns location performance.
    """
    conn = get_connection(db_path)
    query = """
    SELECT 
        city,
        SUM(total_amount) as total_revenue,
        COUNT(transaction_id) as txn_count,
        SUM(total_amount) / COUNT(transaction_id) as atv
    FROM transactions
    GROUP BY city
    ORDER BY total_revenue DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df.to_dict(orient='records')

def get_customer_segments(db_path=DB_FILE):
    """
    Segments customers into VIP, Consistent Spenders, and Occasional Buyers.
    Returns counts and totals for each segment.
    """
    conn = get_connection(db_path)
    # Subquery customer aggregates
    query = """
    WITH customer_summary AS (
        SELECT 
            customer_id,
            customer_name,
            SUM(total_amount) as total_spending,
            COUNT(transaction_id) as order_count
        FROM transactions
        GROUP BY customer_id
    )
    SELECT 
        CASE 
            WHEN total_spending >= 300 THEN 'VIP Customer (>= $300)'
            WHEN total_spending >= 100 AND total_spending < 300 THEN 'Consistent Spender ($100-$300)'
            ELSE 'Occasional Buyer (< $100)'
        END as segment,
        COUNT(customer_id) as customer_count,
        SUM(total_spending) as total_segment_spending,
        AVG(total_spending) as avg_segment_spending
    FROM customer_summary
    GROUP BY segment
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df.to_dict(orient='records')

def get_repeat_customers(db_path=DB_FILE):
    """
    Calculates repeat customer stats.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    # Total unique customers
    cursor.execute("SELECT COUNT(DISTINCT customer_id) FROM transactions")
    total_customers = cursor.fetchone()[0]
    
    if total_customers == 0:
        conn.close()
        return {"total_customers": 0, "repeat_customers": 0, "repeat_rate": 0.0}
        
    # Customers with more than 1 order
    cursor.execute("""
    WITH customer_orders AS (
        SELECT customer_id, COUNT(transaction_id) as order_count
        FROM transactions
        GROUP BY customer_id
    )
    SELECT COUNT(customer_id) FROM customer_orders WHERE order_count > 1
    """)
    repeat_customers = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        "total_customers": int(total_customers),
        "repeat_customers": int(repeat_customers),
        "repeat_rate": round((repeat_customers / total_customers) * 100, 2)
    }

def get_recent_import_stats(db_path=DB_FILE):
    """
    Retrieves stats for the latest data import.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()
    init_db(db_path)
    
    cursor.execute("SELECT * FROM import_stats ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def get_transactions_page(page=1, per_page=50, search_query="", db_path=DB_FILE):
    """
    Returns a paginated list of transactions, matching search criteria.
    """
    conn = get_connection(db_path)
    offset = (page - 1) * per_page
    
    where_clause = ""
    params = []
    if search_query:
        where_clause = """
        WHERE transaction_id LIKE ? 
           OR customer_name LIKE ? 
           OR product_name LIKE ? 
           OR category LIKE ? 
           OR city LIKE ?
        """
        like_str = f"%{search_query}%"
        params = [like_str, like_str, like_str, like_str, like_str]
        
    query = f"""
    SELECT * FROM transactions
    {where_clause}
    ORDER BY order_date DESC
    LIMIT ? OFFSET ?
    """
    
    count_query = f"""
    SELECT COUNT(*) FROM transactions
    {where_clause}
    """
    
    # Get total count
    cursor = conn.cursor()
    cursor.execute(count_query, params)
    total_count = cursor.fetchone()[0]
    
    # Get rows
    df = pd.read_sql_query(query, conn, params=params + [per_page, offset])
    conn.close()
    
    return df.to_dict(orient='records'), total_count
