# Copyright 2026 Baboum
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import Command

from odoo.addons.base.tests.common import BaseCommon


class TestPartnerTeam(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.role_coach = cls.env["res.partner.role"].create({"name": "Coach"})
        cls.role_player = cls.env["res.partner.role"].create({"name": "Player"})
        cls.member = cls.env["res.partner"].create({"name": "Team member"})
        cls.team = cls.env["res.team"].create(
            {
                "name": "First team",
                "rel_team_ids": [
                    Command.create(
                        {
                            "partner_id": cls.member.id,
                            "role_ids": [
                                Command.set((cls.role_coach | cls.role_player).ids)
                            ],
                        }
                    )
                ],
            }
        )

    def test_partner_sees_its_teams_and_roles(self):
        membership = self.member.rel_team_ids
        self.assertEqual(membership.team_id, self.team)
        self.assertEqual(membership.role_ids, self.role_coach | self.role_player)

    def test_partner_in_several_teams(self):
        other_team = self.env["res.team"].create(
            {
                "name": "Second team",
                "rel_team_ids": [
                    Command.create(
                        {
                            "partner_id": self.member.id,
                            "role_ids": [Command.set(self.role_player.ids)],
                        }
                    )
                ],
            }
        )
        self.assertEqual(self.member.rel_team_ids.team_id, self.team | other_team)

    def test_archived_team_is_hidden(self):
        self.team.active = False
        self.assertNotIn(self.team, self.env["res.team"].search([]))

    def test_views_load(self):
        for view_type in ("form", "list", "kanban"):
            self.assertTrue(self.env["res.team"].get_view(view_type=view_type)["arch"])
        partner_arch = self.env["res.partner"].get_view(view_type="form")["arch"]
        self.assertIn("rel_team_ids", partner_arch)
