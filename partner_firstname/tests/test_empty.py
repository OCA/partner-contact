# Copyright 2014-2015 Grupo ESOC <www.grupoesoc.es>
# Copyright 2016 Yannick Vaucher (Camptocamp)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
"""Test situations where names are empty.

To have more accurate results, remove the ``mail`` module before testing.
"""

from psycopg2 import IntegrityError

from odoo.tests import TransactionCase
from odoo.tools import mute_logger

from .. import exceptions as ex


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
    exception = ex.EmptyNamesError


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
