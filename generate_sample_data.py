import csv
import random
import uuid
from datetime import datetime, timedelta

def generate_sample_data(filename="sample_transactions.csv", num_records=1000):
    categories = {
        "Electronics": [
            ("PROD1001", "Wireless Mouse", 25.00),
            ("PROD1002", "Bluetooth Speaker", 59.99),
            ("PROD1003", "Smart Watch", 199.99),
            ("PROD1004", "Noise Cancelling Headphones", 149.99),
            ("PROD1005", "Mechanical Keyboard", 89.99)
        ],
        "Fashion": [
            ("PROD2001", "Leather Wallet", 39.99),
            ("PROD2002", "Denim Jacket", 79.99),
            ("PROD2003", "Running Shoes", 65.00),
            ("PROD2004", "Classic Sunglasses", 45.00),
            ("PROD2005", "Cotton T-Shirt", 19.99)
        ],
        "Home & Kitchen": [
            ("PROD3001", "Coffee Maker", 89.99),
            ("PROD3002", "Air Fryer", 120.00),
            ("PROD3003", "Blender", 49.99),
            ("PROD3004", "Stainless Steel Water Bottle", 24.99),
            ("PROD3005", "Chef Knife Set", 135.00)
        ],
        "Office Supplies": [
            ("PROD4001", "Ergonomic Desk Chair", 189.99),
            ("PROD4002", "LED Desk Lamp", 29.99),
            ("PROD4003", "Notebook Planner", 15.50),
            ("PROD4004", "Gel Pen Pack (10 colors)", 12.00),
            ("PROD4005", "Monitor Stand", 34.99)
        ],
        "Sports & Outdoors": [
            ("PROD5001", "Yoga Mat", 29.99),
            ("PROD5002", "Dumbbell Set (20 lbs)", 45.00),
            ("PROD5003", "Camping Tent", 120.00),
            ("PROD5004", "Sleeping Bag", 39.99),
            ("PROD5005", "Hiking Backpack", 75.00)
        ]
    }
    
    customers = [
        ("CUST1001", "Liam Neeson"), ("CUST1002", "Emma Watson"), ("CUST1003", "Noah Smith"),
        ("CUST1004", "Olivia Johnson"), ("CUST1005", "William Brown"), ("CUST1006", "Ava Davis"),
        ("CUST1007", "James Miller"), ("CUST1008", "Isabella Wilson"), ("CUST1009", "Benjamin Moore"),
        ("CUST1010", "Sophia Taylor"), ("CUST1011", "Lucas Anderson"), ("CUST1012", "Mia Thomas"),
        ("CUST1013", "Alexander Jackson"), ("CUST1014", "Charlotte White"), ("CUST1015", "Daniel Harris"),
        ("CUST1016", "Amelia Martin"), ("CUST1017", "Henry Thompson"), ("CUST1018", "Harper Garcia"),
        ("CUST1019", "Joseph Martinez"), ("CUST1020", "Evelyn Robinson"), ("CUST1021", "David Clark"),
        ("CUST1022", "Abigail Rodriguez"), ("CUST1023", "Oliver Lewis"), ("CUST1024", "Emily Lee"),
        ("CUST1025", "Samuel Walker"), ("CUST1026", "Elizabeth Hall"), ("CUST1027", "Sebastian Allen"),
        ("CUST1028", "Sofia Young"), ("CUST1029", "Logan King"), ("CUST1030", "Avery Wright"),
        ("CUST1031", "Matthew Lopez"), ("CUST1032", "Ella Hill"), ("CUST1033", "Jackson Scott"),
        ("CUST1034", "Madison Green"), ("CUST1035", "Levi Adams"), ("CUST1036", "Scarlett Baker"),
        ("CUST1037", "John Doe"), ("CUST1038", "Jane Smith"), ("CUST1039", "Bob Johnson"),
        ("CUST1040", "Alice Cooper")
    ]
    
    # We want a small pool of customers to ensure duplicate purchases (repeats)
    # Let's expand customer list to 100 entries but keep them identifiable
    for i in range(41, 150):
        customers.append((f"CUST{1000+i}", f"Customer Ref {i}"))
        
    payment_methods = ["Card", "UPI", "Cash on Delivery", "Net Banking", "Wallet"]
    cities = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "San Diego", "Dallas", "San Jose"]
    
    start_date = datetime.now() - timedelta(days=365)
    
    records = []
    
    # Generate unique transaction sequence
    current_txn = 10001
    
    for i in range(num_records):
        txn_id = f"TXN{current_txn}"
        current_txn += 1
        
        # Pick customer
        cust_id, cust_name = random.choice(customers)
        
        # Pick category and product
        category = random.choice(list(categories.keys()))
        prod_id, prod_name, unit_price = random.choice(categories[category])
        
        quantity = random.randint(1, 4)
        total_amount = round(quantity * unit_price, 2)
        
        # Date distribution
        random_days = random.randint(0, 364)
        random_hours = random.randint(0, 23)
        random_minutes = random.randint(0, 59)
        random_seconds = random.randint(0, 59)
        order_date = (start_date + timedelta(days=random_days, hours=random_hours, minutes=random_minutes, seconds=random_seconds)).strftime("%Y-%m-%d %H:%M:%S")
        
        payment = random.choice(payment_methods)
        city = random.choice(cities)
        
        # Introduce a few missing values in payment method or city for cleaning demo
        if i in [15, 87, 243, 401, 755]:
            payment = ""
        if i in [34, 112, 333, 678, 912]:
            city = ""
            
        records.append([
            txn_id, cust_id, cust_name, prod_id, prod_name,
            category, quantity, unit_price, total_amount,
            order_date, payment, city
        ])
        
    # Introduce some duplicate records to clean
    duplicates = [
        # Exactly identical transactions
        records[10].copy(),
        records[55].copy(),
        records[120].copy(),
        records[450].copy(),
        records[780].copy()
    ]
    
    for dup in duplicates:
        # insert at random positions
        records.insert(random.randint(0, len(records)), dup)
        
    # Write to CSV
    headers = [
        "Transaction ID", "Customer ID", "Customer Name", "Product ID", "Product Name",
        "Category", "Quantity", "Unit Price", "Total Amount",
        "Order Date", "Payment Method", "City"
    ]
    
    with open(filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(records)
        
    print(f"Successfully generated {len(records)} sample transactions in {filename}.")

if __name__ == "__main__":
    generate_sample_data()
