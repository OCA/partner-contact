# Copyright 2026 360ERP (<https://www.360erp.com>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).
from odoo.exceptions import ValidationError

from odoo.addons.base.tests.common import BaseCommon


class TestPartnerCommercialParent(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_model = cls.env["res.partner"]
        cls.holding = cls._create_company("Holding", vat="BE0477472701")
        cls.subsidiary = cls._create_company(
            "Subsidiary", commercial_parent_id=cls.holding.id
        )
        cls.sibling = cls._create_company(
            "Sibling", commercial_parent_id=cls.holding.id
        )
        cls.sub_subsidiary = cls._create_company(
            "Sub-subsidiary", commercial_parent_id=cls.subsidiary.id
        )
        cls.unrelated = cls._create_company("Unrelated")
        cls.companies = (
            cls.holding
            + cls.subsidiary
            + cls.sibling
            + cls.sub_subsidiary
            + cls.unrelated
        )

    @classmethod
    def _create_company(cls, name, **vals):
        return cls.partner_model.create(
            {"name": name, "child_ids": [(0, 0, {"name": f"{name} contact"})], **vals}
        )

    def _search_hierarchy(self, company):
        return self.partner_model.search(
            [
                (
                    "commercial_partner_id.commercial_parent_id",
                    "child_of",
                    company.ids,
                ),
                ("id", "in", (self.companies + self.companies.child_ids).ids),
            ]
        )

    def _assert_hierarchy(self, company, expected):
        self.assertEqual(self._search_hierarchy(company), expected + expected.child_ids)

    def test_commercial_entity(self):
        """Companies in the hierarchy remain their own commercial entity"""
        for company in self.companies:
            self.assertEqual(company.commercial_partner_id, company)
            self.assertEqual(company.child_ids.commercial_partner_id, company)
        self.assertFalse(self.subsidiary.vat)
        self.assertEqual(
            self.holding.commercial_child_ids, self.subsidiary + self.sibling
        )

    def test_hierarchy(self):
        """The hierarchy includes indirect subsidiaries, but not siblings or parents"""
        self._assert_hierarchy(
            self.holding,
            self.holding + self.subsidiary + self.sibling + self.sub_subsidiary,
        )
        self._assert_hierarchy(self.subsidiary, self.subsidiary + self.sub_subsidiary)
        self._assert_hierarchy(self.sibling, self.sibling)
        self._assert_hierarchy(self.unrelated, self.unrelated)

    def test_hierarchy_moved_contact(self):
        """Contacts that leave the company also leave the hierarchy"""
        contact = self.subsidiary.child_ids
        self.assertIn(contact, self._search_hierarchy(self.holding))
        contact.parent_id = self.unrelated
        self.assertNotIn(contact, self._search_hierarchy(self.holding))
        contact.parent_id = self.subsidiary
        self.assertIn(contact, self._search_hierarchy(self.holding))
        contact.parent_id = False
        self.assertFalse(contact.commercial_parent_id)
        self.assertNotIn(
            contact,
            self.partner_model.search(
                [
                    (
                        "commercial_partner_id.commercial_parent_id",
                        "child_of",
                        self.holding.ids,
                    )
                ]
            ),
        )

    def test_no_cycle(self):
        with self.assertRaisesRegex(ValidationError, "recursive commercial parent"):
            self.holding.commercial_parent_id = self.sub_subsidiary
        with self.assertRaisesRegex(ValidationError, "recursive commercial parent"):
            self.unrelated.commercial_parent_id = self.unrelated

    def test_only_commercial_entities(self):
        with self.assertRaisesRegex(ValidationError, "both a parent and a commercial"):
            self.unrelated.child_ids.commercial_parent_id = self.holding
        with self.assertRaisesRegex(ValidationError, "both a parent and a commercial"):
            self.sibling.parent_id = self.unrelated
        with self.assertRaisesRegex(ValidationError, "cannot be a commercial parent"):
            self.unrelated.commercial_parent_id = self.holding.child_ids

    def test_commercial_parent_gets_parent(self):
        """Also when the only subsidiary is archived"""
        self.sibling.commercial_parent_id = False
        self.subsidiary.active = False
        with self.assertRaisesRegex(ValidationError, "of other companies"):
            self.holding.parent_id = self.unrelated

    def _merge(self, src_partner, dst_partner):
        self.env["base.partner.merge.automatic.wizard"]._merge(
            (src_partner + dst_partner).ids, dst_partner
        )

    def test_merge(self):
        self._merge(self.holding, self.unrelated)
        self.assertEqual(
            self.unrelated.commercial_child_ids, self.subsidiary + self.sibling
        )

    def test_merge_commercial_parent_with_contact(self):
        """Also when the only subsidiary is archived"""
        self.sibling.commercial_parent_id = False
        self.subsidiary.active = False
        contact = self.unrelated.child_ids
        with self.assertRaisesRegex(ValidationError, "of other companies"):
            self._merge(self.holding, contact)
        with self.assertRaisesRegex(ValidationError, "of other companies"):
            self._merge(contact, self.holding)

    def test_merge_subsidiary_with_contact(self):
        contact = self.unrelated.child_ids
        with self.assertRaisesRegex(ValidationError, "both a parent and a commercial"):
            self._merge(self.sibling, contact)
        with self.assertRaisesRegex(ValidationError, "both a parent and a commercial"):
            self._merge(contact, self.sibling)
