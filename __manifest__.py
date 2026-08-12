{
    'name': 'Sale & Stock Report',
    'version': '17.0.1.0.0',
    'category': 'Inventory',
    'summary': 'Pivot report combining current Stock with date-filterable Sales Qty',
    'description': """
Sale & Stock Report
====================
- Adds a new Pivot report under Inventory > Reporting > Sale & Stock Report
- Shows current Stock Qty (always today's stock, unaffected by date filters)
- Shows Sales Qty (affected by date filter, combines Sale Orders and POS Orders)
- Group by: Product, Warehouse, Category, Vendor, POS
""",
    'author': 'Faraz',
    'depends': ['stock', 'sale', 'point_of_sale'],
    'data': [
        'security/ir.model.access.csv',
        'views/sale_stock_report_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}