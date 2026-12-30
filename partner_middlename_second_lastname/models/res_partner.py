# Copyright 2026 ARCME
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, api, models

from odoo.addons.partner_firstname import exceptions


class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def name_fields_in_vals(self, vals):
        """Override to check if `middlename` or `lastname2` is in vals."""
        return (
            super().name_fields_in_vals(vals)
            or vals.get("middlename")
            or vals.get("lastname2")
        )

    @api.model
    def _get_computed_name(self, lastname, firstname, middlename=None, lastname2=None):
        """Compute the 'name' field using all four name parts."""
        order = self._get_names_order()
        if order == "first_last":
            return " ".join(
                p for p in (firstname, middlename, lastname, lastname2) if p
            )
        elif order == "last_first_comma":
            last_part = " ".join(p for p in (lastname, lastname2) if p)
            first_part = " ".join(p for p in (firstname, middlename) if p)
            return ", ".join(p for p in (last_part, first_part) if p)
        else:
            return " ".join(
                p for p in (lastname, lastname2, firstname, middlename) if p
            )

    @api.depends("firstname", "middlename", "lastname", "lastname2")
    def _compute_name(self):
        """Write :attr:`~.name` according to all four split name fields."""
        for partner in self:
            partner.name = partner._get_computed_name(
                partner.lastname,
                partner.firstname,
                middlename=partner.middlename,
                lastname2=partner.lastname2,
            )

    def get_extra_default_copy_values(self, default=None):
        """Override to add '(copy)' suffix to the last populated name field."""
        default = default or {}
        if default.get("name"):
            return self._get_inverse_name(default["name"], self.is_company)
        if self.is_company:
            return {
                "lastname": (
                    _("%s (copy)", self.lastname) if self.lastname else _("(copy)")
                )
            }

        order = self._get_names_order()
        if order == "first_last":
            field_order = ("lastname2", "lastname", "middlename", "firstname")
            fallback = "lastname2"
        else:
            field_order = ("middlename", "firstname", "lastname2", "lastname")
            fallback = "firstname"

        for field_name in field_order:
            if self[field_name] and field_name not in default:
                return {field_name: _("%s (copy)", self[field_name])}

        if fallback not in default:
            return {fallback: _("(copy)")}
        return {}

    def _inverse_name(self):
        """Try to revert the effect of :meth:`._compute_name`."""
        for partner in self:
            parts = partner._get_inverse_name(partner.name, partner.is_company)
            # Avoid triggering _check_name with all four fields being False
            before, after = {}, {}
            for key, value in parts.items():
                (before if value else after)[key] = value
            if any(before[k] != partner[k] for k in before):
                partner.update(before)
            if any(after[k] != partner[k] for k in after):
                partner.update(after)

    @api.model
    def _get_inverse_name(self, name, is_company=False):
        """Compute the inverted name across all four name fields."""
        result = {
            "firstname": False,
            "middlename": False,
            "lastname": name or False,
            "lastname2": False,
        }

        if not name or is_company:
            return result

        order = self._get_names_order()
        name = self._get_whitespace_cleaned_name(
            name, comma=(order == "last_first_comma")
        )

        if order == "first_last":
            parts = name.split(" ")
            if len(parts) == 1:
                result["lastname"] = parts[0]
            elif len(parts) == 2:
                result.update({"firstname": parts[0], "lastname": parts[1]})
            elif len(parts) == 3:
                result.update(
                    {
                        "firstname": parts[0],
                        "middlename": parts[1],
                        "lastname": parts[2],
                    }
                )
            else:
                result.update(
                    {
                        "firstname": parts[0],
                        "middlename": parts[1],
                        "lastname": parts[2],
                        "lastname2": " ".join(parts[3:]),
                    }
                )
        elif order == "last_first_comma":
            if "," in name:
                last_str, first_str = (s.strip() for s in name.split(",", 1))
                if last_str:
                    last_parts = last_str.split(" ", 1)
                    result["lastname"] = last_parts[0]
                    if len(last_parts) > 1:
                        result["lastname2"] = last_parts[1]
                else:
                    result["lastname"] = False
                if first_str:
                    first_parts = first_str.split(" ", 1)
                    result["firstname"] = first_parts[0]
                    if len(first_parts) > 1:
                        result["middlename"] = first_parts[1]
            else:
                last_parts = name.split(" ", 1)
                result["lastname"] = last_parts[0]
                if len(last_parts) > 1:
                    result["lastname2"] = last_parts[1]
        else:
            parts = name.split(" ")
            if len(parts) == 1:
                result["lastname"] = parts[0]
            elif len(parts) == 2:
                result.update({"lastname": parts[0], "firstname": parts[1]})
            elif len(parts) == 3:
                result.update(
                    {
                        "lastname": parts[0],
                        "firstname": parts[1],
                        "middlename": parts[2],
                    }
                )
            else:
                result.update(
                    {
                        "lastname": parts[0],
                        "lastname2": parts[1],
                        "firstname": parts[2],
                        "middlename": " ".join(parts[3:]),
                    }
                )

        return result

    @api.constrains("firstname", "middlename", "lastname", "lastname2")
    def _check_name(self):
        """Ensure at least one of the four name fields is set."""
        try:
            return super()._check_name()
        except exceptions.EmptyNamesError:
            for partner in self:
                if not partner.middlename and not partner.lastname2:
                    raise
