import os
import sqlite3
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

DB_FILE = "ecommerce_analysis.db"

# PDF Canvas helper to draw background & page numbers
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_elements(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_elements(self, page_count):
        self.saveState()
        
        # Color codes (Premium palette: Deep Slate and Teal accents)
        primary_color = colors.HexColor("#1e293b") # Slate 800
        accent_color = colors.HexColor("#0f766e")  # Teal 700
        
        # Draw header (on pages after the first page)
        if self._pageNumber > 1:
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#64748b")) # Slate 500
            self.drawString(54, 750, "E-Commerce Transaction Analysis Report")
            self.drawRightString(letter[0] - 54, 750, "ATV Analytics")
            self.setStrokeColor(colors.HexColor("#cbd5e1")) # Slate 200
            self.setLineWidth(0.5)
            self.line(54, 742, letter[0] - 54, 742)
            
        # Draw footer
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#64748b"))
        self.drawString(54, 36, "Confidential - Business Intelligence Report")
        self.drawRightString(letter[0] - 54, 36, f"Page {self._pageNumber} of {page_count}")
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.5)
        self.line(54, 50, letter[0] - 54, 50)
        
        self.restoreState()


def generate_pdf_report(db_path=DB_FILE, output_path="ecommerce_report.pdf"):
    """
    Generates a beautifully styled PDF report summarizing the transaction analysis.
    """
    # 1. Fetch data from SQLite
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # KPIs
    cursor.execute("""
    SELECT 
        COALESCE(SUM(total_amount), 0) as total_revenue,
        COUNT(transaction_id) as total_transactions,
        COALESCE(SUM(total_amount) / NULLIF(COUNT(transaction_id), 0), 0) as atv,
        COUNT(DISTINCT customer_id) as total_customers
    FROM transactions
    """)
    kpis = dict(cursor.fetchone())
    
    # Monthly sales
    df_monthly = pd.read_sql_query("""
    SELECT 
        strftime('%Y-%m', order_date) as Month,
        SUM(total_amount) as Revenue,
        COUNT(transaction_id) as Transactions,
        SUM(total_amount) / COUNT(transaction_id) as ATV
    FROM transactions
    GROUP BY Month
    ORDER BY Month ASC
    """, conn)
    
    # Category sales
    df_category = pd.read_sql_query("""
    SELECT 
        category as Category,
        SUM(total_amount) as Revenue,
        COUNT(transaction_id) as Transactions,
        SUM(total_amount) / COUNT(transaction_id) as ATV
    FROM transactions
    GROUP BY category
    ORDER BY Revenue DESC
    """, conn)
    
    # Top 5 Customers
    df_customers = pd.read_sql_query("""
    SELECT 
        customer_id as ID,
        customer_name as Name,
        SUM(total_amount) as Spending,
        COUNT(transaction_id) as Orders,
        SUM(total_amount) / COUNT(transaction_id) as ATV
    FROM transactions
    GROUP BY customer_id
    ORDER BY Spending DESC
    LIMIT 5
    """, conn)
    
    # Repeat rate
    cursor.execute("SELECT COUNT(DISTINCT customer_id) FROM transactions")
    total_cust = cursor.fetchone()[0]
    
    cursor.execute("""
    WITH customer_orders AS (
        SELECT customer_id, COUNT(transaction_id) as order_count
        FROM transactions
        GROUP BY customer_id
    )
    SELECT COUNT(customer_id) FROM customer_orders WHERE order_count > 1
    """)
    repeat_cust = cursor.fetchone()[0]
    repeat_rate = (repeat_cust / total_cust * 100) if total_cust > 0 else 0.0
    
    conn.close()

    # 2. Build PDF Document
    # Setup document geometry (Margins of 0.75 in = 54 pt)
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=72 # Space for footer
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Palette definition
    slate_800 = colors.HexColor("#1e293b")
    teal_700 = colors.HexColor("#0f766e")
    slate_500 = colors.HexColor("#64748b")
    grey_100 = colors.HexColor("#f1f5f9")
    grey_200 = colors.HexColor("#e2e8f0")
    
    # Custom Styles
    title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=slate_800,
        spaceAfter=10
    )
    
    subtitle_style = ParagraphStyle(
        'CoverSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        textColor=slate_500,
        spaceAfter=30
    )
    
    h1_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=18,
        textColor=teal_700,
        spaceBefore=18,
        spaceAfter=10,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'BodyText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=slate_800,
        spaceAfter=10
    )
    
    kpi_title_style = ParagraphStyle(
        'KPITitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=slate_500,
        alignment=1 # Center
    )
    
    kpi_val_style = ParagraphStyle(
        'KPIValue',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=teal_700,
        alignment=1 # Center
    )
    
    tbl_hdr_style = ParagraphStyle(
        'TableHdr',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.white
    )
    
    tbl_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=slate_800
    )

    story = []
    
    # Title & Metadata
    story.append(Paragraph("E-Commerce Transaction Analysis", title_style))
    story.append(Paragraph(f"Executive Intelligence Report & ATV Performance Metrics | Generated: {pd.Timestamp.now().strftime('%B %d, %Y')}", subtitle_style))
    story.append(Spacer(1, 10))
    
    # Executive Summary Paragraph
    story.append(Paragraph("<b>Executive Summary</b>", h1_style))
    exec_summary_text = (
        "This report provides an in-depth performance analysis of transactional data, evaluating customer purchasing "
        "trends and customer segmentation with a focus on the <b>Average Transaction Value (ATV)</b> metric. "
        "ATV represents the average amount spent by a customer in a single transaction. By monitoring ATV, the business "
        "can measure order size, evaluate the success of bundling strategies, and track the effectiveness of marketing campaigns."
    )
    story.append(Paragraph(exec_summary_text, body_style))
    story.append(Spacer(1, 12))
    
    # KPI Grid (styled table)
    kpi_data = [
        [
            Paragraph("Total Revenue", kpi_title_style),
            Paragraph("Total Orders", kpi_title_style),
            Paragraph("Average Transaction Value", kpi_title_style),
            Paragraph("Unique Customers", kpi_title_style)
        ],
        [
            Paragraph(f"${kpis['total_revenue']:,.2f}", kpi_val_style),
            Paragraph(f"{kpis['total_transactions']:,}", kpi_val_style),
            Paragraph(f"${kpis['atv']:,.2f}", kpi_val_style),
            Paragraph(f"{kpis['total_customers']:,}", kpi_val_style)
        ]
    ]
    
    kpi_table = Table(kpi_data, colWidths=[125, 125, 125, 129])
    kpi_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), grey_100),
        ('BOX', (0,0), (-1,-1), 1, grey_200),
        ('INNERGRID', (0,0), (-1,-1), 0.5, grey_200),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 12),
        ('BOTTOMPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 20))
    
    # Monthly Trends Section
    story.append(Paragraph("Monthly Performance Trends", h1_style))
    story.append(Paragraph("A summary of sales revenue and ATV performance by month over the dataset period.", body_style))
    
    # Generate Monthly Table Data
    monthly_rows = [[
        Paragraph("Month", tbl_hdr_style),
        Paragraph("Revenue", tbl_hdr_style),
        Paragraph("Transactions", tbl_hdr_style),
        Paragraph("Average Transaction Value (ATV)", tbl_hdr_style)
    ]]
    for idx, row in df_monthly.iterrows():
        monthly_rows.append([
            Paragraph(str(row['Month']), tbl_cell_style),
            Paragraph(f"${row['Revenue']:,.2f}", tbl_cell_style),
            Paragraph(f"{int(row['Transactions']):,}", tbl_cell_style),
            Paragraph(f"${row['ATV']:,.2f}", tbl_cell_style)
        ])
        
    monthly_table = Table(monthly_rows, colWidths=[100, 130, 110, 164])
    monthly_table_style = [
        ('BACKGROUND', (0,0), (-1,0), teal_700),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, grey_200),
    ]
    # Add alternating rows
    for r in range(1, len(monthly_rows)):
        if r % 2 == 0:
            monthly_table_style.append(('BACKGROUND', (0,r), (-1,r), grey_100))
    monthly_table.setStyle(TableStyle(monthly_table_style))
    story.append(monthly_table)
    
    # Force page break for customer and category details to ensure clean spacing
    story.append(PageBreak())
    
    # Category Breakdown Section
    story.append(Paragraph("Product Category Analysis", h1_style))
    story.append(Paragraph("Analysis of transactional volume and value distributed across primary product lines.", body_style))
    
    category_rows = [[
        Paragraph("Category", tbl_hdr_style),
        Paragraph("Revenue", tbl_hdr_style),
        Paragraph("Transactions", tbl_hdr_style),
        Paragraph("Average Transaction Value (ATV)", tbl_hdr_style)
    ]]
    for idx, row in df_category.iterrows():
        category_rows.append([
            Paragraph(str(row['Category']), tbl_cell_style),
            Paragraph(f"${row['Revenue']:,.2f}", tbl_cell_style),
            Paragraph(f"{int(row['Transactions']):,}", tbl_cell_style),
            Paragraph(f"${row['ATV']:,.2f}", tbl_cell_style)
        ])
    category_table = Table(category_rows, colWidths=[130, 120, 110, 144])
    category_table_style = [
        ('BACKGROUND', (0,0), (-1,0), teal_700),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, grey_200),
    ]
    for r in range(1, len(category_rows)):
        if r % 2 == 0:
            category_table_style.append(('BACKGROUND', (0,r), (-1,r), grey_100))
    category_table.setStyle(TableStyle(category_table_style))
    story.append(category_table)
    story.append(Spacer(1, 15))
    
    # Top Customers Section
    story.append(Paragraph("Top Customer Analysis", h1_style))
    story.append(Paragraph(f"Top 5 high-value customer accounts. The overall customer repeat purchase rate is <b>{repeat_rate:.2f}%</b>.", body_style))
    
    customer_rows = [[
        Paragraph("Customer ID", tbl_hdr_style),
        Paragraph("Customer Name", tbl_hdr_style),
        Paragraph("Total Spending", tbl_hdr_style),
        Paragraph("Orders Count", tbl_hdr_style),
        Paragraph("Customer ATV", tbl_hdr_style)
    ]]
    for idx, row in df_customers.iterrows():
        customer_rows.append([
            Paragraph(str(row['ID']), tbl_cell_style),
            Paragraph(str(row['Name']), tbl_cell_style),
            Paragraph(f"${row['Spending']:,.2f}", tbl_cell_style),
            Paragraph(f"{int(row['Orders']):,}", tbl_cell_style),
            Paragraph(f"${row['ATV']:,.2f}", tbl_cell_style)
        ])
    customer_table = Table(customer_rows, colWidths=[80, 140, 100, 80, 104])
    customer_table_style = [
        ('BACKGROUND', (0,0), (-1,0), teal_700),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, grey_200),
    ]
    for r in range(1, len(customer_rows)):
        if r % 2 == 0:
            customer_table_style.append(('BACKGROUND', (0,r), (-1,r), grey_100))
    customer_table.setStyle(TableStyle(customer_table_style))
    story.append(customer_table)
    
    # Add Recommendations section
    story.append(Spacer(1, 20))
    story.append(Paragraph("Business Recommendations to Increase ATV", h1_style))
    recommendations = (
        "1. <b>Implement Cross-Selling & Product Bundling:</b> Package frequently bought-together items (e.g. mouse + keyboard) at a slight discount to increase quantity per order.<br/>"
        "2. <b>Threshold-Based Promotions:</b> Offer 'Free Shipping' or a percentage discount for orders exceeding a specific basket value (e.g. 10-20% above current ATV).<br/>"
        "3. <b>Loyalty Rewards:</b> Introduce point accelerators or VIP clubs for customers exceeding premium spend thresholds to boost repeat orders."
    )
    story.append(Paragraph(recommendations, body_style))
    
    # Build Document using our dynamic NumberedCanvas for header/footer page numbers
    doc.build(story, canvasmaker=NumberedCanvas)


