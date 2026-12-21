# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.addons.base.tests.common import BaseCommon


class TestPartnerPhoneExtension(BaseCommon):
    def test_phone_extension_in_views(self):
        for view_ref in ("base.view_partner_form", "base.view_partner_simple_form"):
            arch = self.env["res.partner"].get_view(self.env.ref(view_ref).id)["arch"]
            self.assertIn('name="phone_extension"', arch)

    def test_phone_extension(self):
        partner = self.env["res.partner"].create(
            {
                "name": "Test Partner",
                "phone": "+34 600 000 000",
                "phone_extension": "12",
            }
        )
        self.assertEqual(partner.phone_extension, "12")
