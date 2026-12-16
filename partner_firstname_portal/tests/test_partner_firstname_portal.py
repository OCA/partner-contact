# Copyright 2025 Sylvain LE GAL (GRAP)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).


from odoo import http
from odoo.fields import Command
from odoo.tests.common import HttpCase


class TestPartnerFirstnamePortal(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        country_be = cls.env.ref("base.be")
        # The state is required when partner_country_state_required is installed
        state = cls.env["res.country.state"].search(
            [("country_id", "=", country_be.id)], limit=1
        )
        # Generated with https://www.fakenamegenerator.com
        cls.partner_portal = cls.env["res.partner"].create(
            {
                "name": "Théodule Bernier",
                "email": "theodule_bernier@jourrapide.com",
                "country_id": country_be.id,
                "state_id": state.id,
                "phone": "0487 49 15 23",
                "street": "Hooivelden 198",
                "zip": "4720",
                "city": "La calamine",
            }
        )
        cls.user_portal = cls.env["res.users"].create(
            {
                # "portal" is the login of a demo user
                "login": "portal_firstname_portal",
                "password": "admin",
                "partner_id": cls.partner_portal.id,
                "group_ids": [Command.set([cls.env.ref("base.group_portal").id])],
            }
        )
        cls.base_data = {
            "name": cls.user_portal.partner_id.name,
            "partner_id": cls.user_portal.partner_id.id,
            "country_id": cls.user_portal.country_id.id,
            "state_id": cls.user_portal.state_id.id,
            "email": cls.user_portal.email,
            "phone": cls.user_portal.phone,
            "street": cls.user_portal.street,
            "city": cls.user_portal.city,
            "zip": cls.user_portal.zip,
        }

    def _set_required_field(self, value):
        self.env["ir.config_parameter"].set_param(
            "partner_firstname.required_fields", value
        )

    def _post_account_details(self, **data):
        self.authenticate(self.user_portal.login, "admin")
        data["csrf_token"] = http.Request.csrf_token(self)
        return self.url_open("/my/address/submit", data=data)

    def test_edition_individual_missing_firstname(self):
        self._set_required_field("firstname")
        self._post_account_details(
            **self.base_data,
            lastname="MY LAST NAME portal",
        )
        self.assertEqual(
            self.user_portal.name,
            "Théodule Bernier",
            "Should not change name, if required firstname is missing",
        )

    def test_edition_individual_missing_lastname(self):
        self._set_required_field("lastname")
        self._post_account_details(
            **self.base_data,
            firstname="My First Name portal",
        )
        self.assertEqual(
            self.user_portal.partner_id.name,
            "Théodule Bernier",
            "Should not change name, if required lastname is missing",
        )

    def test_edition_individual_missing_lastname_and_firstname(self):
        self._set_required_field("no")
        self._post_account_details(
            **self.base_data,
        )
        self.assertEqual(
            self.user_portal.partner_id.name,
            "Théodule Bernier",
            "Should not change name, if lastname and firstname is missing",
        )

    def test_edition_individual_with_new_firstname_and_lastname(self):
        self._post_account_details(
            **self.base_data,
            firstname="My First Name portal",
            lastname="MY LAST NAME portal",
        )
        self.assertEqual(
            self.user_portal.partner_id.name, "My First Name portal MY LAST NAME portal"
        )

    def test_edition_company_missing_new_name(self):
        self.user_portal.partner_id.company_type = "company"
        self._post_account_details(**self.base_data)
        self.assertEqual(self.user_portal.partner_id.name, "Théodule Bernier")

    def test_edition_company_with_new_name(self):
        self.user_portal.partner_id.is_company = True
        self.base_data["name"] = "My New Company Name"
        self._post_account_details(**self.base_data)
        self.assertEqual(self.user_portal.partner_id.name, "My New Company Name")

    def test_edition_company_with_new_name_firstname_required(self):
        self._set_required_field("firstname")
        self.user_portal.partner_id.is_company = True
        self.base_data["name"] = "My New Company Name"
        self._post_account_details(**self.base_data)
        self.assertEqual(self.user_portal.partner_id.name, "My New Company Name")

    def _post_new_address(self, firstname, lastname):
        data = dict(self.base_data, name="", address_type="delivery")
        data.pop("partner_id")
        return self._post_account_details(
            **data, firstname=firstname, lastname=lastname
        )

    def test_new_address_individual(self):
        self._post_new_address("New", "ADDRESS")
        address = self.env["res.partner"].search(
            [("parent_id", "=", self.partner_portal.id), ("lastname", "=", "ADDRESS")]
        )
        self.assertEqual(address.name, "New ADDRESS")

    def test_new_address_individual_translated(self):
        # The standard error messages are translated: they can't be matched
        # by their English text.
        self.env["res.lang"]._activate_lang("es_ES")
        self.env["ir.module.module"]._load_module_terms(["portal"], ["es_ES"])
        self.partner_portal.lang = "es_ES"
        response = self._post_new_address("Nueva", "DIRECCION")
        self.assertEqual(response.status_code, 200)
        address = self.env["res.partner"].search(
            [
                ("parent_id", "=", self.partner_portal.id),
                ("lastname", "=", "DIRECCION"),
            ]
        )
        self.assertEqual(address.name, "Nueva DIRECCION")

    def test_new_address_individual_without_names(self):
        self._set_required_field("no")
        count = self.env["res.partner"].search_count([])
        self._post_new_address("", "")
        self.assertEqual(self.env["res.partner"].search_count([]), count)
