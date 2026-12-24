# Copyright 2023 Camptocamp SA
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)
from odoo.exceptions import UserError

from odoo.addons.base.tests.common import BaseCommon


class TestUmlautSearch(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ae_partners = cls._create_partners("Maeller", "Mäller")
        cls.oe_partners = cls._create_partners("Moeller", "Möller")
        cls.ue_partners = cls._create_partners("Mueller", "Müller")
        cls.ss_partners = cls._create_partners("Alessandro", "Aleßandro")
        cls.partners = (
            cls.ae_partners | cls.oe_partners | cls.ue_partners | cls.ss_partners
        )

    @classmethod
    def _create_partners(cls, *names):
        return cls.env["res.partner"].create([{"name": name} for name in names])

    def _name_search(self, name, partners, **kwargs):
        results = self.env["res.partner"].name_search(
            name, domain=[("id", "in", partners.ids)], **kwargs
        )
        return [partner_id for partner_id, _name in results]

    def _smart_search(self, operator, value, partners):
        return (
            self.env["res.partner"]
            .search([("smart_search", operator, value), ("id", "in", partners.ids)])
            .ids
        )

    def test_name_search(self):
        for name, expected in (
            ("Mae", self.ae_partners),
            ("Mä", self.ae_partners),
            ("Moe", self.oe_partners),
            ("Mö", self.oe_partners),
            ("Mue", self.ue_partners),
            ("Mü", self.ue_partners),
            ("Aless", self.ss_partners),
            ("Aleß", self.ss_partners),
        ):
            found_ids = self._name_search(name, self.partners)
            self.assertCountEqual(found_ids, expected.ids)

    def test_smart_search(self):
        for name, expected in (
            ("Mae", self.ae_partners),
            ("Mä", self.ae_partners),
            ("Moe", self.oe_partners),
            ("Mö", self.oe_partners),
            ("Mue", self.ue_partners),
            ("Mü", self.ue_partners),
            ("Aless", self.ss_partners),
            ("Aleß", self.ss_partners),
        ):
            found_ids = self._smart_search("ilike", name, self.partners)
            self.assertCountEqual(found_ids, expected.ids)

    def test_any_order_and_mixed_spelling(self):
        partners = self._create_partners(
            "Götz Müller", "Goetz Mueller", "Götz Mueller", "Goetz Müller"
        )
        for name in ("Müller Götz", "Mueller Goetz", "Mueller Götz", "Müller Goetz"):
            self.assertCountEqual(self._name_search(name, partners), partners.ids)
            self.assertCountEqual(
                self._smart_search("ilike", name, partners), partners.ids
            )

    def test_name_search_words_in_order_first(self):
        partners = self._create_partners("Anna Berta", "Berta Zoe Anna")
        self.assertEqual(
            self._name_search("Berta Anna", partners), [partners[1].id, partners[0].id]
        )

    def test_name_search_limit(self):
        self.assertEqual(
            self._name_search("Müller", self.ue_partners, limit=1),
            [self.ue_partners[1].id],
        )
        self.assertCountEqual(
            self._name_search("Müller", self.ue_partners, limit=None),
            self.ue_partners.ids,
        )

    def test_name_search_other_operator(self):
        self.assertEqual(
            self._name_search("Müller", self.ue_partners, operator="="),
            [self.ue_partners[1].id],
        )

    def test_smart_search_other_operator(self):
        self.assertCountEqual(
            self._smart_search("not ilike", "Müller", self.partners),
            (self.partners - self.ue_partners).ids,
        )
        with self.assertRaises(UserError):
            self._smart_search("=", "Müller", self.partners)

    def test_smart_search_value(self):
        self.assertFalse(self.ue_partners[0].smart_search)
