# Copyright 2017-2018 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = "res.partner"

    partner_company_type_id = fields.Many2one(
        comodel_name="res.partner.company.type", string="Legal Entity Type"
    )

    @api.constrains("country_id", "state_id", "partner_company_type_id")
    def _check_partner_company_type_country_state(self):
        for rec in self:
            company_type = rec.partner_company_type_id
            if not company_type:
                continue
            if company_type.country_ids and rec.country_id not in (
                company_type.country_ids
            ):
                raise ValidationError(
                    self.env._(
                        "You must select a Legal Entity Type from the country "
                        "of the partner address."
                    )
                )
            if company_type.state_ids and rec.state_id not in company_type.state_ids:
                raise ValidationError(
                    self.env._(
                        "You must select a Legal Entity Type from the state "
                        "of the partner address."
                    )
                )
