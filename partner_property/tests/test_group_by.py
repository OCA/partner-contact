# Copyright 2026 Jan-Marten Veddeler
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestGroupBy(HttpCase):
    def test_group_by_menu(self):
        self.env.ref("base.main_company").write(
            {
                "partner_properties_definition_company": [
                    {"name": "segment", "string": "Segment", "type": "char"}
                ],
                "partner_properties_definition_person": [
                    {"name": "hobby", "string": "Hobby", "type": "char"}
                ],
            }
        )
        self.start_tour(
            "/odoo/action-base.action_partner_form",
            "partner_property_group_by",
            login="admin",
        )
