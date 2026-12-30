# Copyright 2026 360ERP (<https://www.360erp.com>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).
from odoo import api, models


class BasePartnerMergeAutomaticWizard(models.TransientModel):
    _inherit = "base.partner.merge.automatic.wizard"

    @api.model
    def _update_values(self, src_partners, dst_partner):
        """Check the hierarchy explicitly, as the merge can bypass the constraint

        Links to the source partners are updated in SQL, and validation errors on
        the parent of the destination partner are ignored.
        """
        res = super()._update_values(src_partners, dst_partner)
        dst_partner._check_commercial_parent_entity()
        return res
