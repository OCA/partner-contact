from lxml import etree

from odoo.fields import Domain
from odoo.tests import tagged
from odoo.tools.safe_eval import safe_eval

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestPartnerRefVisibility(BaseCommon):
    _test_user_groups = ("base.group_user", "base.group_partner_manager")

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Partner = cls.env["res.partner"]
        cls.company_partner, cls.other_partner, cls.no_code_partner = Partner.create(
            [
                {
                    "name": "Example Supply",
                    "is_company": True,
                    "ref": "TEST-AC-100",
                    "email": "sales@example-supply.test",
                },
                {
                    "name": "Other Supplier",
                    "ref": "TEST-AC-1000",
                    "street": "Beacon Road",
                },
                {"name": "No Code Contact"},
            ]
        )
        cls.child = Partner.create(
            {"name": "Child Buyer", "parent_id": cls.company_partner.id}
        )
        cls.partners = (
            cls.company_partner | cls.other_partner | cls.no_code_partner | cls.child
        )

    def test_display_names_respect_own_code_parent_fallback_and_opt_out(self):
        """A buyer can identify partners by code and request plain labels."""
        self.assertEqual(
            self.company_partner.display_name, "[TEST-AC-100] Example Supply"
        )
        self.assertEqual(
            self.child.display_name, "[TEST-AC-100] Example Supply, Child Buyer"
        )
        self.assertEqual(self.no_code_partner.display_name, "No Code Contact")
        self.assertEqual(
            self.child.with_context(show_partner_ref="false").display_name,
            "Example Supply, Child Buyer",
        )
        self.assertEqual(
            self.child.display_name, "[TEST-AC-100] Example Supply, Child Buyer"
        )
        self.company_partner.ref = "TEST-AC-200"
        self.assertEqual(
            self.child.display_name, "[TEST-AC-200] Example Supply, Child Buyer"
        )
        self.child.ref = "TEST-AC-201"
        self.assertEqual(
            self.child.display_name, "[TEST-AC-201] Example Supply, Child Buyer"
        )

    def test_display_names_accept_string_opt_out(self):
        """An integration can hide the code with a string context value."""
        for flag, expected in (
            ("false", "Example Supply"),
            (" OFF ", "Example Supply"),
            ("0", "Example Supply"),
            ("true", "[TEST-AC-100] Example Supply"),
            ("unexpected", "[TEST-AC-100] Example Supply"),
            (None, "[TEST-AC-100] Example Supply"),
        ):
            with self.subTest(flag=flag):
                self.assertEqual(
                    self.company_partner.with_context(
                        show_partner_ref=flag
                    ).display_name,
                    expected,
                )

    def test_autocomplete_still_finds_partial_codes_and_displays_them(self):
        """A buyer can type part of a code in a relational picker."""
        Partner = self.env["res.partner"]
        domain = [("id", "in", self.partners.ids)]
        self.assertEqual(
            dict(Partner.name_search("test-ac-10", domain=domain)),
            {
                self.company_partner.id: "[TEST-AC-100] Example Supply",
                self.other_partner.id: "[TEST-AC-1000] Other Supplier",
            },
        )
        formatted_child = self.child.with_context(formatted_display_name=True)
        plain_formatted_label = formatted_child.with_context(
            show_partner_ref="false"
        ).display_name
        self.assertEqual(
            formatted_child.display_name, f"[TEST-AC-100] {plain_formatted_label}"
        )

    def test_contacts_name_search_matches_exact_codes_and_partial_contact_details(self):
        """A full code selects its owner, but a user can still search by details."""
        Partner = self.env["res.partner"]
        arch = Partner.get_view(
            self.env.ref("base.view_res_partner_filter").id, "search"
        )["arch"]
        name_search = etree.fromstring(arch).find("field[@name='name']")
        fixture_domain = Domain("id", "in", self.partners.ids)
        for term, expected in (
            ("TEST-AC-100", self.company_partner),
            ("TEST-AC-10", Partner),
            ("supplier", self.other_partner),
            ("sales@", self.company_partner),
            ("beacon", self.other_partner),
        ):
            with self.subTest(term=term):
                domain = Domain(
                    safe_eval(name_search.get("filter_domain"), {"self": term})
                )
                self.assertEqual(Partner.search(fixture_domain & domain), expected)

    def test_contacts_list_offers_readonly_reference_column_after_name(self):
        """A user can enable the separate Reference column in the Contacts list."""
        Partner = self.env["res.partner"]
        arch = Partner.get_view(self.env.ref("base.view_partner_tree").id, "list")[
            "arch"
        ]
        name_column = etree.fromstring(arch).find("field[@name='complete_name']")
        reference_column = name_column.getnext()
        self.assertEqual(reference_column.get("name"), "ref")
        self.assertEqual(reference_column.get("optional"), "hide")
        self.assertTrue(safe_eval(reference_column.get("readonly")))