def generate_excel_report(db_path=DB_FILE, output_path="ecommerce_report.xlsx"):
    """
    Generates a beautifully formatted Excel report using openpyxl.
    """
    # 1. Fetch data from SQLite
    conn = sqlite3.connect(db_path)
    
    df_summary = pd.read_sql_query("""
    SELECT 
        COALESCE(SUM(total_amount), 0) as 'Total Revenue',
        COUNT(transaction_id) as 'Total Transactions',
        COALESCE(SUM(total_amount) / NULLIF(COUNT(transaction_id), 0), 0) as 'Average Transaction Value (ATV)',
        COUNT(DISTINCT customer_id) as 'Total Customers'
    FROM transactions
    """, conn)
    
    df_monthly = pd.read_sql_query("""
    SELECT 
        strftime('%Y-%m', order_date) as Month,
        SUM(total_amount) as Revenue,
        COUNT(transaction_id) as Transactions,
        SUM(total_amount) / COUNT(transaction_id) as ATV
    FROM transactions
    GROUP BY Month
    ORDER BY Month ASC
    """, conn)
    
    df_category = pd.read_sql_query("""
    SELECT 
        category as Category,
        SUM(total_amount) as Revenue,
        COUNT(transaction_id) as Transactions,
        SUM(total_amount) / COUNT(transaction_id) as ATV
    FROM transactions
    GROUP BY category
    ORDER BY Revenue DESC
    """, conn)
    
    df_customers = pd.read_sql_query("""
    SELECT 
        customer_id as 'Customer ID',
        customer_name as 'Customer Name',
        SUM(total_amount) as 'Total Spending',
        COUNT(transaction_id) as 'Order Count',
        SUM(total_amount) / COUNT(transaction_id) as 'Customer ATV'
    FROM transactions
    GROUP BY customer_id
    ORDER BY 'Total Spending' DESC
    LIMIT 20
    """, conn)
    
    conn.close()
    
    # 2. Build Workbook
    wb = Workbook()
    
    # Setup styles
    font_family = "Segoe UI"
    title_font = Font(name=font_family, size=16, bold=True, color="1E293B")
    section_font = Font(name=font_family, size=12, bold=True, color="0F766E")
    header_font = Font(name=font_family, size=10, bold=True, color="FFFFFF")
    bold_font = Font(name=font_family, size=10, bold=True)
    regular_font = Font(name=font_family, size=10)
    
    header_fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid") # Teal header
    summary_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid") # Light grey summary
    zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid") # Very light grey
    
    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )
    
    double_bottom_border = Border(
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='double', color='1E293B')
    )

    # Sheet 1: Executive Summary
    ws_summary = wb.active
    ws_summary.title = "Executive Summary"
    ws_summary.views.sheetView[0].showGridLines = True
    
    ws_summary["A1"] = "E-Commerce Transaction ATV Analysis Summary"
    ws_summary["A1"].font = title_font
    
    ws_summary["A3"] = "Key Performance Indicators"
    ws_summary["A3"].font = section_font
    
    # Table headers
    kpi_headers = ["KPI Metric", "Value"]
    for col_idx, header in enumerate(kpi_headers, 1):
        cell = ws_summary.cell(row=5, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="left" if col_idx==1 else "right")
        
    kpi_rows = [
        ["Total Revenue", df_summary.loc[0, "Total Revenue"]],
        ["Total Transactions (Orders)", df_summary.loc[0, "Total Transactions"]],
        ["Average Transaction Value (ATV)", df_summary.loc[0, "Average Transaction Value (ATV)"]],
        ["Total Unique Customers", df_summary.loc[0, "Total Customers"]]
    ]
    
    for row_idx, data in enumerate(kpi_rows, 6):
        c1 = ws_summary.cell(row=row_idx, column=1, value=data[0])
        c2 = ws_summary.cell(row=row_idx, column=2, value=data[1])
        c1.font = regular_font
        c2.font = bold_font
        c1.border = thin_border
        c2.border = thin_border
        
        # Formatting values
        if "Revenue" in data[0] or "ATV" in data[0]:
            c2.number_format = "$#,##0.00"
            c2.alignment = Alignment(horizontal="right")
        else:
            c2.number_format = "#,##0"
            c2.alignment = Alignment(horizontal="right")
            
    # Sheet 2: Monthly Trends
    ws_monthly = wb.create_sheet(title="Monthly Trends")
    ws_monthly.views.sheetView[0].showGridLines = True
    ws_monthly["A1"] = "Monthly Performance Analytics"
    ws_monthly["A1"].font = title_font
    
    # Headers
    headers_monthly = ["Month", "Revenue", "Transactions", "ATV"]
    for col_idx, header in enumerate(headers_monthly, 1):
        cell = ws_monthly.cell(row=3, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center" if col_idx==1 else "right")
        
    for r_idx, row in df_monthly.iterrows():
        row_num = r_idx + 4
        c1 = ws_monthly.cell(row=row_num, column=1, value=row["Month"])
        c2 = ws_monthly.cell(row=row_num, column=2, value=row["Revenue"])
        c3 = ws_monthly.cell(row=row_num, column=3, value=row["Transactions"])
        c4 = ws_monthly.cell(row=row_num, column=4, value=row["ATV"])
        
        c1.alignment = Alignment(horizontal="center")
        c2.number_format = "$#,##0.00"
        c3.number_format = "#,##0"
        c4.number_format = "$#,##0.00"
        
        for c in [c1, c2, c3, c4]:
            c.font = regular_font
            c.border = thin_border
            if row_num % 2 == 0:
                c.fill = zebra_fill
                
    # Add Total row
    tot_row = len(df_monthly) + 4
    ws_monthly.cell(row=tot_row, column=1, value="Total / Avg").font = bold_font
    ws_monthly.cell(row=tot_row, column=1).alignment = Alignment(horizontal="center")
    ws_monthly.cell(row=tot_row, column=1).border = double_bottom_border
    
    c_rev_total = ws_monthly.cell(row=tot_row, column=2, value=f"=SUM(B4:B{tot_row-1})")
    c_rev_total.font = bold_font
    c_rev_total.number_format = "$#,##0.00"
    c_rev_total.border = double_bottom_border
    
    c_txn_total = ws_monthly.cell(row=tot_row, column=3, value=f"=SUM(C4:C{tot_row-1})")
    c_txn_total.font = bold_font
    c_txn_total.number_format = "#,##0"
    c_txn_total.border = double_bottom_border
    
    c_atv_avg = ws_monthly.cell(row=tot_row, column=4, value=f"=AVERAGE(D4:D{tot_row-1})")
    c_atv_avg.font = bold_font
    c_atv_avg.number_format = "$#,##0.00"
    c_atv_avg.border = double_bottom_border

    # Sheet 3: Category Analysis
    ws_cat = wb.create_sheet(title="Category Breakdown")
    ws_cat.views.sheetView[0].showGridLines = True
    ws_cat["A1"] = "Product Category Breakdown"
    ws_cat["A1"].font = title_font
    
    headers_cat = ["Category", "Revenue", "Transactions", "ATV"]
    for col_idx, header in enumerate(headers_cat, 1):
        cell = ws_cat.cell(row=3, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="left" if col_idx==1 else "right")
        
    for r_idx, row in df_category.iterrows():
        row_num = r_idx + 4
        c1 = ws_cat.cell(row=row_num, column=1, value=row["Category"])
        c2 = ws_cat.cell(row=row_num, column=2, value=row["Revenue"])
        c3 = ws_cat.cell(row=row_num, column=3, value=row["Transactions"])
        c4 = ws_cat.cell(row=row_num, column=4, value=row["ATV"])
        
        c2.number_format = "$#,##0.00"
        c3.number_format = "#,##0"
        c4.number_format = "$#,##0.00"
        
        for c in [c1, c2, c3, c4]:
            c.font = regular_font
            c.border = thin_border
            if row_num % 2 == 0:
                c.fill = zebra_fill
                
    # Sheet 4: Top Customers
    ws_cust = wb.create_sheet(title="Top Customers")
    ws_cust.views.sheetView[0].showGridLines = True
    ws_cust["A1"] = "Top 20 Customers by Spending"
    ws_cust["A1"].font = title_font
    
    headers_cust = ["Customer ID", "Customer Name", "Total Spending", "Order Count", "Customer ATV"]
    for col_idx, header in enumerate(headers_cust, 1):
        cell = ws_cust.cell(row=3, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="left" if col_idx <= 2 else "right")
        
    for r_idx, row in df_customers.iterrows():
        row_num = r_idx + 4
        c1 = ws_cust.cell(row=row_num, column=1, value=row["Customer ID"])
        c2 = ws_cust.cell(row=row_num, column=2, value=row["Customer Name"])
        c3 = ws_cust.cell(row=row_num, column=3, value=row["Total Spending"])
        c4 = ws_cust.cell(row=row_num, column=4, value=row["Order Count"])
        c5 = ws_cust.cell(row=row_num, column=5, value=row["Customer ATV"])
        
        c3.number_format = "$#,##0.00"
        c4.number_format = "#,##0"
        c5.number_format = "$#,##0.00"
        
        for c in [c1, c2, c3, c4, c5]:
            c.font = regular_font
            c.border = thin_border
            if row_num % 2 == 0:
                c.fill = zebra_fill

    # Auto-adjust column widths for all sheets
    for sheet in wb.worksheets:
        for col in sheet.columns:
            max_len = 0
            col_letter = col[0].column_letter
            for cell in col:
                if cell.value:
                    val_str = str(cell.value)
                    if len(val_str) > max_len:
                        max_len = len(val_str)
            # Add padding
            sheet.column_dimensions[col_letter].width = max(max_len + 3, 12)
            
    wb.save(output_path)


def generate_csv_report(db_path=DB_FILE, output_path="ecommerce_export.csv"):
    """
    Dumps all transaction records to CSV.
    """
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("SELECT * FROM transactions ORDER BY order_date DESC", conn)
    conn.close()
    
    # Rename columns to standard readable names for exporting
    df.columns = [
        "Transaction ID", "Customer ID", "Customer Name", "Product ID", "Product Name",
        "Category", "Quantity", "Unit Price", "Total Amount", "Order Date",
        "Payment Method", "City"
    ]
    
    df.to_csv(output_path, index=False, encoding='utf-8')
