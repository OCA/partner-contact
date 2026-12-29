# Copyright 2024 Tecnativa - Víctor Martínez
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Partner Property",
    "author": "Tecnativa, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/partner-contact",
    "version": "18.0.1.0.3",
    "depends": ["web"],
    "license": "AGPL-3",
    "category": "Partner Management",
    "data": ["views/res_partner_views.xml"],
    "assets": {
        "web.assets_backend": ["partner_property/static/src/**/*"],
        "web.assets_tests": ["partner_property/static/tests/tours/**/*"],
    },
    "installable": True,
    "maintainers": ["victoralmau"],
}
