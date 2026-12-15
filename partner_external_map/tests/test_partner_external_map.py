# Copyright 2016 Pedro M. Baeza <pedro.baeza@tecnativa.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from urllib.parse import parse_qs, urlsplit

from odoo.exceptions import AccessError, UserError

from odoo.addons.base.tests.common import BaseCommon

from ..hooks import set_default_map_settings


class TestPartnerExternalMap(BaseCommon):
    def setUp(self):
        super().setUp()
        self.user = self.env["res.users"].create(
            {
                "name": "Test user",
                "login": "test_login",
                "context_map_website_id": self.ref("partner_external_map.google_maps"),
                "context_route_map_website_id": self.ref(
                    "partner_external_map.google_maps"
                ),
            }
        )
        self.user.partner_id.city = "Tomelloso"
        self.partner = self.env["res.partner"].create(
            {
                "name": "Test partner",
                "city": "Madrid",
                "street": "street_test",
                "street2": "street2_test",
                "state_id": self.ref("base.state_es_m"),
                "country_id": self.ref("base.es"),
            }
        )

    def test_post_init_hook(self):
        # Call this again for coverage purposes, but it has been already run
        set_default_map_settings(self.env)
        usrs = self.env["res.users"].search([])
        self.assertTrue(all([u.context_map_website_id.id for u in usrs]))
        self.assertTrue(all([u.context_route_map_website_id.id for u in usrs]))
        self.assertEqual(
            self.env.user.partner_id, self.env.user.context_route_start_partner_id
        )

    def test_create_user(self):
        self.assertEqual(self.user.partner_id, self.user.context_route_start_partner_id)

    def test_open_map(self):
        action = self.partner.with_user(self.user.id).open_map()
        self.assertEqual(
            action["url"],
            "https://www.google.com/maps/search/?api=1"
            "&query=street_test%20street2_test%20Madrid%20Madrid%20Spain",
        )

    def test_open_route_map(self):
        action = self.partner.with_user(self.user.id).open_route_map()
        self.assertEqual(
            action["url"],
            "https://www.google.com/maps/dir/?api=1&origin=Tomelloso"
            "&destination=street_test%20street2_test%20Madrid%20Madrid%20"
            "Spain&travelmode=driving",
        )

    def test_open_map_with_coordinates(self):
        self.partner.write(
            {"partner_latitude": 39.15837, "partner_longitude": -3.02145}
        )
        self.assertEqual(
            self.partner.with_user(self.user).open_map()["url"],
            "https://www.google.com/maps/search/?api=1&query=39.15837%2C-3.02145",
        )

    def test_route_across_zero_axes(self):
        self.user.partner_id.write({"partner_latitude": 0.0, "partner_longitude": -1.5})
        self.partner.write({"partner_latitude": -2.25, "partner_longitude": 0.0})
        partner = self.partner.with_user(self.user)
        self.assertIn("query=-2.25000%2C0.00000", partner.open_map()["url"])
        self.assertEqual(
            partner.open_route_map()["url"],
            "https://www.google.com/maps/dir/?api=1&origin=0.00000%2C-1.50000"
            "&destination=-2.25000%2C0.00000&travelmode=driving",
        )

    def test_route_encoded_once(self):
        self.user.partner_id.city = "A + B #1"
        self.partner.write({"street": "É & 50% / 2", "zip": "12345"})
        url = self.partner.with_user(self.user).open_route_map()["url"]
        self.assertEqual(
            parse_qs(urlsplit(url).query),
            {
                "api": ["1"],
                "origin": ["A + B #1"],
                "destination": ["É & 50% / 2 street2_test Madrid Madrid 12345 Spain"],
                "travelmode": ["driving"],
            },
        )

    def test_user_preferences_and_provider_access(self):
        provider = self.env.ref("partner_external_map.openstreetmap")
        self.user.with_user(self.user).write(
            {
                "context_map_website_id": provider.id,
                "context_route_map_website_id": provider.id,
                "context_route_start_partner_id": self.partner.id,
            }
        )
        self.assertIn(
            "openstreetmap.org/search",
            self.partner.with_user(self.user).open_map()["url"],
        )
        with self.assertRaises(AccessError):
            provider.with_user(self.user).write({"name": "Changed"})

    def test_provider_links(self):
        partner = self.partner.with_user(self.user)
        self.partner.write({"partner_latitude": -1.5, "partner_longitude": 2.5})
        self.user.partner_id.write({"partner_latitude": 3.0, "partner_longitude": -4.0})
        for xmlid, expected in (
            ("openstreetmap", "mlat=-1.50000&mlon=2.50000"),
            ("bing_maps", "cp=-1.50000~2.50000"),
            ("here", "share.here.com/l/-1.50000,2.50000"),
            ("mapquest", "mapquest.com/latlng/-1.50000,2.50000"),
        ):
            with self.subTest(provider=xmlid):
                self.user.context_map_website_id = self.env.ref(
                    f"partner_external_map.{xmlid}"
                )
                self.assertIn(expected, partner.open_map()["url"])
        self.user.context_route_map_website_id = self.env.ref(
            "partner_external_map.openstreetmap"
        )
        self.assertIn(
            "engine=fossgis_osrm_car&route=3.00000,-4.00000;-1.50000,2.50000",
            partner.open_route_map()["url"],
        )

    def test_missing_origin_address(self):
        self.user.partner_id.city = False
        with self.assertRaises(UserError):
            self.partner.with_user(self.user).open_route_map()

    def test_invalid_default_provider(self):
        self.user.context_map_website_id = False
        for value in ("invalid", "99999999"):
            self.env["ir.config_parameter"].set_param(
                "partner_external_map.default_map_website_id", value
            )
            with self.assertRaises(UserError):
                self.partner.with_user(self.user).open_map()

    def test_exception_no_addr(self):
        self.partner.write(
            {
                "city": False,
                "street": False,
                "street2": False,
                "state_id": False,
                "country_id": False,
            }
        )
        with self.assertRaises(UserError):
            self.partner.with_user(self.user.id).open_route_map()

    def test_exception_no_map_website(self):
        self.user.context_map_website_id = False
        with self.assertRaises(UserError):
            self.partner.with_user(self.user.id).open_map()

    def test_exception_no_start(self):
        self.user.context_route_start_partner_id = False
        with self.assertRaises(UserError):
            self.partner.with_user(self.user.id).open_route_map()

    def test_exception_no_route_website(self):
        self.user.context_route_map_website_id = False
        with self.assertRaises(UserError):
            self.partner.with_user(self.user.id).open_route_map()

    def test_exception_no_address_url(self):
        self.user.context_map_website_id.address_url = False
        with self.assertRaises(UserError):
            self.partner.with_user(self.user.id).open_map()

    def test_exception_no_route_address_url(self):
        self.user.context_map_website_id.route_address_url = False
        with self.assertRaises(UserError):
            self.partner.with_user(self.user.id).open_route_map()

    def test_default_map_website(self):
        # Unset the default map website for the user
        self.user.context_map_website_id = False
        self.user.context_route_map_website_id = False
        config_param = self.env["ir.config_parameter"]
        # Set a default map website in the system parameters
        config_param.set_param(
            "partner_external_map.default_map_website_id",
            self.ref("partner_external_map.openstreetmap"),
        )
        # Set a default map website in the system parameters
        config_param.set_param(
            "partner_external_map.default_route_map_website_id",
            self.ref("partner_external_map.here"),
        )
        # The default map website should be used
        action = self.partner.with_user(self.user.id).open_map()
        self.assertIn(
            "openstreetmap",
            action["url"],
        )
        self.user.partner_id.write({"partner_latitude": 1.0, "partner_longitude": 2.0})
        self.partner.write({"partner_latitude": 3.0, "partner_longitude": 4.0})
        route_action = self.partner.with_user(self.user.id).open_route_map()
        self.assertEqual(
            route_action["url"],
            "https://share.here.com/r/1.00000,2.00000/3.00000,4.00000?m=d",
        )

    def test_preference_over_default(self):
        # Set google as preference
        self.user.context_map_website_id = self.ref("partner_external_map.google_maps")
        self.user.context_route_map_website_id = self.ref(
            "partner_external_map.google_maps"
        )
        # Set a default map website in the system parameters
        config_param = self.env["ir.config_parameter"]
        config_param.set_param(
            "partner_external_map.default_map_website_id",
            self.ref("partner_external_map.openstreetmap"),
        )
        # Set a default map website in the system parameters
        config_param.set_param(
            "partner_external_map.default_route_map_website_id",
            self.ref("partner_external_map.here"),
        )
        # Even if there is a default map website, the user preference should be used
        action = self.partner.with_user(self.user.id).open_map()
        self.assertIn(
            "google",
            action["url"],
        )
        route_action = self.partner.with_user(self.user.id).open_route_map()
        self.assertIn(
            "google",
            route_action["url"],
        )

    def test_exception_no_default_no_preference(self):
        # Unset the default map website for the user
        self.user.context_map_website_id = False
        self.user.context_route_map_website_id = False
        # Unset the default map website in the system parameters
        config_param = self.env["ir.config_parameter"]
        config_param.set_param("partner_external_map.default_map_website_id", False)
        config_param.set_param(
            "partner_external_map.default_route_map_website_id", False
        )
        # The user should be prompted to set a preference since we don't
        # provide a default map website.
        with self.assertRaises(UserError):
            self.partner.with_user(self.user.id).open_map()
        with self.assertRaises(UserError):
            self.partner.with_user(self.user.id).open_route_map()

    def test_new_user_default_map_website(self):
        # Set a default map website in the system parameters
        config_param = self.env["ir.config_parameter"]
        config_param.set_param(
            "partner_external_map.default_map_website_id",
            self.ref("partner_external_map.openstreetmap"),
        )
        config_param.set_param(
            "partner_external_map.default_route_map_website_id",
            self.ref("partner_external_map.here"),
        )
        # Create a new user without setting the map website
        new_user = self.env["res.users"].create(
            {
                "name": "New test user",
                "login": "new_test_login",
            }
        )
        # The new user should have the default map website set in his preferences
        self.assertEqual(
            new_user.context_map_website_id.id,
            self.ref("partner_external_map.openstreetmap"),
        )
        self.assertEqual(
            new_user.context_route_map_website_id.id,
            self.ref("partner_external_map.here"),
        )

    def test_address_as_string_with_street3(self):
        if "street3" not in self.partner._fields:
            self.skipTest("Requires partner_address_street3")
        self.partner.street3 = "street3_test"
        self.assertIn("street3_test", self.partner._address_as_string())

    def test_prepare_url_special_characters(self):
        self.assertEqual(
            self.partner._prepare_url(
                "https://example.org/?q={ADDRESS}", {"{ADDRESS}": "A & B #2/É"}
            ),
            "https://example.org/?q=A%20%26%20B%20%232%2F%C3%89",
        )

    def test_prepare_url_non_string_non_float_value(self):
        url = self.partner._prepare_url("http://example.com/{KEY}", {"{KEY}": None})
        self.assertEqual(url, "http://example.com/")
