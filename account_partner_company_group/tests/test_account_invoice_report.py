# Copyright 2026 Ahkio Consulting Oy
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestAccountInvoiceReport(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_group = cls.env["res.partner"].create(
            {"name": "Company Group", "is_company": True}
        )
        cls.partner_a.company_group_id = cls.company_group
        cls.invoice = cls.init_invoice(
            "out_invoice", partner=cls.partner_a, products=cls.product_a, post=True
        )

    def test_move_company_group(self):
        self.assertEqual(self.invoice.company_group_id, self.company_group)

    def test_invoice_report_company_group(self):
        self.env.flush_all()
        report_lines = self.env["account.invoice.report"].search(
            [("move_id", "=", self.invoice.id)]
        )
        self.assertEqual(len(report_lines), 1)
        self.assertEqual(report_lines.company_group_id, self.company_group)

    def test_invoice_report_group_by_company_group(self):
        self.env.flush_all()
        groups = self.env["account.invoice.report"]._read_group(
            [("move_id", "=", self.invoice.id)],
            groupby=["company_group_id"],
            aggregates=["__count"],
        )
        self.assertEqual(groups, [(self.company_group, 1)])
