# Copyright 2024 Tecnativa - Víctor Martínez
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import api, fields, models
from odoo.models import check_property_field_value_name
from odoo.tools.sql import SQL


class ResPartner(models.Model):
    _inherit = "res.partner"

    properties_company_id = fields.Many2one(
        compute="_compute_properties_company_id",
        search="_search_properties_company_id",
        comodel_name="res.company",
    )
    properties_type_company = fields.Properties(
        definition="properties_company_id.partner_properties_definition_company",
        copy=True,
    )
    properties_type_person = fields.Properties(
        definition="properties_company_id.partner_properties_definition_person",
        copy=True,
    )

    @api.depends("company_id")
    @api.depends_context("company")
    def _compute_properties_company_id(self):
        for item in self:
            item.properties_company_id = item.company_id or self.env.company

    def _search_properties_company_id(self, operator, value):
        explicit = self.sudo().search([("company_id", operator, value)])
        if operator == "=" and value == self.env.company.id:
            implicit = self.sudo().search([("company_id", "=", False)])
            return [("id", "in", (explicit | implicit).ids)]
        return [("id", "in", explicit.ids)]

    def _field_to_sql(self, alias, fname, query=None, flush: bool = True) -> SQL:
        # OVERRIDE to allow to export the properties
        if fname == "properties_company_id":
            return SQL(
                """COALESCE(%(company_column)s, %(env_company)s)""",
                company_column=SQL.identifier(alias, "company_id"),
                env_company=self.env.company.id,
            )
        return super()._field_to_sql(alias, fname, query, flush)

    def get_property_definition(self, full_name):
        # OVERRIDE to allow to group by a property: the definitions are not in a
        # res.company column but in a system parameter
        field_name, property_name = full_name.split(".")
        field = self._fields.get(field_name)
        if (
            not field
            or field.type != "properties"
            or field.definition_record != "properties_company_id"
        ):
            return super().get_property_definition(full_name)
        self.browse().check_access("read")
        check_property_field_value_name(property_name)
        definitions = self.env.company[field.definition_record_field]
        return next((d for d in definitions if d["name"] == property_name), {})
