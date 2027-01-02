# Copyright 2026 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.tests import Form

from .common import PartnerAffiliateCommon


class TestPartnerAffiliate(PartnerAffiliateCommon):
    def test_00_affiliate_address_survives_parent_save(self):
        """Test an affiliate keeps its own address when an existing parent is saved."""
        with Form(self.parent) as parent_form:
            self._add_affiliate(parent_form)

        affiliate = self.parent.affiliate_ids
        self.assertRecordValues(
            affiliate,
            [
                {
                    **self.affiliate_address,
                    "type": "other",
                    "is_company": True,
                    "parent_id": self.parent.id,
                    "company_id": self.parent.company_id.id,
                }
            ],
        )
        self.assertRecordValues(self.parent, [self.parent_address])
        with Form(self.parent) as parent_form:
            parent_form.name = "Renamed Parent Company"
        self.assertRecordValues(affiliate, [self.affiliate_address])

    def test_01_affiliate_address_survives_new_parent_save(self):
        """Test an affiliate keeps its own address when both companies are new."""
        with Form(self.partner_model) as parent_form:
            parent_form.vat = "BE0477472702"
            parent_form.name = "New Parent Company"
            self._fill_address(parent_form, self.parent_address)
            self._add_affiliate(parent_form)

        parent = parent_form.record
        self.assertRecordValues(parent, [self.parent_address])
        self.assertRecordValues(
            parent.affiliate_ids,
            [{**self.affiliate_address, "type": "other", "parent_id": parent.id}],
        )

    def test_02_multiple_affiliates_keep_separate_addresses(self):
        """Test affiliates created together retain their respective addresses."""
        second_address = {**self.affiliate_address, "street": "30 Second Street"}
        with Form(self.parent) as parent_form:
            self._add_affiliate(parent_form)
            self._add_affiliate(parent_form, "Second Affiliate", second_address)

        self.assertRecordValues(
            self.parent.affiliate_ids.sorted("id"),
            [
                {**self.affiliate_address, "type": "other"},
                {**second_address, "type": "other"},
            ],
        )

    def test_03_address_changes_preserve_affiliate_independence(self):
        """Test contacts share address changes while affiliates stay independent."""
        with Form(self.parent) as parent_form:
            self._add_affiliate(parent_form)
        affiliate = self.parent.affiliate_ids
        contact = self.partner_model.create(
            {"name": "Company Contact", "type": "contact", "parent_id": self.parent.id}
        )

        affiliate.write({"street": "Updated Affiliate Street"})
        self.assertRecordValues(self.parent, [self.parent_address])
        self.assertRecordValues(contact, [self.parent_address])

        self.parent.write({"street": "Updated Parent Street"})
        self.assertRecordValues(
            affiliate,
            [{**self.affiliate_address, "street": "Updated Affiliate Street"}],
        )
        self.assertRecordValues(
            contact, [{**self.parent_address, "street": "Updated Parent Street"}]
        )

    def test_04_new_affiliate_keeps_edited_address(self):
        """Test an address typed on a new affiliate replaces the parent prefill.

        The affiliate is created from the main partner form, where the address
        type is not shown and stays "contact".
        """
        with Form(
            self.partner_model.with_context(default_is_affiliate=True)
        ) as affiliate_form:
            affiliate_form.name = "Affiliate Company"
            affiliate_form.parent_id = self.parent
            self.assertEqual(affiliate_form.street, self.parent_address["street"])
            self._fill_address(affiliate_form, self.affiliate_address)

        self.assertRecordValues(
            affiliate_form.record,
            [{**self.affiliate_address, "type": "contact", "is_company": True}],
        )
        self.assertRecordValues(self.parent, [self.parent_address])

    def test_05_affiliate_address_edit_stays_on_affiliate(self):
        """Test an affiliate address edit reaches its contacts, not its parent."""
        affiliate = self.partner_model.create(
            {
                "name": "Affiliate Company",
                "is_affiliate": True,
                "parent_id": self.parent.id,
                **self.affiliate_address,
            }
        )
        affiliate_contact = self.partner_model.create(
            {"name": "Affiliate Contact", "parent_id": affiliate.id}
        )
        self.assertRecordValues(
            affiliate | affiliate_contact,
            [{**self.affiliate_address, "type": "contact"}] * 2,
        )

        affiliate.write({"street": "Updated Affiliate Street"})

        self.assertRecordValues(self.parent, [self.parent_address])
        self.assertRecordValues(
            affiliate_contact,
            [{**self.affiliate_address, "street": "Updated Affiliate Street"}],
        )

    def test_06_person_contact_still_shares_company_address(self):
        """Test a person contact still shares and syncs its company address."""
        contact = self.partner_model.create(
            {
                "name": "Company Contact",
                "parent_id": self.parent.id,
            }
        )

        self.assertRecordValues(contact, [{**self.parent_address, "type": "contact"}])
        contact.write({"street": "Updated Contact Street"})
        self.assertEqual(self.parent.street, "Updated Contact Street")

    def test_07_imported_affiliate_keeps_its_address(self):
        """Test an affiliate imported with its own address keeps it.

        An import creates the partners with ``load()``, which skips
        ``_fields_sync`` and copies the parent's address on its own.
        """
        address = self.affiliate_address
        result = self.partner_model.load(
            [
                "name",
                "is_affiliate",
                "parent_id/.id",
                "street",
                "street2",
                "city",
                "zip",
                "state_id/.id",
                "country_id/.id",
            ],
            [
                [
                    "Imported Affiliate",
                    "True",
                    str(self.parent.id),
                    address["street"],
                    address["street2"],
                    address["city"],
                    address["zip"],
                    str(address["state_id"]),
                    str(address["country_id"]),
                ]
            ],
        )

        self.assertFalse(result["messages"])
        self.assertRecordValues(
            self.partner_model.browse(result["ids"]),
            [{**address, "type": "contact", "parent_id": self.parent.id}],
        )
        self.assertRecordValues(self.parent, [self.parent_address])

    def test_08_affiliate_hierarchy_and_commercial_entity(self):
        """Test affiliates are companies, their own commercial entity, and nestable."""
        affiliate = self.partner_model.create(
            {
                "name": "Affiliate SubCorp",
                "parent_id": self.parent.id,
                "is_affiliate": True,
            }
        )
        self.assertTrue(affiliate.is_company)
        self.assertEqual(affiliate.commercial_partner_id, affiliate)
        self.assertIn(affiliate, self.parent.affiliate_ids)
        self.assertNotIn(affiliate, self.parent.child_ids)

        action = affiliate.open_commercial_entity()
        self.assertEqual(action["res_id"], affiliate.id)

        sub_affiliate = self.partner_model.create(
            {
                "name": "Nested Sub-Affiliate",
                "parent_id": affiliate.id,
                "is_affiliate": True,
            }
        )
        self.assertTrue(sub_affiliate.is_company)
        self.assertEqual(sub_affiliate.commercial_partner_id, sub_affiliate)
        self.assertIn(sub_affiliate, affiliate.affiliate_ids)
