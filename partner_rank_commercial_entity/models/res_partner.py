# Copyright 2025 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, models


class Contact(models.Model):
    _inherit = "res.partner"

    @api.model
    def _commercial_fields(self):
        return super()._commercial_fields() + ["customer_rank", "supplier_rank"]

    def _increase_rank(self, field, n=1):
        # OVERRIDE: to update ranks only on commercial entity level
        if field in ("customer_rank", "supplier_rank"):
            # The rank is written through the ORM, so it is synced to the
            # children as any other commercial field.
            return super(Contact, self.commercial_partner_id)._increase_rank(field, n=n)
        return super()._increase_rank(field, n=n)
