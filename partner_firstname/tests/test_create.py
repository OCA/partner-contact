# Copyright 2015 Grupo ESOC Ingeniería de Servicios, S.L. - Jairo Llopis.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

"""Test default values for models."""

from unittest.mock import patch

from odoo.tests import TransactionCase


class PersonCase(TransactionCase):
    """Test ``res.partner`` when it is a person."""

    context = {"default_is_company": False}
    model = "res.partner"

    def setUp(self):
        super().setUp()
        self.good_values = {
            "firstname": "Núñez",
            "lastname": "Fernán",
            "is_company": self.context["default_is_company"],
        }
        self.good_values["name"] = "{} {}".format(
            self.good_values["firstname"], self.good_values["lastname"]
        )
        self.values = self.good_values.copy()

    def common_operations(self):
        self.record = (
            self.env[self.model].with_context(**self.context).create(self.values)
        )
        for key, value in self.good_values.items():
            self.assertEqual(self.record[key], value, f"Checking key {key}")

    def test_no_name(self):
        """Name is calculated."""
        del self.values["name"]
        self.common_operations()

    def test_wrong_name_value(self):
        """Wrong name value is ignored, name is calculated."""
        self.values["name"] = "BÄD"
        self.common_operations()

    def test_wrong_name_context(self):
        """Wrong name context is ignored, name is calculated."""
        del self.values["name"]
        self.context["default_name"] = "BÄD"
        self.common_operations()

    def test_wrong_name_value_and_context(self):
        """Wrong name value and context is ignored, name is calculated."""
        self.values["name"] = "BÄD1"
        self.context["default_name"] = "BÄD2"
        self.common_operations()


class CompanyCase(TransactionCase):
    """Test ``res.partner`` when it is a company."""

    def test_create_company(self):
        """A partner with a Tax ID is a company: its name is not split."""
        name = "Sôme Company"
        partner = self.env["res.partner"].create({"name": name, "vat": "BE0477472701"})
        self.assertTrue(partner.is_company)
        self.assertEqual(partner.name, name)
        self.assertEqual(partner.lastname, name)
        self.assertFalse(partner.firstname)

    def test_create_company_contact(self):
        """A contact of a company is never a company, its name is split."""
        company = self.env["res.partner"].create(
            {"name": "Sôme Company", "vat": "BE0477472701"}
        )
        partner = self.env["res.partner"].create(
            {"name": "Fïrst Läst", "vat": "BE0477472701", "parent_id": company.id}
        )
        self.assertFalse(partner.is_company)
        self.assertEqual(partner.firstname, "Fïrst")
        self.assertEqual(partner.lastname, "Läst")

    def test_create_company_default_vat(self):
        """A Tax ID given as context default makes the partner a company."""
        name = "Sôme Company"
        partner = (
            self.env["res.partner"]
            .with_context(default_vat="BE0477472701")
            .create({"name": name})
        )
        self.assertTrue(partner.is_company)
        self.assertEqual(partner.lastname, name)
        self.assertFalse(partner.firstname)

    def test_create_default_parent(self):
        """A parent given as context default makes the partner a contact."""
        company = self.env["res.partner"].create(
            {"name": "Sôme Company", "vat": "BE0477472701"}
        )
        partner = (
            self.env["res.partner"]
            .with_context(default_parent_id=company.id)
            .create({"name": "Fïrst Läst", "vat": "BE0477472701"})
        )
        self.assertFalse(partner.is_company)
        self.assertEqual(partner.firstname, "Fïrst")
        self.assertEqual(partner.lastname, "Läst")

    def test_create_is_company_ignored(self):
        """``is_company`` is recomputed on creation: without Tax ID, the partner
        is a person and its name is split."""
        partner = self.env["res.partner"].create(
            {"name": "Fïrst Läst", "is_company": True}
        )
        self.assertFalse(partner.is_company)
        self.assertEqual(partner.firstname, "Fïrst")
        self.assertEqual(partner.lastname, "Läst")

    def test_create_compute_is_company_overridden(self):
        """Overrides of ``_compute_is_company`` (e.g. by localizations) are
        followed when splitting names."""
        partner_cls = type(self.env["res.partner"])

        def _compute_is_company(records):
            for record in records:
                record.is_company = bool(record.ref)

        with patch.object(partner_cls, "_compute_is_company", _compute_is_company):
            company = self.env["res.partner"].create(
                {"name": "Sôme Company", "ref": "COMPANY"}
            )
            person = self.env["res.partner"].create(
                {"name": "Fïrst Läst", "vat": "BE0477472701"}
            )
        self.assertEqual(company.lastname, "Sôme Company")
        self.assertFalse(company.firstname)
        self.assertEqual(person.firstname, "Fïrst")
        self.assertEqual(person.lastname, "Läst")
