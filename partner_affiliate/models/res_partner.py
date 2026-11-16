# Copyright 2012 Camptocamp SA - Yannick Vaucher
# Copyright 2018 brain-tec AG - Raul Martin
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    is_affiliate = fields.Boolean(string="Is an Affiliate", default=False)

    # Modify core's field
    child_ids = fields.One2many(
        # Same than core's, but with is_company == False
        domain=[("active", "=", True), ("is_company", "=", False)]
    )

    affiliate_ids = fields.One2many(
        comodel_name="res.partner",
        inverse_name="parent_id",
        string="Affiliates",
        # Same than core's child_ids, but with is_company == True
        domain=[("active", "=", True), ("is_company", "=", True)],
        context={"active_test": False},
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if res.get("is_affiliate") and "is_company" in fields_list:
            res["is_company"] = True
        return res

    @api.depends("is_affiliate")
    def _compute_commercial_partner(self):
        res = super()._compute_commercial_partner()
        for partner in self.filtered("is_affiliate"):
            partner.commercial_partner_id = partner
        return res

    @api.depends("is_affiliate")
    def _compute_is_company(self):
        res = super()._compute_is_company()
        for partner in self.filtered("is_affiliate"):
            partner.is_company = True
        return res

    def _fields_sync(self, values):
        # OVERRIDE: an affiliate is a company with its own address. Core treats
        # any partner of type "contact" with a parent as sharing the parent's
        # address: it copies the parent's address on save and pushes the
        # affiliate's address edits up to the parent. Only keep the sync down
        # to the affiliate's own contacts. Commercial fields are not concerned:
        # a company is its own commercial entity.
        if self.is_company and self.parent_id:
            return self._children_sync(values)
        return super()._fields_sync(values)

    def _load_records_create(self, vals_list):
        # OVERRIDE: an import does not go through _fields_sync. Core copies the
        # parent's address on every new partner of type "contact" that has a
        # parent, affiliates included. Put back the address read from the file
        # on the affiliates; the address fields missing from the file keep the
        # parent's values.
        partners = super()._load_records_create(vals_list)
        for partner, vals in zip(partners, vals_list, strict=True):
            if partner.is_company and partner.parent_id:
                partner._update_address(vals)
        return partners
