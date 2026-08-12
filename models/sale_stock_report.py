# -*- coding: utf-8 -*-
from odoo import tools, fields, models, api
from odoo.osv import expression


class SaleStockReport(models.Model):
    _name = 'sale.stock.report'
    _description = 'Sale & Stock Report'
    _auto = False
    _order = 'product_id'

    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    product_category_id = fields.Many2one('product.category', string='Product Category', readonly=True)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Vendor', readonly=True)
    pos_config_id = fields.Many2one('pos.config', string='POS', readonly=True)
    company_id = fields.Many2one('res.company', string='Company', readonly=True)

    stock_qty = fields.Float(string='Stock Qty', readonly=True)
    sale_qty = fields.Float(string='Sale Qty', readonly=True)
    sale_date = fields.Date(string='Sale Date', readonly=True)
    is_stock_row = fields.Boolean(string='Is Stock Row', readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW %s AS (
                SELECT row_number() OVER () AS id, x.* FROM (

                    -- STOCK ROWS: current stock, sale_date always NULL
                    SELECT
                        sq.product_id AS product_id,
                        pt.categ_id AS product_category_id,
                        sw.id AS warehouse_id,
                        sp.partner_id AS partner_id,
                        NULL::int AS pos_config_id,
                        sq.company_id AS company_id,
                        sq.quantity AS stock_qty,
                        0.0 AS sale_qty,
                        NULL::date AS sale_date,
                        TRUE AS is_stock_row
                    FROM stock_quant sq
                    JOIN stock_location sl ON sl.id = sq.location_id
                    LEFT JOIN stock_warehouse sw ON sw.view_location_id = sl.location_id
                    JOIN product_product pp ON pp.id = sq.product_id
                    JOIN product_template pt ON pt.id = pp.product_tmpl_id
                    LEFT JOIN product_supplierinfo sp ON sp.product_tmpl_id = pt.id
                    WHERE sl.usage = 'internal'

                    UNION ALL

                    -- SALE ORDER ROWS
                    SELECT
                        sol.product_id AS product_id,
                        pt.categ_id AS product_category_id,
                        so.warehouse_id AS warehouse_id,
                        sp.partner_id AS partner_id,
                        NULL::int AS pos_config_id,
                        so.company_id AS company_id,
                        0.0 AS stock_qty,
                        SUM(sol.product_uom_qty) AS sale_qty,
                        so.date_order::date AS sale_date,
                        FALSE AS is_stock_row
                    FROM sale_order_line sol
                    JOIN sale_order so ON so.id = sol.order_id
                    JOIN product_product pp ON pp.id = sol.product_id
                    JOIN product_template pt ON pt.id = pp.product_tmpl_id
                    LEFT JOIN product_supplierinfo sp ON sp.product_tmpl_id = pt.id
                    WHERE so.state IN ('sale', 'done')
                    GROUP BY sol.product_id, pt.categ_id, so.warehouse_id,
                             sp.partner_id, so.company_id, so.date_order::date

                    UNION ALL

                    -- POS ORDER ROWS
                    SELECT
                        pol.product_id AS product_id,
                        pt.categ_id AS product_category_id,
                        spt.warehouse_id AS warehouse_id,
                        sp.partner_id AS partner_id,
                        po.config_id AS pos_config_id,
                        po.company_id AS company_id,
                        0.0 AS stock_qty,
                        SUM(pol.qty) AS sale_qty,
                        po.date_order::date AS sale_date,
                        FALSE AS is_stock_row
                    FROM pos_order_line pol
                    JOIN pos_order po ON po.id = pol.order_id
                    JOIN product_product pp ON pp.id = pol.product_id
                    JOIN product_template pt ON pt.id = pp.product_tmpl_id
                    LEFT JOIN product_supplierinfo sp ON sp.product_tmpl_id = pt.id
                    LEFT JOIN pos_config pc ON pc.id = po.config_id
                    LEFT JOIN stock_picking_type spt ON spt.id = pc.picking_type_id
                    WHERE po.state IN ('paid', 'done', 'invoiced')
                    GROUP BY pol.product_id, pt.categ_id, spt.warehouse_id,
                             sp.partner_id, po.config_id, po.company_id, po.date_order::date

                ) x
            )
        """ % self._table)

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None, access_rights_uid=None):
        domain = self._protect_stock_rows(domain)
        return super()._search(domain, offset=offset, limit=limit, order=order,
                                access_rights_uid=access_rights_uid)

    def _protect_stock_rows(self, domain):
        """Any filter touching sale_date must never hide Stock rows.
        Stock rows always have sale_date = NULL, so a normal date-range
        filter would remove them. We OR any sale_date condition with
        'is_stock_row = True' so Stock rows always pass through,
        no matter which date filter the user picks (quick, custom, or
        the standard month/quarter/year picker)."""
        if not domain:
            return domain

        date_leaves = []
        other_leaves = []
        for leaf in domain:
            if isinstance(leaf, (list, tuple)) and len(leaf) == 3 and leaf[0] == 'sale_date':
                date_leaves.append(leaf)
            else:
                other_leaves.append(leaf)

        if not date_leaves:
            return domain

        date_domain = expression.AND([[leaf] for leaf in date_leaves])
        protected = expression.OR([[('is_stock_row', '=', True)], date_domain])

        non_date_domain = [leaf for leaf in other_leaves if leaf not in ('&', '|', '!')]
        return expression.AND([non_date_domain, protected]) if non_date_domain else protected