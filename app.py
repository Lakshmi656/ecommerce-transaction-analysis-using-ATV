from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
import os
import sqlite3
import pandas as pd
from werkzeug.utils import secure_filename
import data_processor
import database
import report_generator

app = Flask(__name__)
app.secret_key = "antigravity_secret_key_for_atv_analytics"
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize Database on startup
database.init_db()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    # Check if database has any records
    kpis = database.get_kpis()
    has_data = kpis['total_transactions'] > 0
    import_stats = database.get_recent_import_stats() if has_data else None
    return render_template('upload.html', has_data=has_data, import_stats=import_stats)

@app.route('/upload', methods=['POST'])
def upload_file():
    # Option 1: Load sample data
    if request.form.get('load_sample') == 'true':
        sample_file_path = 'sample_transactions.csv'
        # Check if sample file exists, if not generate it
        if not os.path.exists(sample_file_path):
            import generate_sample_data
            generate_sample_data.generate_sample_data(sample_file_path)
            
        try:
            df, stats = data_processor.clean_data(sample_file_path)
            database.insert_transactions(df, "sample_transactions.csv", stats)
            flash("Successfully loaded sample transaction data!", "success")
            return redirect(url_for('dashboard'))
        except Exception as e:
            flash(f"Error loading sample data: {str(e)}", "danger")
            return redirect(url_for('index'))
            
    # Option 2: Actual File upload
    if 'file' not in request.files:
        flash("No file part in request.", "danger")
        return redirect(url_for('index'))
        
    file = request.files['file']
    if file.filename == '':
        flash("No file selected.", "danger")
        return redirect(url_for('index'))
        
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        try:
            # Clean and process raw file
            df, stats = data_processor.clean_data(file_path)
            # Insert into database
            database.insert_transactions(df, filename, stats)
            
            # Remove temporary file
            if os.path.exists(file_path):
                os.remove(file_path)
                
            flash(f"Successfully processed and imported file: {filename}", "success")
            return redirect(url_for('dashboard'))
        except Exception as e:
            # Clean up file in case of error
            if os.path.exists(file_path):
                os.remove(file_path)
            flash(f"Error processing file: {str(e)}", "danger")
            return redirect(url_for('index'))
    else:
        flash("Unsupported file format. Please upload CSV or Excel files.", "danger")
        return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    kpis = database.get_kpis()
    if kpis['total_transactions'] == 0:
        flash("Please upload transaction data to view the dashboard.", "warning")
        return redirect(url_for('index'))
        
    import_stats = database.get_recent_import_stats()
    return render_template('dashboard.html', kpis=kpis, import_stats=import_stats, active_page='dashboard')

@app.route('/customers')
def customers():
    kpis = database.get_kpis()
    if kpis['total_transactions'] == 0:
        flash("Please upload transaction data to perform customer analysis.", "warning")
        return redirect(url_for('index'))
        
    segments = database.get_customer_segments()
    repeat_stats = database.get_repeat_customers()
    top_customers = database.get_top_customers(10)
    bottom_customers = database.get_bottom_customers(10)
    
    return render_template('customers.html', 
                           segments=segments, 
                           repeat_stats=repeat_stats, 
                           top_customers=top_customers,
                           bottom_customers=bottom_customers,
                           active_page='customers')

@app.route('/sales')
def sales():
    kpis = database.get_kpis()
    if kpis['total_transactions'] == 0:
        flash("Please upload transaction data to perform sales analysis.", "warning")
        return redirect(url_for('index'))
        
    monthly_trends = database.get_monthly_revenue_trend()
    city_sales = database.get_city_sales()
    
    return render_template('sales.html', 
                           monthly_trends=monthly_trends, 
                           city_sales=city_sales,
                           active_page='sales')

@app.route('/transactions')
def transactions():
    kpis = database.get_kpis()
    if kpis['total_transactions'] == 0:
        flash("Please upload transaction data to view transaction history.", "warning")
        return redirect(url_for('index'))
        
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('search', '', type=str)
    per_page = 50
    
    txn_list, total_count = database.get_transactions_page(page, per_page, search_query)
    
    total_pages = (total_count + per_page - 1) // per_page
    
    import_stats = database.get_recent_import_stats()
    
    return render_template('transactions.html', 
                           transactions=txn_list, 
                           page=page, 
                           total_pages=total_pages, 
                           search=search_query,
                           total_count=total_count,
                           import_stats=import_stats,
                           active_page='transactions')

@app.route('/clear')
def clear_data():
    database.clear_db()
    flash("Database cleared successfully.", "info")
    return redirect(url_for('index'))

# Export Endpoints
@app.route('/export/pdf')
def export_pdf():
    pdf_filename = "ecommerce_atv_report.pdf"
    pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], pdf_filename)
    try:
        report_generator.generate_pdf_report(database.DB_FILE, pdf_path)
        return send_file(pdf_path, as_attachment=True, download_name=pdf_filename)
    except Exception as e:
        flash(f"Error generating PDF report: {str(e)}", "danger")
        return redirect(url_for('dashboard'))

@app.route('/export/excel')
def export_excel():
    excel_filename = "ecommerce_atv_report.xlsx"
    excel_path = os.path.join(app.config['UPLOAD_FOLDER'], excel_filename)
    try:
        report_generator.generate_excel_report(database.DB_FILE, excel_path)
        return send_file(excel_path, as_attachment=True, download_name=excel_filename)
    except Exception as e:
        flash(f"Error generating Excel report: {str(e)}", "danger")
        return redirect(url_for('dashboard'))

@app.route('/export/csv')
def export_csv():
    csv_filename = "ecommerce_transactions_cleaned.csv"
    csv_path = os.path.join(app.config['UPLOAD_FOLDER'], csv_filename)
    try:
        report_generator.generate_csv_report(database.DB_FILE, csv_path)
        return send_file(csv_path, as_attachment=True, download_name=csv_filename)
    except Exception as e:
        flash(f"Error exporting CSV: {str(e)}", "danger")
        return redirect(url_for('dashboard'))

# JSON API for Chart.js
@app.route('/api/data')
def api_data():
    kpis = database.get_kpis()
    if kpis['total_transactions'] == 0:
        return jsonify({"error": "No data found"}), 404
        
    monthly_trend = database.get_monthly_revenue_trend()
    category_sales = database.get_category_sales()
    spending_dist = database.get_customer_spending_distribution()
    top_cust = database.get_top_customers(10)
    payment_method = database.get_payment_method_analysis()
    city_sales = database.get_city_sales()
    
    return jsonify({
        "kpis": kpis,
        "monthly_trend": monthly_trend,
        "category_sales": category_sales,
        "spending_distribution": spending_dist,
        "top_customers": top_cust,
        "payment_method": payment_method,
        "city_sales": city_sales
    })

if __name__ == '__main__':
    app.run(debug=True)
