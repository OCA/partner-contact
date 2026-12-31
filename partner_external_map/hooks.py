# Copyright 2015 Alexis de Lattre <alexis.delattre@akretion.com>
# Copyright 2016 Pedro M. Baeza <pedro.baeza@tecnativa.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import logging

logger = logging.getLogger(__name__)


def set_default_map_settings(env):
    """Method called as post-install script
    The default method on the field can't be used, because it would be executed
    before loading map_website_data.xml, so it would not be able to set a
    value"""
    user_model = env["res.users"]
    logger.info("Updating user settings for maps...")
    for field, website in (
        ("context_map_website_id", user_model._default_map_website()),
        ("context_route_map_website_id", user_model._default_route_map_website()),
    ):
        users = user_model.search([(field, "=", False)])
        users.write({field: website.id})
    user_model.flush_model(["context_route_start_partner_id", "partner_id"])
    env.cr.execute(
        """
        UPDATE res_users
        SET context_route_start_partner_id = partner_id
        WHERE context_route_start_partner_id IS NULL;
        """
    )
    user_model.invalidate_model(["context_route_start_partner_id"])
