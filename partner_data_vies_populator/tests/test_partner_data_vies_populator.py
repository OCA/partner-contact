# Copyright (C) 2015 Forest and Biomass Romania
# Copyright (C) 2020 NextERP Romania
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from unittest.mock import MagicMock, patch

from odoo.tests import Form, TransactionCase, tagged
from odoo.tools import mute_logger


def mocked_check_vies(vat):
    # Some versions of stdnum might expect a string, others might return an object
    # We simulate a successful response for known test VATs
    vat = str(vat).upper().replace(" ", "")
    res = MagicMock()
    res.valid = True
    if vat == "BE0477472701":
        res.name = "SA ODOO"
        res.address = "Chaussée de Namur 40\n1367 Ramillies"
        res.countryCode = "BE"
    elif vat == "NL001172359B01":
        res.name = "JUMBO SUPERMARKTEN B.V."
        res.address = "RIJKSWEG 00015\n5462CE VEGHEL"
        res.countryCode = "NL"
    elif vat == "FR23334175221":
        # VIES may return a valid entry with no address
        res.name = "NO ADDRESS SA"
        res.address = None
        res.countryCode = "FR"
    else:
        # Default for other VATs to avoid hitting the real service
        res.valid = False
        res.name = "---"
        res.address = "---"
        res.countryCode = vat[:2] if len(vat) > 2 else ""
    return res


