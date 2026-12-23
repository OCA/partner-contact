# Copyright 2026 ARCME
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

{
    "name": "Partner Middle Name and Second Last Name",
    "summary": (
        "Compute partner name using firstname, middlename, lastname and second lastname"
    ),
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "website": "https://github.com/OCA/partner-contact",
    "author": "ARCME, Odoo Community Association (OCA)",
    "category": "Partner Management",
    "depends": ["partner_middlename", "partner_second_lastname"],
    "data": [
        "views/res_partner.xml",
        "views/res_user.xml",
    ],
    "post_init_hook": "post_init_hook",
    "auto_install": True,
    "installable": True,
}
