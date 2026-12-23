# Copyright 2021 Akretion France (http://www.akretion.com/)
# @author: Alexis de Lattre <alexis.delattre@akretion.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.tests import HttpCase, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestResPartner(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.partner_simple = cls.env["res.partner"].create(
            {
                "name": "Alexia Payet",
                "email": "alexia.payet@akretion.com",
            }
        )
        cls.partner_space_start = cls.env["res.partner"].create(
            {
                "name": "Alexia Payet",
                "email": " alexia.payet@videolan.org",
            }
        )
        cls.partner_space_end = cls.env["res.partner"].create(
            {
                "name": "Alexia Payet",
                "email": "alexia.payet@via.ecp.fr ",
            }
        )
        cls.company1_id = cls.env.ref("base.main_company").id
        partner_company = cls.env["res.partner"].create(
            {
                "name": "Test Company",
                "is_company": True,
                "country_id": cls.env.ref("base.fr").id,
            }
        )
        cls.company2_id = (
            cls.env["res.company"]
            .create(
                {
                    "name": "Test Company",
                    "partner_id": partner_company.id,
                    "currency_id": cls.env.ref("base.EUR").id,
                }
            )
            .id
        )

    def test_partner_duplicate_simple(self):
        partner1 = self.env["res.partner"].create(
            {
                "name": "Test regular",
                "email": "alexis.payet@akretion.com",
            }
        )
        self.assertFalse(partner1.same_email_partner_ids)
        partner2 = self.env["res.partner"].create(
            {
                "name": "Test regular second",
                "email": "alexia.payet@akretion.com",
            }
        )
        partner1.write({"email": "alexia.payet@akretion.com"})
        self.assertIn(self.partner_simple, partner1.same_email_partner_ids)
        self.assertIn(partner2, partner1.same_email_partner_ids)

    def test_partner_duplicate_spaces_caps(self):
        partner2 = self.env["res.partner"].create(
            {
                "name": "Test space",
                "email": "alexia.payet@videolan.org",
            }
        )
        self.assertEqual(partner2.same_email_partner_ids, self.partner_space_start)
        partner2.write({"email": "alexia.payet@videolan.org "})
        self.assertEqual(partner2.same_email_partner_ids, self.partner_space_start)
        partner2.write({"email": " alexia.payet@videolan.org"})
        self.assertEqual(partner2.same_email_partner_ids, self.partner_space_start)
        partner2.write({"email": " Alexia.Payet@videolan.org "})
        self.assertEqual(partner2.same_email_partner_ids, self.partner_space_start)
        partner2.write({"email": "Alexia.Pazet@videolan.org"})
        self.assertFalse(partner2.same_email_partner_ids)
        partner3 = self.env["res.partner"].create(
            {
                "name": "Test space2",
                "email": "Alexia.Payet@via.ecp.fr",
            }
        )
        self.assertEqual(partner3.same_email_partner_ids, self.partner_space_end)
        partner3.write({"email": " Alexia.Payet@via.ecp.fr"})
        self.assertEqual(partner3.same_email_partner_ids, self.partner_space_end)
        partner3.write({"email": " Alexia.Payet@Via.Ecp.Fr "})
        self.assertEqual(partner3.same_email_partner_ids, self.partner_space_end)

    def test_partner_duplicate_multi_company(self):
        partner_company1 = self.env["res.partner"].create(
            {
                "name": "Toto",
                "email": "alexandra.payet@via.ecp.fr",
                "company_id": self.company1_id,
            }
        )
        partner_company2 = self.env["res.partner"].create(
            {
                "name": "Toto",
                "email": "alexandra.payet@via.ecp.fr",
                "company_id": self.company2_id,
            }
        )
        self.assertFalse(partner_company1.same_email_partner_ids)
        self.assertFalse(partner_company2.same_email_partner_ids)
        partner_company2.write({"company_id": False})
        self.assertEqual(partner_company2.same_email_partner_ids, partner_company1)

    def test_partner_duplicate_inaccessible(self):
        """A duplicate the user cannot read is counted, not linked, and reading
        the computed fields raises no AccessError."""
        hidden_partner = self.env["res.partner"].create(
            {"name": "Hidden", "email": "hidden@example.com"}
        )
        # Internal user allowed to create partners (so creation does not trip
        # on unrelated access checks, e.g. base_partner_sequence reading
        # ir.sequence) but blocked from reading the conflicting record.
        groups = self.env.ref("base.group_user") | self.env.ref(
            "base.group_partner_manager"
        )
        restricted_user = self.env["res.users"].create(
            {
                "name": "Restricted",
                "login": "dup_warn_restricted_user",
                "group_ids": [(6, 0, groups.ids)],
            }
        )
        # Global rule (no groups) so it applies to every non-superuser
        # regardless of the user's other groups; match by id to stay
        # independent of fields other modules may populate.
        self.env["ir.access"].create(
            {
                "name": "Hide conflicting partner from everyone",
                "model_id": self.env.ref("base.model_res_partner").id,
                "group_id": False,
                "operation": "crud",
                "domain": f"[('id', '!=', {hidden_partner.id})]",
            }
        )
        partner = (
            self.env["res.partner"]
            .with_user(restricted_user)
            .create({"name": "New", "email": "hidden@example.com"})
        )
        # No link to the inaccessible partner, but it is counted, and no
        # AccessError is raised while reading the computed fields.
        self.assertFalse(partner.same_email_partner_ids)
        self.assertEqual(partner.same_email_inaccessible_count, 1)

    def test_partner_duplicate_parent_child(self):
        parent_partner = self.env["res.partner"].create(
            {
                "name": "Rocket Corp",
                "is_company": True,
                "email": "contact@rocket.com",
            }
        )
        child_partner = self.env["res.partner"].create(
            {
                "name": "M. Dupont",
                "is_company": False,
                "parent_id": parent_partner.id,
                "email": "contact@rocket.com",
            }
        )
        self.assertFalse(parent_partner.same_email_partner_ids)
        self.assertFalse(child_partner.same_email_partner_ids)

    def test_action_open_business_doc(self):
        action = self.partner_simple.action_open_business_doc()
        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "res.partner")
        self.assertEqual(action["res_id"], self.partner_simple.id)
        self.assertEqual(action["view_mode"], "form")
        self.assertEqual(action["target"], "current")


