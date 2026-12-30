# Copyright 2026 360ERP (<https://www.360erp.com>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = "res.partner"

    commercial_parent_id = fields.Many2one(
        comodel_name="res.partner",
        domain="[('parent_id', '=', False), ('id', '!=', id)]",
        index=True,
        help="The company that this company is a subsidiary of. Unlike with a regular "
        "parent, this company remains its own commercial entity.",
    )
    commercial_child_ids = fields.One2many(
        comodel_name="res.partner",
        inverse_name="commercial_parent_id",
        string="Subsidiaries",
        context={"active_test": False},
    )

    @api.constrains("commercial_parent_id")
    def _check_commercial_parent_cycle(self):
        if self._has_cycle("commercial_parent_id"):
            raise ValidationError(
                self.env._("You cannot create recursive commercial parent hierarchies.")
            )

    @api.constrains("commercial_parent_id", "parent_id")
    def _check_commercial_parent_entity(self):
        """Only commercial entities can take part in the hierarchy"""
        for partner in self.sudo():
            if partner.parent_id and partner.commercial_parent_id:
                raise ValidationError(
                    self.env._(
                        "%(partner)s cannot have both a parent and a commercial "
                        "parent. Please remove one of them.",
                        partner=partner.display_name,
                    )
                )
            if partner.parent_id and partner.commercial_child_ids:
                raise ValidationError(
                    self.env._(
                        "%(partner)s cannot have a parent, because it is the "
                        "commercial parent of other companies.",
                        partner=partner.display_name,
                    )
                )
            if partner.commercial_parent_id.parent_id:
                raise ValidationError(
                    self.env._(
                        "%(parent)s cannot be a commercial parent, because it has a "
                        "parent itself.",
                        parent=partner.commercial_parent_id.display_name,
                    )
                )
