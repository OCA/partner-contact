This module adds buttons on the partner form to open a new tab with the
map or the route to the address of the partner.

- Each user can select the map website he wants to use in its
  preferences.
- There are now two buttons on the partner form view: one to open a
  regular map on the address of the partner, and another one to open an
  itinerary map from the start address configured in the preferences of
  the user to the address of the partner.

The default providers support the following links:

- Google Maps supports maps and routes by address or coordinates.
- OpenStreetMap supports maps by address or coordinates and routes by
  coordinates.
- Bing Maps and MapQuest support maps by address or coordinates.
- HERE WeGo supports maps and routes by coordinates.

Coordinates take priority when available for all required locations.
Odoo treats a pair of zero coordinates as an unset location.
