import unittest
import os
import tempfile
import pandas as pd
import numpy as np
import data_processor
import database
import report_generator

class TestECommerceAnalysis(unittest.TestCase):
    def setUp(self):
        # Create a temporary CSV file representing dirty transaction records
        self.temp_csv = tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", newline="", encoding="utf-8")
        self.csv_path = self.temp_csv.name
        
        # Write headers and some test rows (including 1 duplicate and 1 missing Payment/City)
        csv_content = """Transaction ID,Customer ID,Customer Name,Product ID,Product Name,Category,Quantity,Unit Price,Total Amount,Order Date,Payment Method,City
TXN101,CUST201,Alice Smith,PROD301,Wireless Mouse,Electronics,2,25.00,50.00,2026-07-01 10:00:00,Card,New York
TXN102,CUST202,Bob Johnson,PROD302,Leather Wallet,Fashion,1,40.00,40.00,2026-07-02 11:30:00,,Los Angeles
TXN101,CUST201,Alice Smith,PROD301,Wireless Mouse,Electronics,2,25.00,50.00,2026-07-01 10:00:00,Card,New York
TXN103,CUST203,Charlie Brown,PROD303,Yoga Mat,Sports,3,30.00,90.00,2026-07-03 14:00:00,UPI,
"""
        self.temp_csv.write(csv_content)
        self.temp_csv.close()
        
        # Setup temporary SQLite database file
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(self.db_fd)
        database.init_db(self.db_path)

    def tearDown(self):
        # Clean up files
        if os.path.exists(self.csv_path):
            os.remove(self.csv_path)
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_data_cleaning(self):
        # Test cleaning raw data
        df, stats = data_processor.clean_data(self.csv_path)
        
        # Verify deduplication
        # Out of 4 rows: 1 is header, 4 transaction rows, 1 is duplicate. Should be 3 cleaned rows.
        self.assertEqual(len(df), 3)
        self.assertEqual(stats['initial_rows'], 4)
        self.assertEqual(stats['duplicates_removed'], 1)
        
        # Verify missing value imputation
        # Check that empty cell in payment method is replaced with 'Unknown'
        row_102 = df[df['Transaction ID'] == 'TXN102'].iloc[0]
        self.assertEqual(row_102['Payment Method'], 'Unknown')
        
        # Check that empty cell in City is replaced with 'Unknown'
        row_103 = df[df['Transaction ID'] == 'TXN103'].iloc[0]
        self.assertEqual(row_103['City'], 'Unknown')
        
        # Verify calculation calculations
        # Total amounts should be:
        # TXN101: 2 * 25.00 = 50.00
        # TXN102: 1 * 40.00 = 40.00
        # TXN103: 3 * 30.00 = 90.00
        # Total = 180.00. Transactions = 3. ATV = 180.00 / 3 = 60.00
        self.assertEqual(stats['total_revenue'], 180.00)
        self.assertEqual(stats['total_transactions'], 3)
        self.assertEqual(stats['atv'], 60.00)

    def test_database_operations(self):
        # Process and insert
        df, stats = data_processor.clean_data(self.csv_path)
        database.insert_transactions(df, "test.csv", stats, self.db_path)
        
        # Query KPIs
        kpis = database.get_kpis(self.db_path)
        self.assertEqual(kpis['total_revenue'], 180.00)
        self.assertEqual(kpis['total_transactions'], 3)
        self.assertEqual(kpis['atv'], 60.00)
        self.assertEqual(kpis['total_customers'], 3)
        self.assertEqual(kpis['total_items_sold'], 6) # 2 (TXN101) + 1 (TXN102) + 3 (TXN103) = 6
        
        # Query monthly trend
        monthly = database.get_monthly_revenue_trend(self.db_path)
        self.assertEqual(len(monthly), 1)
        self.assertEqual(monthly[0]['month_key'], '2026-07')
        self.assertEqual(monthly[0]['total_revenue'], 180.00)
        
        # Query repeat rate
        repeats = database.get_repeat_customers(self.db_path)
        # All 3 customers (CUST201, CUST202, CUST203) made 1 order each (after deduplication). So 0 repeat customers.
        self.assertEqual(repeats['total_customers'], 3)
        self.assertEqual(repeats['repeat_customers'], 0)
        self.assertEqual(repeats['repeat_rate'], 0.0)

    def test_report_generation(self):
        # Process and insert
        df, stats = data_processor.clean_data(self.csv_path)
        database.insert_transactions(df, "test.csv", stats, self.db_path)
        
        # Generate PDF Report
        pdf_out = tempfile.mktemp(suffix=".pdf")
        try:
            report_generator.generate_pdf_report(self.db_path, pdf_out)
            self.assertTrue(os.path.exists(pdf_out))
            self.assertGreater(os.path.getsize(pdf_out), 0)
        finally:
            if os.path.exists(pdf_out):
                os.remove(pdf_out)
                
        # Generate Excel Report
        xlsx_out = tempfile.mktemp(suffix=".xlsx")
        try:
            report_generator.generate_excel_report(self.db_path, xlsx_out)
            self.assertTrue(os.path.exists(xlsx_out))
            self.assertGreater(os.path.getsize(xlsx_out), 0)
        finally:
            if os.path.exists(xlsx_out):
                os.remove(xlsx_out)

if __name__ == '__main__':
    unittest.main()
