## 20.0.1.0.0 (unreleased)

### Dynamic selection domains

- Use computed `fields.Json` values for the left partner, right partner, and
  relation type domains. Assign a domain list directly, without `json.dumps()`.
  The form loads these fields invisibly and references them in its `domain`
  attributes.
- This replaces the earlier use of `fields.Binary` for domain lists. Odoo's
  [commit 3078021ca336f1e090891285f49e6ecf4d38a31a](https://github.com/odoo/odoo/commit/3078021ca336f1e090891285f49e6ecf4d38a31a)
  (`[IMP] orm, *: fields.Binary value is bytes`, committed 23 January 2026)
  stopped accepting arbitrary Python values in Binary fields and migrated core
  domain fields to JSON. The change is documented under
  [Odoo Online 19.2 in the ORM changelog](https://www.odoo.com/documentation/20.0/developer/reference/backend/orm/changelog.html#odoo-online-version-19-2)
  and applies to Odoo 20.0, not to the earlier 19.0 stable branch.
- Declare dependencies on the relation type's partner-type and category
  restrictions, and on each selected partner's company status and categories.
  Cached domains now update when these properties change, not only when a
  different type or partner is selected.
- Rely on computed domain fields for unsaved records as well as saved records.
  Remove their explicit defaults so the initial web onchange computes their
  values instead of protecting default values from recomputation.
  Onchange methods retain compatibility warnings, but no longer explicitly
  recompute domains or return the obsolete `{"domain": ...}` response.
  The web client obtains the domains from the computed field values and XML
  attributes. See the
  [view architecture documentation](https://www.odoo.com/documentation/20.0/developer/reference/user_interface/view_architectures.html).
- Add regression tests for changing and clearing selections, changing type
  restrictions or partner properties, and JSON domain values in the web
  onchange response.
- Build and combine domains with `Domain`, `&`, and `|` throughout the models,
  including search helpers, date-overlap validation, and invalid-relation
  handling. Do not rely on list concatenation or implicit domain truthiness.
  Convert domains to lists only for JSON domain fields and action responses.
  Handle normalized date-search values by their operator rather than depending
  on the ORM's particular collection implementation.

### Validation and test compatibility

- When changing relation type restrictions, select existing relations that
  **violate** the new requirements, rather than matching valid relations.
  Clarify the invalid-condition helper names and test category membership on
  both sides, including partners with additional categories.
- Give company test and demo partners VAT values so stock Odoo 20 computes
  their company status correctly, and align domain assertions with JSON lists.
- Continue to use `res.partner.is_company` for all company/person decisions,
  without assuming that a partner without VAT is a person. Add regression
  coverage for another module classifying a VAT-exempt organisation
  as a company, on either side of a relation. This allows modules such as
  `partner_noncommercial` to provide that classification without becoming a
  dependency of `partner_multi_relation`.
