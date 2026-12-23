# Copyright 2017-2018 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResPartnerCompanyType(models.Model):
    _name = "res.partner.company.type"
    _description = "Partner Company Type"

    name = fields.Char(string="Title", required=True, translate=True)
    shortcut = fields.Char(string="Abbreviation", translate=True)
    country_ids = fields.Many2many("res.country", string="Countries")
    state_ids = fields.Many2many(
        "res.country.state",
        string="States",
        domain="[('country_id', 'in', country_ids)]",
    )

    @api.depends("name", "shortcut")
    def _compute_display_name(self):
        for record in self:
            name = record.name or ""
            if record.shortcut:
                name = f"{name} - {record.shortcut}"
            record.display_name = name

    @api.constrains("name", "shortcut")
    def _check_unique_name_shortcut(self):
        for rec in self:
            if (
                self.search_count(
                    [
                        ("id", "!=", rec.id),
                        ("name", "=", rec.name),
                        ("shortcut", "=", rec.shortcut),
                    ]
                )
                > 0
            ):
                if rec.shortcut:
                    raise ValidationError(
                        self.env._(
                            "Name (%(name)s) already exists with this "
                            "shortcut (%(shortcut)s)!",
                            name=rec.name,
                            shortcut=rec.shortcut,
                        )
                    )
                raise ValidationError(
                    self.env._("Name (%(name)s) already exists!", name=rec.name)
                )
