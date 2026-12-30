# Copyright 2026 ARCME
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from lxml import etree

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged

from ..hooks import post_init_hook


@tagged("post_install", "-at_install")
class TestPartnerMiddlenameSecondLastname(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Partner = cls.env["res.partner"]
        cls.icp = cls.env["ir.config_parameter"].sudo()

    def _set_order(self, order):
        self.icp.set_param("partner_names_order", order)

    def test_compute_name_all_four_fields(self):
        vals = {
            "is_company": False,
            "firstname": "Juan",
            "middlename": "Carlos",
            "lastname": "Pérez",
            "lastname2": "Gómez",
        }
        self._set_order("first_last")
        partner = self.Partner.create(vals)
        self.assertEqual(partner.name, "Juan Carlos Pérez Gómez")

        self._set_order("last_first")
        partner.invalidate_recordset()
        partner._compute_name()
        self.assertEqual(partner.name, "Pérez Gómez Juan Carlos")

        self._set_order("last_first_comma")
        partner.invalidate_recordset()
        partner._compute_name()
        self.assertEqual(partner.name, "Pérez Gómez, Juan Carlos")

    def test_compute_name_partial_combinations(self):
        self._set_order("first_last")
        p_only_mid = self.Partner.create({"middlename": "Carlos"})
        self.assertEqual(p_only_mid.name, "Carlos")

        p_only_last2 = self.Partner.create({"lastname2": "Gómez"})
        self.assertEqual(p_only_last2.name, "Gómez")

        p_three = self.Partner.create(
            {"firstname": "Ana", "lastname": "López", "lastname2": "Díaz"}
        )
        self.assertEqual(p_three.name, "Ana López Díaz")

        p_first_mid = self.Partner.create(
            {"firstname": "Ana", "middlename": "María", "lastname": "López"}
        )
        self.assertEqual(p_first_mid.name, "Ana María López")

        self._set_order("last_first_comma")
        p_last_mid = self.Partner.create({"lastname": "Pérez", "middlename": "Carlos"})
        self.assertEqual(p_last_mid.name, "Pérez, Carlos")

        p_mid_last2 = self.Partner.create(
            {"middlename": "Carlos", "lastname2": "Gómez"}
        )
        self.assertEqual(p_mid_last2.name, "Gómez, Carlos")

        p_only_mid_comma = self.Partner.create({"middlename": "Carlos"})
        self.assertEqual(p_only_mid_comma.name, "Carlos")

        p_only_last2_comma = self.Partner.create({"lastname2": "Gómez"})
        self.assertEqual(p_only_last2_comma.name, "Gómez")

    def test_check_name_constraint(self):
        with self.assertRaises(ValidationError):
            self.Partner.create(
                {
                    "is_company": False,
                    "firstname": False,
                    "middlename": False,
                    "lastname": False,
                    "lastname2": False,
                }
            )

    def test_inverse_name_first_last(self):
        self._set_order("first_last")
        cases = [
            ("Solo", False, False, "Solo", False, "Solo"),
            ("Juan Pérez", "Juan", False, "Pérez", False, "Juan Pérez"),
            (
                "Juan Carlos Pérez",
                "Juan",
                "Carlos",
                "Pérez",
                False,
                "Juan Carlos Pérez",
            ),
            (
                "Juan Carlos Pérez Gómez",
                "Juan",
                "Carlos",
                "Pérez",
                "Gómez",
                "Juan Carlos Pérez Gómez",
            ),
            (
                "Juan Carlos Pérez Gómez Ruiz",
                "Juan",
                "Carlos",
                "Pérez",
                "Gómez Ruiz",
                "Juan Carlos Pérez Gómez Ruiz",
            ),
        ]
        for raw, first, mid, last, last2, expected_name in cases:
            partner = self.Partner.create({"is_company": False, "name": raw})
            self.assertEqual(
                (
                    partner.firstname,
                    partner.middlename,
                    partner.lastname,
                    partner.lastname2,
                ),
                (first, mid, last, last2),
                f"Failed create inverse for {raw!r}",
            )
            self.assertEqual(partner.name, expected_name)

        # Verify write inverse
        partner = self.Partner.create({"is_company": False, "name": "Temp"})
        partner.write({"name": "Ana María López Díaz"})
        self.assertEqual(
            (
                partner.firstname,
                partner.middlename,
                partner.lastname,
                partner.lastname2,
            ),
            ("Ana", "María", "López", "Díaz"),
        )
        self.assertEqual(partner.name, "Ana María López Díaz")

    def test_inverse_name_last_first(self):
        self._set_order("last_first")
        cases = [
            ("Solo", False, False, "Solo", False, "Solo"),
            ("Pérez Juan", "Juan", False, "Pérez", False, "Pérez Juan"),
            (
                "Pérez Juan Carlos",
                "Juan",
                "Carlos",
                "Pérez",
                False,
                "Pérez Juan Carlos",
            ),
            (
                "Pérez Gómez Juan Carlos",
                "Juan",
                "Carlos",
                "Pérez",
                "Gómez",
                "Pérez Gómez Juan Carlos",
            ),
            (
                "Pérez Gómez Juan Carlos Antonio",
                "Juan",
                "Carlos Antonio",
                "Pérez",
                "Gómez",
                "Pérez Gómez Juan Carlos Antonio",
            ),
        ]
        for raw, first, mid, last, last2, expected_name in cases:
            partner = self.Partner.create({"is_company": False, "name": raw})
            self.assertEqual(
                (
                    partner.firstname,
                    partner.middlename,
                    partner.lastname,
                    partner.lastname2,
                ),
                (first, mid, last, last2),
                f"Failed create inverse for {raw!r}",
            )
            self.assertEqual(partner.name, expected_name)

    def test_inverse_name_last_first_comma(self):
        self._set_order("last_first_comma")
        cases = [
            ("Solo", False, False, "Solo", False, "Solo"),
            ("Pérez Gómez", False, False, "Pérez", "Gómez", "Pérez Gómez"),
            ("Pérez, Juan", "Juan", False, "Pérez", False, "Pérez, Juan"),
            (
                "Pérez Gómez, Juan",
                "Juan",
                False,
                "Pérez",
                "Gómez",
                "Pérez Gómez, Juan",
            ),
            (
                "Pérez, Juan Carlos",
                "Juan",
                "Carlos",
                "Pérez",
                False,
                "Pérez, Juan Carlos",
            ),
            (
                "Pérez Gómez, Juan Carlos",
                "Juan",
                "Carlos",
                "Pérez",
                "Gómez",
                "Pérez Gómez, Juan Carlos",
            ),
            (
                "Pérez Gómez Ruiz, Juan Carlos Antonio",
                "Juan",
                "Carlos Antonio",
                "Pérez",
                "Gómez Ruiz",
                "Pérez Gómez Ruiz, Juan Carlos Antonio",
            ),
            (", Juan Carlos", "Juan", "Carlos", False, False, "Juan Carlos"),
        ]
        for raw, first, mid, last, last2, expected_name in cases:
            partner = self.Partner.create({"is_company": False, "name": raw})
            self.assertEqual(
                (
                    partner.firstname,
                    partner.middlename,
                    partner.lastname,
                    partner.lastname2,
                ),
                (first, mid, last, last2),
                f"Failed create inverse for {raw!r}",
            )
            self.assertEqual(partner.name, expected_name)

    def test_company_unaffected(self):
        for order in ("first_last", "last_first", "last_first_comma"):
            self._set_order(order)
            company = self.Partner.create(
                {"is_company": True, "name": "ACME  Corp  SAS"}
            )
            self.assertEqual(company.name, "ACME Corp SAS")
            self.assertEqual(company.lastname, "ACME Corp SAS")
            self.assertFalse(company.firstname)
            self.assertFalse(company.middlename)
            self.assertFalse(company.lastname2)

            copied = company.with_context(lang="en_US").copy()
            self.assertEqual(copied.name, "ACME Corp SAS (copy)")
            self.assertEqual(copied.lastname, "ACME Corp SAS (copy)")
            self.assertFalse(copied.lastname2)

    def test_copy_partner_all_orders(self):
        vals_four = {
            "is_company": False,
            "firstname": "Juan",
            "middlename": "Carlos",
            "lastname": "Pérez",
            "lastname2": "Gómez",
        }
        vals_three = {
            "is_company": False,
            "firstname": "Juan",
            "middlename": "Carlos",
            "lastname": "Pérez",
        }
        for order in ("first_last", "last_first", "last_first_comma"):
            self._set_order(order)
            p4 = self.Partner.create(vals_four)
            c4 = p4.with_context(lang="en_US").copy()
            self.assertEqual(c4.name, f"{p4.name} (copy)")

            p3 = self.Partner.create(vals_three)
            c3 = p3.with_context(lang="en_US").copy()
            self.assertEqual(c3.name, f"{p3.name} (copy)")

    def test_config_settings_labels_and_recalculate(self):
        config = self.env["res.config.settings"].create({})
        labels = dict(config._partner_names_order_selection())
        self.assertEqual(
            labels["first_last"], "Firstname Middlename Lastname SecondLastname"
        )
        self.assertEqual(
            labels["last_first"], "Lastname SecondLastname Firstname Middlename"
        )
        self.assertEqual(
            labels["last_first_comma"],
            "Lastname SecondLastname, Firstname Middlename",
        )

        self._set_order("first_last")
        p_all = self.Partner.create(
            {
                "firstname": "Juan",
                "middlename": "Carlos",
                "lastname": "Pérez",
                "lastname2": "Gómez",
            }
        )
        p_mid_last2 = self.Partner.create(
            {
                "middlename": "Carlos",
                "lastname2": "Gómez",
            }
        )

        config.partner_names_order = "last_first"
        config.action_recalculate_partners_name()
        self.assertEqual(p_all.name, "Pérez Gómez Juan Carlos")
        self.assertEqual(p_mid_last2.name, "Gómez Carlos")

        config.partner_names_order = "last_first_comma"
        config.action_recalculate_partners_name()
        self.assertEqual(p_all.name, "Pérez Gómez, Juan Carlos")
        self.assertEqual(p_mid_last2.name, "Gómez, Carlos")

        config.partner_names_order = "first_last"
        config.action_recalculate_partners_name()
        self.assertEqual(p_all.name, "Juan Carlos Pérez Gómez")
        self.assertEqual(p_mid_last2.name, "Carlos Gómez")

    def test_res_users_creation(self):
        self._set_order("first_last")
        user = self.env["res.users"].create(
            {
                "login": "test_four_names@example.com",
                "firstname": "María",
                "middlename": "Fernanda",
                "lastname": "Torres",
                "lastname2": "Vargas",
            }
        )
        self.assertEqual(user.name, "María Fernanda Torres Vargas")
        self.assertEqual(user.partner_id.name, "María Fernanda Torres Vargas")

    def test_post_init_hook(self):
        self._set_order("first_last")
        partner = self.Partner.create(
            {
                "is_company": False,
                "firstname": "Juan",
                "middlename": "Carlos",
                "lastname": "Pérez",
                "lastname2": "Gómez",
            }
        )
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE res_partner SET name = 'Broken' WHERE id = %s",
            (partner.id,),
        )
        self.env.invalidate_all()
        self.assertEqual(partner.name, "Broken")
        post_init_hook(self.env)
        self.assertEqual(partner.name, "Juan Carlos Pérez Gómez")

    def test_copy_edge_cases(self):
        self._set_order("first_last")
        p4 = self.Partner.create(
            {
                "is_company": False,
                "firstname": "Juan",
                "middlename": "Carlos",
                "lastname": "Pérez",
                "lastname2": "Gómez",
            }
        )
        copied_with_name = p4.copy({"name": "Ana María López Díaz"})
        self.assertEqual(
            (
                copied_with_name.firstname,
                copied_with_name.middlename,
                copied_with_name.lastname,
                copied_with_name.lastname2,
            ),
            ("Ana", "María", "López", "Díaz"),
        )
        self.assertEqual(copied_with_name.name, "Ana María López Díaz")

        solo = self.Partner.create({"is_company": False, "lastname": "Solo"})
        c_fallback = solo.with_context(lang="en_US").copy({"lastname": "Nuevo"})
        self.assertEqual(c_fallback.lastname, "Nuevo")
        self.assertEqual(c_fallback.lastname2, "(copy)")
        self.assertEqual(c_fallback.name, "Nuevo (copy)")

        c_empty = solo.copy({"lastname": "Nuevo", "lastname2": "Segundo"})
        self.assertEqual(c_empty.lastname, "Nuevo")
        self.assertEqual(c_empty.lastname2, "Segundo")
        self.assertEqual(c_empty.name, "Nuevo Segundo")

    def test_inverse_name_clears_previous_fields_and_edge_cases(self):
        self._set_order("first_last")
        p4 = self.Partner.create(
            {
                "is_company": False,
                "firstname": "Juan",
                "middlename": "Carlos",
                "lastname": "Pérez",
                "lastname2": "Gómez",
            }
        )
        p4.write({"name": "Solo"})
        self.assertEqual(
            (p4.firstname, p4.middlename, p4.lastname, p4.lastname2),
            (False, False, "Solo", False),
        )
        self.assertEqual(p4.name, "Solo")

        self.assertEqual(
            self.Partner._get_inverse_name("", False),
            {
                "firstname": False,
                "middlename": False,
                "lastname": False,
                "lastname2": False,
            },
        )

        self._set_order("last_first_comma")
        p_no_first = self.Partner.create({"is_company": False, "name": "Pérez Gómez,"})
        self.assertEqual(
            (
                p_no_first.firstname,
                p_no_first.middlename,
                p_no_first.lastname,
                p_no_first.lastname2,
            ),
            (False, False, "Pérez", "Gómez"),
        )
        self.assertEqual(p_no_first.name, "Pérez Gómez")

        self._set_order("first_last")
        p_mid = self.Partner.create(
            {"is_company": False, "middlename": "Carlos", "name": "Ignored"}
        )
        self.assertEqual(p_mid.name, "Carlos")

        p_last2 = self.Partner.create(
            {"is_company": False, "lastname2": "Gómez", "name": "Ignored"}
        )
        self.assertEqual(p_last2.name, "Gómez")

    def test_views_render_and_field_order(self):
        def _assert_middlename_after_firstname(elements):
            names = [el.get("name") for el in elements]
            self.assertIn("firstname", names)
            self.assertIn("middlename", names)
            self.assertEqual(names.index("middlename"), names.index("firstname") + 1)

        # res.partner form (main + child_ids inner form)
        partner_view = self.Partner.get_view(
            view_id=self.env.ref("base.view_partner_form").id, view_type="form"
        )
        partner_tree = etree.fromstring(partner_view["arch"])
        main_fields = partner_tree.xpath(
            "//div[hasclass('oe_title')]//group/field["
            "@name='firstname' or @name='middlename'"
            " or @name='lastname' or @name='lastname2']"
        )
        _assert_middlename_after_firstname(main_fields)
        self.assertEqual(
            [f.get("name") for f in main_fields],
            [
                "lastname",
                "lastname2",
                "firstname",
                "middlename",
                "lastname",
                "lastname2",
            ],
        )

        child_fields = partner_tree.xpath(
            "//field[@name='child_ids']/form//group/field["
            "@name='firstname' or @name='middlename'"
            " or @name='lastname' or @name='lastname2']"
        )
        _assert_middlename_after_firstname(child_fields)
        self.assertEqual(
            [f.get("name") for f in child_fields],
            [
                "lastname",
                "lastname2",
                "firstname",
                "middlename",
                "lastname",
                "lastname2",
            ],
        )

        # res.partner simple form
        simple_view = self.Partner.get_view(
            view_id=self.env.ref("base.view_partner_simple_form").id, view_type="form"
        )
        simple_tree = etree.fromstring(simple_view["arch"])
        simple_fields = simple_tree.xpath(
            "//group/field[@name='firstname' or @name='middlename'"
            " or @name='lastname' or @name='lastname2']"
        )
        _assert_middlename_after_firstname(simple_fields)
        self.assertEqual(
            [f.get("name") for f in simple_fields],
            [
                "lastname",
                "lastname2",
                "firstname",
                "middlename",
                "lastname",
                "lastname2",
            ],
        )

        # res.users form
        user_view = self.env["res.users"].get_view(
            view_id=self.env.ref("base.view_users_form").id, view_type="form"
        )
        user_tree = etree.fromstring(user_view["arch"])
        user_fields = user_tree.xpath(
            "//group/field[@name='firstname' or @name='middlename'"
            " or @name='lastname' or @name='lastname2']"
        )
        _assert_middlename_after_firstname(user_fields)
        self.assertEqual(
            [f.get("name") for f in user_fields],
            [
                "lastname",
                "lastname2",
                "firstname",
                "middlename",
                "lastname",
                "lastname2",
            ],
        )
