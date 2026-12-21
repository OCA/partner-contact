The available formats are:

- **As entered**: no formatting is applied.
- **National**: without the country code (e.g. `090-1234-5678`).
- **International**: with the country code (e.g. `+81 90-1234-5678`) - Odoo's
  default behavior.

When *National* is selected, contacts without a country or located in a
different country from their company are still formatted in *International*, as
a national format is not meaningful without its own country code. Contacts
shared across companies are compared with the current company.

The selected format applies when a number is entered or edited; existing
numbers are not reformatted automatically.
