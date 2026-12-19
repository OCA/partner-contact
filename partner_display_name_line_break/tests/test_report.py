# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from lxml import html

from odoo.tests.common import TransactionCase


class TestPartnerReport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        company = cls.env["res.partner"].create(
            {"name": "Test Company Name", "is_company": True}
        )
        cls.contact = cls.env["res.partner"].create(
            {"name": "Test Partner Name", "parent_id": company.id, "type": "invoice"}
        )
        cls.unnamed_contact = cls.env["res.partner"].create(
            {"name": False, "parent_id": company.id, "type": "invoice"}
        )
        cls.env["ir.ui.view"].create(
            {
                "name": "Partner address report regression",
                "type": "qweb",
                "key": "partner_display_name_line_break.test_report",
                "arch": """
                    <t t-name="partner_display_name_line_break.test_report">
                        <t t-foreach="docs" t-as="partner">
                            <div t-field="partner.self"
                                 t-options='{"widget": "contact",
                                             "fields": ["name", "address"],
                                             "no_marker": True}'/>
                        </t>
                    </t>
                """,
            }
        )
        cls.report = cls.env["ir.actions.report"].create(
            {
                "name": "Partner address report regression",
                "model": "res.partner",
                "report_type": "qweb-html",
                "report_name": "partner_display_name_line_break.test_report",
            }
        )

    def _render_contact(self, partner):
        # The report hook must enable line breaks, not the caller's context.
        rendered, report_type = self.report.with_context(
            lang="en_US"
        )._render_qweb_html(self.report, partner.ids)
        self.assertEqual(report_type, "html")
        return html.fromstring(rendered)

    def test_report_company_and_contact_on_separate_lines(self):
        partner = self.contact.with_context(_two_lines_partner_address=False)
        self.assertEqual(partner.display_name, "Test Company Name, Test Partner Name")
        document = self._render_contact(partner)
        name = document.xpath('//*[@itemprop="name"]')[0]
        self.assertEqual(" ".join(name.itertext()).strip(), "Test Company Name")
        addresses = document.xpath('//*[@itemprop="streetAddress"]')
        self.assertEqual(len(addresses), 1)
        self.assertEqual(addresses[0].text_content().strip(), "Test Partner Name")
        self.assertEqual(partner.display_name, "Test Company Name, Test Partner Name")

    def test_report_unnamed_invoice_contact(self):
        document = self._render_contact(self.unnamed_contact)
        name = document.xpath('//*[@itemprop="name"]')[0]
        self.assertEqual(" ".join(name.itertext()).strip(), "Test Company Name")
        # the type label must not become an address line
        addresses = document.xpath('//*[@itemprop="streetAddress"]')
        self.assertEqual(len(addresses), 0)

    def test_rendering_context_without_docs(self):
        res = self.env["ir.actions.report"]._get_rendering_context(self.report, [], {})
        self.assertEqual(len(res["docs"]), 0)
        self.assertNotIn("_two_lines_partner_address", res["docs"].env.context)
