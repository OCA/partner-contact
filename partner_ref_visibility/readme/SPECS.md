# Partner Reference Visibility

- **Status:** in progress
- **Date:** 2026-09-09
- **Scope:** `OCA/partner-contact` 20.0, addon `partner_ref_visibility`

## Context

Users rely on partner codes to identify contacts and distinguish similar
names. Odoo 20 already stores the code in `res.partner.ref`, but the base
Contacts list has no Reference column. Standard Name search includes
partial reference matches.

## Behavior

### Display names

- By default, display `[AC-100] Acme Corp` when the contact's own Reference
  is `AC-100`. Preserve the standard Odoo label after the prefix.
- If the contact has no Reference, use its immediate parent's Reference
  when set. The contact's own code always wins. If neither has a code,
  leave the label unchanged. Do not copy the parent's value into `ref`.
- Callers can set `show_partner_ref="false"` in context to get the standard
  label without the prefix. Standard false strings such as `"0"` and
  `"off"` also disable it. An absent or null value, or an unrecognized
  string, leaves the prefix enabled. This does not affect search or the
  list column. Changing either reference must refresh affected labels.

### Contacts list

- Add **Reference** immediately after **Name** in the standard Contacts
  list. Make it available in the column picker, hidden by default, and
  readonly in the list to prevent accidental bulk edits.
- The column shows the contact's own Reference. A child may display its
  parent's code in its label while its Reference column stays blank.
  Leave the list's standard Name column unchanged.

### Contacts Name search

- Match the contact's own Reference by exact equality (`=`), alongside
  case-insensitive partial matches on complete name, email, VAT, or street.
- For example, with unrelated names and other fields, `AC-100` finds the
  contact whose Reference is `AC-100`, not the one with `AC-1000`. It does
  not find a child just because the child's label shows its parent's code.
- Odoo 20 no longer has the old `company_registry` field. Do not substitute
  another identifier search in this addon. Keep standard relational
  autocomplete matching intact; its result labels include the code unless
  the caller opts out.

## Implementation

- Depend on `base`. Extend `res.partner._compute_display_name()` via
  `super()`, with dependencies on `ref`, `parent_id.ref`, and the
  `show_partner_ref` context key. Preserve Odoo's formatted autocomplete
  labels. Do not override `name_search()` or add fields or access rules.
- Inherit `base.view_partner_tree` and add `ref` with `optional="hide"`
  and `readonly="1"` after `complete_name`. Inherit
  `base.view_res_partner_filter` and update only the Name search domain.
- When the current user cannot read the parent contact, its reference is
  not used as a fallback.

## Alternatives

- **Opt-in prefixes:** [OCA #2384](https://github.com/OCA/partner-contact/pull/2384)
  proposes opt-in decoration for selected views. This addon needs
  references in standard labels by default, with an explicit opt-out.
- **A dedicated Reference filter instead of Name search:** This changes
  the workflow. Users should be able to type the full code into the same
  Name search they already use.

## Tasks

- [x] Review and accept this draft.
- [x] Scaffold the addon and move this spec to
  `partner_ref_visibility/readme/SPECS.md`.
- [x] Implement the display-name, list, and search changes.
- [x] Verify visible labels for own code, parent fallback, and no code.
  Check opt-out in the same session and after editing the parent's code.
- [x] Verify exact Reference matching through Contacts Name search and
  partial matching through the other Name criteria. Confirm autocomplete
  still finds a partial code and displays the expected label.
- [ ] Enable the optional column and confirm it is readonly and shows
  the contact's own Reference.
- [x] Run addon checks and OCA lint on the changed files.
