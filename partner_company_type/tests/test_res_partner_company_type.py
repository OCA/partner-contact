# Copyright 2017-2018 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.exceptions import ValidationError

from odoo.addons.base.tests.common import BaseCommon


class TestResPartnerCompanyType(BaseCommon):
    _test_user_groups = ("base.group_partner_manager",)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_type_model = cls.env["res.partner.company.type"]
        cls.company_type = cls.company_type_model.create(
            {
                "name": "Test Anonymous Company",
                "shortcut": "AC",
            }
        )
        cls.country_es = cls.env.ref("base.es")
        cls.country_us = cls.env.ref("base.us")
        cls.state_california = cls.env.ref("base.state_us_5")
        cls.state_colorado = cls.env.ref("base.state_us_6")
        cls.partner = cls.env["res.partner"].create(
            {"name": "Test Company", "is_company": True}
        )
        cls.company_type_es = cls.company_type_model.create(
            {
                "name": "Company Type Spain",
                "shortcut": "ESP",
                "country_ids": cls.country_es.ids,
            }
        )
        cls.company_type_us = cls.company_type_model.create(
            {
                "name": "Company Type EEUU",
                "shortcut": "USA",
                "country_ids": cls.country_us.ids,
            }
        )
        cls.company_type_us_ca = cls.company_type_model.create(
            {
                "name": "Company Type EEUU California",
                "shortcut": "CA",
                "country_ids": cls.country_us.ids,
                "state_ids": cls.state_california.ids,
            }
        )
        cls.company_type_us_co = cls.company_type_model.create(
            {
                "name": "Company Type EEUU Colorado",
                "shortcut": "CO",
                "country_ids": cls.country_us.ids,
                "state_ids": cls.state_colorado.ids,
            }
        )

    def test_00_duplicate(self):
        with self.assertRaises(ValidationError):
            self.company_type_model.create(
                {
                    "name": self.company_type.name,
                    "shortcut": self.company_type.shortcut,
                }
            )
        # Same name with another shortcut is allowed (e.g. one per country)
        other = self.company_type_model.create(
            {"name": self.company_type.name, "shortcut": "AC2"}
        )
        self.assertTrue(other)

    def test_00_duplicate_without_shortcut(self):
        self.company_type_model.create({"name": "No Shortcut"})
        with self.assertRaisesRegex(ValidationError, "already exists!"):
            self.company_type_model.create({"name": "No Shortcut"})

    def test_01_display_name(self):
        self.assertEqual(self.company_type.display_name, "Test Anonymous Company - AC")
        no_shortcut = self.company_type_model.create({"name": "No Shortcut"})
        self.assertEqual(no_shortcut.display_name, "No Shortcut")

    def test_02_partner_company_type_country(self):
        self.partner.write(
            {
                "country_id": self.country_es.id,
                "partner_company_type_id": self.company_type_es.id,
            }
        )
        self.assertEqual(self.partner.partner_company_type_id, self.company_type_es)
        with self.assertRaises(ValidationError):
            self.partner.write({"partner_company_type_id": self.company_type_us.id})

    def test_03_partner_company_type_state(self):
        self.partner.write(
            {
                "country_id": self.country_us.id,
                "state_id": self.state_california.id,
                "partner_company_type_id": self.company_type_us_ca.id,
            }
        )
        self.assertEqual(self.partner.partner_company_type_id, self.company_type_us_ca)
        with self.assertRaises(ValidationError):
            self.partner.write({"partner_company_type_id": self.company_type_us_co.id})
