# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from lxml import etree

from odoo import SUPERUSER_ID, api
from odoo.tools import file_open

# Only replace individual values that still match the 18.0 defaults.
OLD_DEFAULTS = {
    "google_maps": {
        "address_url": "https://www.google.com/maps?ie=UTF8&q={ADDRESS}",
        "lat_lon_url": "https://www.google.com/maps?z=15&q={LATITUDE},{LONGITUDE}",
        "route_address_url": "https://www.google.com/maps?saddr={START_ADDRESS}&daddr={DEST_ADDRESS}&directionsmode=driving",
        "route_lat_lon_url": "https://www.google.com/maps?saddr={START_LATITUDE},{START_LONGITUDE}&daddr={DEST_LATITUDE},{DEST_LONGITUDE}&directionsmode=driving",
    },
    "openstreetmap": {
        "address_url": "https://nominatim.openstreetmap.org/search?q={ADDRESS}",
        "route_lat_lon_url": "https://www.openstreetmap.org/directions/?engine=orsm_car&route={START_LATITUDE},{START_LONGITUDE};{DEST_LATITUDE},{DEST_LONGITUDE}",
    },
    "bing_maps": {
        "address_url": "https://www.bing.com/maps/default.aspx?where1={ADDRESS}",
        "lat_lon_url": "https://www.bing.com/maps/default.aspx?where1={LATITUDE},{LONGITUDE}&lvl=15",
    },
    "here": {
        "name": "Here Maps",
        "address_url": "https://here.com/search/{ADDRESS}",
        "lat_lon_url": "https://www.here.com/?map={LATITUDE},{LONGITUDE},15,normal",
        "route_lat_lon_url": "https://www.here.com/directions/drive/:{START_LATITUDE},{START_LONGITUDE}/:{DEST_LATITUDE},{DEST_LONGITUDE}",
    },
    "mapquest": {
        "address_url": "https://www.mapquest.com/?q={ADDRESS}",
        "lat_lon_url": "https://www.mapquest.com/?center={LATITUDE},{LONGITUDE}",
        "route_address_url": "https://www.mapquest.com/directions?q1={START_ADDRESS}&q2={DEST_ADDRESS}",
        "route_lat_lon_url": "https://www.mapquest.com/directions/from/near-{START_LATITUDE},{START_LONGITUDE}/to/near-{DEST_LATITUDE},{DEST_LONGITUDE}",
    },
}


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    with file_open("partner_external_map/data/map_website_data.xml", "rb") as source:
        records = etree.parse(source).findall("record")
    for record in records:
        name = record.get("id")
        website = env.ref(f"partner_external_map.{name}", raise_if_not_found=False)
        if not website:
            continue
        defaults = OLD_DEFAULTS.get(name, {})
        values = {field.get("name"): field.text for field in record.findall("field")}
        changes = {
            key: values.get(key, False)
            for key, old_value in defaults.items()
            if website[key] == old_value
        }
        if changes:
            website.write(changes)
    env["ir.model.data"].search(
        [
            ("module", "=", "partner_external_map"),
            ("model", "=", "map.website"),
            ("name", "in", list(OLD_DEFAULTS)),
        ]
    ).write({"noupdate": True})