class TestPartnerCreateByVAT(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Patch check_vies where it is imported in the model
        cls.patcher = patch(
            "odoo.addons.partner_data_vies_populator.models.res_partner.check_vies",
            side_effect=mocked_check_vies,
        )
        cls.patcher.start()
        # no_state_required is needed for compatibility with
        # partner_country_state_required; test_partner_data_vies_populator opts into the
        # mocked VIES lookups while running under Odoo's test mode.
        cls.partner_model = cls.env["res.partner"].with_context(
            no_state_required=True, test_partner_data_vies_populator=True
        )
        cls.be_country_id = cls.env.ref("base.be").id
        cls.sample_1 = {
            "name": "SA ODOO",
            "address": "Chaussée de Namur 40",
            "zip": "1367",
            "city": "Ramillies",
            "country_code": "BE",
        }

    @classmethod
    def tearDownClass(cls):
        cls.patcher.stop()
        super().tearDownClass()

    def test_create_from_vat1(self):
        # Create an partner from VAT number field
        with Form(self.partner_model) as partner_form:
            partner_form.vat = "be0477472701"
            # Check if the datas fetch correspond with the datas from VIES.
            # address: 'Chaussée de Namur 40\n1367 Ramillies'
            self.assertEqual(partner_form.name, self.sample_1["name"])
            self.assertEqual(partner_form.street, self.sample_1["address"])
            self.assertEqual(
                partner_form.country_id.code, self.sample_1["country_code"]
            )
            self.assertEqual(partner_form.vat, "BE0477472701")
        self.assertTrue(partner_form.record.is_company)

    def test_create_from_vat2nl(self):
        # Create an partner from VAT number field
        with Form(self.partner_model) as partner_form:
            partner_form.vat = "NL001172359B01"
            # Check if the datas fetch correspond with the datas from VIES.
            # address: '\nRIJKSWEG 00015\n5462CE VEGHEL\n'
            self.assertEqual(partner_form.name, "JUMBO SUPERMARKTEN B.V.")
            self.assertEqual(partner_form.country_id.code, "NL")
            self.assertEqual(partner_form.zip, "5462CE")
            self.assertEqual(partner_form.vat, "NL001172359B01")
        self.assertTrue(partner_form.record.is_company)

    def test_company_vat_change(self):
        # Change partner VAT number field
        partner = self._create_company("SA ODOO")
        with Form(partner) as partner_form:
            # Check if the datas fetch correspond with the datas from VIES.
            partner_form.vat = "be0477472701"
            self.assertEqual(partner_form.name, self.sample_1["name"])
            self.assertEqual(partner_form.street, self.sample_1["address"])
            self.assertEqual(
                partner_form.country_id.code, self.sample_1["country_code"]
            )
            self.assertEqual(partner_form.vat, "BE0477472701")

    def test_empty_vat_change(self):
        partner = self._create_company("2")
        with Form(partner) as partner_form:
            partner_form.vat = False
            self.assertEqual(partner_form.name, partner.name)
            self.assertEqual(partner_form.street, False)
            self.assertEqual(partner_form.country_id.id, partner.country_id.id)

    def test_individual_vat_change(self):
        company = self._create_company("Employer")
        partner = self.partner_model.create(
            {
                "name": "3",
                "parent_id": company.id,
                "country_id": self.be_country_id,
            }
        )
        with Form(partner) as partner_form:
            partner_form.vat = "BE0477472701"
            self.assertEqual(partner_form.name, partner.name)
            self.assertEqual(partner_form.street, False)
            self.assertEqual(partner_form.country_id.id, partner.country_id.id)

    def test_vies_missing_address(self):
        # A valid VIES response without an address must not fail
        # and must leave the address fields untouched
        partner = self._create_company("No Address", street="Keep Me 1")
        with Form(partner) as partner_form:
            partner_form.vat = "FR23334175221"
            self.assertEqual(partner_form.name, "NO ADDRESS SA")
            self.assertEqual(partner_form.street, "Keep Me 1")
            self.assertEqual(partner_form.country_id.code, "FR")

    def test_create_direct(self):
        # Partner created with a VAT, e.g. by import or RPC, is populated
        # without relying on the form onchange
        partner = self.partner_model.create(
            {
                "name": "To Replace",
                "vat": "be0477472701",
            }
        )
        self.assertEqual(partner.name, self.sample_1["name"])
        self.assertEqual(partner.street, self.sample_1["address"])
        self.assertEqual(partner.country_id.code, self.sample_1["country_code"])
        self.assertEqual(partner.vat, "BE0477472701")
        self.assertTrue(partner.is_company)

    def test_vies_disabled_in_tests_without_opt_in(self):
        """Partners created by other addons' tests do not query VIES."""
        partner_model = self.env["res.partner"].with_context(no_state_required=True)
        with patch(
            "odoo.addons.partner_data_vies_populator.models.res_partner.check_vies",
            side_effect=mocked_check_vies,
        ) as check_vies_mock:
            partner = partner_model.create({"name": "No Enrichment"})
            partner.vat = "BE0477472701"
        check_vies_mock.assert_not_called()
        self.assertEqual(partner.name, "No Enrichment")

    def test_write_vat(self):
        # Setting the VAT on an existing partner populates the VIES data
        partner = self._create_company("4")
        partner.vat = "BE0477472701"
        self.assertEqual(partner.name, self.sample_1["name"])
        self.assertEqual(partner.street, self.sample_1["address"])

    def test_non_eu_vat_change(self):
        non_eu_country_id = self.env.ref("base.sc").id
        partner = self._create_company(
            "4", country_id=non_eu_country_id, vat="GT11201220K"
        )
        with Form(partner) as partner_form:
            partner_form.vat = "GT1234567 - 1"
            self.assertEqual(partner_form.name, partner.name)

    def _create_company(self, name, **values):
        # In Odoo 20, a standalone partner with a VAT is a company.
        company = self.partner_model.with_context(no_vies_populate=True).create(
            {
                "name": name,
                "vat": "BE0428759497",
                "country_id": self.be_country_id,
                **values,
            }
        )
        self.assertTrue(company.is_company)
        return company.with_env(self.partner_model.env)


@tagged("external", "post_install", "-at_install", "-standard")
class TestPartnerViesLive(TransactionCase):
    # zeep warns that the HTTPS WSDL publishes an HTTP SOAP address.
    @mute_logger("zeep.wsdl.bindings.soap")
    def test_live_vies_lookup(self):
        """A company VAT entered in the partner form is enriched by VIES."""
        partner_model = self.env["res.partner"].with_context(
            no_state_required=True, test_partner_data_vies_populator=True
        )
        with Form(partner_model) as partner_form:
            partner_form.vat = "be0477472701"
            self.assertEqual(partner_form.vat, "BE0477472701")
            self.assertEqual(partner_form.country_id.code, "BE")
            self.assertTrue(partner_form.name)
            self.assertTrue(partner_form.street)
