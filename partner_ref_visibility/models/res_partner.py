# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import api, models
from odoo.tools import str2bool


class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.depends("ref", "parent_id.ref")
    @api.depends_context("show_partner_ref", "uid")
    def _compute_display_name(self):
        super()._compute_display_name()
        show_partner_ref = (self.env.context.get("show_partner_ref") or "").strip()
        if not str2bool(show_partner_ref, default=True):
            return

        # Only fall back to parent references the caller can read.
        parents = self.filtered(lambda partner: not partner.ref).parent_id
        parent_refs = {
            parent.id: parent.ref
            for parent in parents.with_user(self.env.uid)._filtered_access("read")
        }
        for partner in self:
            ref = partner.ref or parent_refs.get(partner.parent_id.id)
            if ref:
                partner.display_name = f"[{ref}] {partner.display_name}"
