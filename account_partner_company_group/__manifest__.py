# Copyright 2019 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
{
    "name": "Account Partner Company Group",
    "summary": "Adds the possibility to add a company group to a company",
    "version": "20.0.1.0.0",
    "category": "Sales",
    "author": "Camptocamp SA, Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "depends": ["base_partner_company_group", "account"],
    "website": "https://github.com/OCA/partner-contact",
    "data": [
        "views/account_invoice_report_view.xml",
        "views/account_move_views.xml",
    ],
    "installable": True,
    "pre_init_hook": "pre_init_hook",
}
