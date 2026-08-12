# Sale & Stock Report — Odoo 17

A custom Odoo 17 module that adds a Pivot report combining current Stock Qty with date-filterable Sale Qty, under **Inventory → Reporting**.

## Features

- **Pivot Report** — "Sale & Stock Report" menu item under Inventory → Reporting.
- **Stock Qty** — always shows current, real-time stock (sourced from `stock.quant`, same as Odoo's standard Locations report). Never affected by any date filter.
- **Sale Qty** — combines confirmed Sale Orders and POS Orders, and is fully affected by the date filter (quick filters, custom filters, and the standard month/quarter/year picker all work).
- **Group By** — Product, Warehouse, Product Category, Vendor, and POS.
- Built on Odoo's standard Pivot View, so Measures switch, Flip Axis, Expand All, and Export to Excel all come for free.

## How the Date Filter Works

The report is built from two kinds of rows:
- **Stock rows** — one per product/warehouse, with `sale_date` always `NULL`.
- **Sale rows** — one per product/warehouse/day sold, with a real `sale_date`.

A `_search()` override on the model automatically protects Stock rows from any date filter: whenever a domain touches `sale_date`, it is OR'ed with `is_stock_row = True`, so Stock rows are never filtered out — no matter which date filter the user applies (quick filter, custom filter, or the standard picker).

## Installation

1. Copy the `sale_stock_report` folder into your Odoo custom addons directory.
2. Add that directory to `addons_path` in `odoo.conf`:

addons_path = C:\path\to\odoo\addons,C:\path\to\custom-addons

3. Restart the Odoo server:

python odoo-bin -c odoo.conf -i sale_stock_report

4. In Odoo, go to **Apps → Update Apps List**, search for "Sale & Stock Report", and click **Activate**.
5. Go to **Inventory → Reporting → Sale & Stock Report**.

## Module Structure

sale_stock_report/
├── init.py
├── manifest.py
├── models/
│ ├── init.py
│ └── sale_stock_report.py # SQL-based report model (_auto = False)
├── security/
│ └── ir.model.access.csv # Read-only access for internal users
└── views/
└── sale_stock_report_views.xml # Pivot view, search filters, menu


## Tech Notes

- Built and tested on **Odoo 17.0**.
- Depends on: `stock`, `sale`, `point_of_sale`.
- The model is a database SQL view (`_auto = False`), combining `stock.quant`, `sale.order.line`, and `pos.order.line` via `UNION ALL`.
- No data is stored or duplicated — the view is read-only and always reflects live data.

## Author

Faraz — Kaspar