# Copyright 2020 Ecosoft Co., Ltd (http://ecosoft.co.th/)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.addons.base.tests.common import BaseCommon


class TestBasePartnerCompanyGroup(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_model = cls.env["res.partner"]
        cls.company = cls.partner_model.create(
            {"name": "Test Company", "vat": "BE0477472701"}
        )
        cls.contact = cls.partner_model.create(
            {"name": "Test Contact", "type": "contact", "parent_id": cls.company.id}
        )

    def test_base_partner_company_group(self):
        self.company.write({"company_group_id": self.company.id})
        self.assertEqual(self.company.company_group_id, self.contact.company_group_id)

    def test_action_view_company_group_members(self):
        action = self.company.action_view_company_group_members()
        self.assertEqual(action["res_model"], "res.partner")
        self.assertEqual(len(action["domain"]), 1)
        field_name, operator, partner_ids = action["domain"][0]
        self.assertEqual((field_name, operator), ("company_group_id", "in"))
        self.assertCountEqual(partner_ids, [self.company.id, self.contact.id])
