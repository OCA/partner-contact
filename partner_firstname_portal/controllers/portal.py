# Copyright 2025 Sylvain LE GAL (GRAP)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal


def get_config_required():
    return (
        request.env["ir.config_parameter"]
        .sudo()
        .get_param("partner_firstname.required_fields")
    )


class PartnerFirstnameCustomerPortal(CustomerPortal):
    def _create_or_update_address(
        self,
        partner_sudo,
        address_type="billing",
        use_delivery_as_billing=False,
        callback="/my/addresses",
        required_fields=False,
        verify_address_values=True,
        **form_data,
    ):
        if partner_sudo.is_company:
            form_data.pop("firstname", None)
            form_data.pop("lastname", None)
        else:
            partner_sudo = partner_sudo.with_context(name_field_pop_value=True)
            if partner_sudo and "name" not in form_data:
                form_data["name"] = partner_sudo.name

        return super()._create_or_update_address(
            partner_sudo,
            address_type,
            use_delivery_as_billing,
            callback,
            required_fields,
            verify_address_values,
            **form_data,
        )

    def _validate_address_values(
        self, address_values, partner_sudo, address_type, *args, **kwargs
    ):
        if partner_sudo.is_company:
            # A company only has a name: firstname / lastname don't apply.
            return super()._validate_address_values(
                address_values, partner_sudo, address_type, *args, **kwargs
            )
        firstname = address_values.get("firstname")
        lastname = address_values.get("lastname")
        # The name input is hidden for individuals (e.g. a new address): give
        # the standard validation the name built from firstname / lastname, so
        # that it is not reported as missing.
        fill_name = not address_values.get("name") and (firstname or lastname)
        if fill_name:
            original_name = address_values.get("name", None)
            address_values["name"] = " ".join(filter(None, (firstname, lastname)))
        try:
            invalid_fields, missing_fields, error_messages = (
                super()._validate_address_values(
                    address_values, partner_sudo, address_type, *args, **kwargs
                )
            )
        finally:
            if fill_name:
                if original_name is None:
                    address_values.pop("name", None)
                else:
                    address_values["name"] = original_name
        if "name" in missing_fields:
            # Neither name nor firstname / lastname: highlight the visible inputs
            missing_fields.discard("name")
            missing_fields.update({"firstname", "lastname"})
        required_fields = get_config_required()
        if required_fields in ("firstname", "firstname_lastname") and not firstname:
            missing_fields.add("firstname")
            error_messages.append(self.env._("Firstname is missing."))
        if required_fields in ("lastname", "firstname_lastname") and not lastname:
            missing_fields.add("lastname")
            error_messages.append(self.env._("Lastname is missing."))
        if required_fields == "no" and not firstname and not lastname:
            error_messages.append(
                self.env._("Please enter your firstname or your lastname.")
            )
            missing_fields.update({"firstname", "lastname"})
        return invalid_fields, missing_fields, error_messages

    def _handle_extra_form_data(self, extra_form_data, address_values):
        res = super()._handle_extra_form_data(extra_form_data, address_values)
        data = {}
        if extra_form_data.get("firstname"):
            data["firstname"] = extra_form_data["firstname"]
        if extra_form_data.get("lastname"):
            data["lastname"] = extra_form_data["lastname"]
        if data:
            partner = self.env.user.partner_id
            partner.write(data)
        return res
