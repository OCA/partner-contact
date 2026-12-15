# Copyright 2014-2015 Grupo ESOC <www.grupoesoc.es>
# Copyright 2016 Yannick Vaucher (Camptocamp)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
"""Test situations where names are empty.

To have more accurate results, remove the ``mail`` module before testing.
"""

from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase
from odoo.tools import mute_logger


class CompanyCase(TransactionCase):
    """Test ``res.partner`` when it is a company."""

    model = "res.partner"
    # Since Odoo 20.0, a partner is a company when it has a Tax ID
    context = {"default_vat": "BE0477472701"}
    exception = IntegrityError

    def tearDown(self):
        try:
            data = {"name": self.name}
            model = self.env[self.model].with_context(**self.context)
            with self.assertRaises(self.exception), mute_logger("odoo.sql_db"):
                model.create(data)
        finally:
            super().tearDown()

    def test_name_empty_string(self):
        """Test what happens when the name is an empty string."""
        self.name = ""

    def test_name_false(self):
        """Test what happens when the name is ``False``."""
        self.name = False


class PersonCase(CompanyCase):
    """Test ``res.partner`` when it is a person."""

    context = {"default_type": "contact"}
    exception = ValidationError


class AddressCase(TransactionCase):
    """Test ``res.partner`` when it is a address."""

    def test_new_empty_invoice_address(self):
        """Create an invoice patner without name."""
        self.original = self.env["res.partner"].create(
            {"is_company": False, "type": "invoice", "lastname": "", "firstname": ""}
        )
        self.assertIs(self.original.name, False)

    def test_new_empty_shipping_address(self):
        """Create an shipping patner without name."""
        self.original = self.env["res.partner"].create(
            {"is_company": False, "type": "delivery", "lastname": "", "firstname": ""}
        )


class ErrorMessageCase(TransactionCase):
    """Test the message of the error raised when names are missing."""

    def setUp(self):
        super().setUp()
        self.env["ir.config_parameter"].sudo().set_str(
            "partner_firstname.required_fields", "firstname_lastname"
        )

    def _create_error(self, vals):
        model = self.env["res.partner"].with_context(default_type="contact")
        with self.assertRaises(ValidationError) as error:
            model.create(vals)
        return error.exception.args[0]

    def test_error_message_missing_firstname(self):
        """The message names the missing first name."""
        message = self._create_error({"name": "Perico"})
        self.assertIn("First name is required.", message)

    def test_error_message_missing_lastname(self):
        """The message names the missing last name."""
        message = self._create_error({"firstname": "Perico"})
        self.assertIn("Last name is required.", message)

    def test_error_message_no_name(self):
        """Without any name, the default message is kept."""
        partner = self.env["res.partner"].create({"name": "Fïrst Läst"})
        with self.assertRaises(ValidationError) as error:
            partner.write({"firstname": False, "lastname": False})
        self.assertIn("No name is set.", error.exception.args[0])