@tagged("post_install", "-at_install")
class TestResPartnerUI(HttpCase):
    def test_duplicate_email_warning_banner_ui(self):
        self.env["res.partner"].create(
            {"name": "Duplicate Alpha", "email": "dup-ui@example.com"}
        )
        partner_b = self.env["res.partner"].create(
            {"name": "Duplicate Beta", "email": "dup-ui@example.com"}
        )
        js_code = """
            (async () => {
                const selector =
                    ".o_field_widget[name='same_email_partner_ids'] button.btn-link";
                const deadline = Date.now() + 15000;
                let btn;
                while (Date.now() < deadline) {
                    btn = document.querySelector(selector);
                    if (btn && btn.textContent.includes("Duplicate Alpha")) {
                        break;
                    }
                    await new Promise((r) => setTimeout(r, 200));
                }
                if (!btn || !btn.textContent.includes("Duplicate Alpha")) {
                    console.error("Duplicate email warning link not rendered");
                    return;
                }
                btn.click();
                while (Date.now() < deadline) {
                    const nextBtn = document.querySelector(selector);
                    if (nextBtn && nextBtn.textContent.includes("Duplicate Beta")) {
                        console.log("test successful");
                        return;
                    }
                    await new Promise((r) => setTimeout(r, 200));
                }
                console.error("Clicking duplicate link did not open target partner");
            })();
        """
        self.browser_js(
            f"/odoo/res.partner/{partner_b.id}",
            js_code,
            login="admin",
        )
