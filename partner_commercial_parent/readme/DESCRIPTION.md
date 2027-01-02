This module adds a commercial parent to companies, to register that a company is
a subsidiary of another company (i.e. commercial partner, not necessarily a partner
with a VAT number).

As of Odoo 20.0, the commercial entity of a partner is always its topmost parent.
A hierarchy of partners with their own VAT number can therefore no longer be reflected
in the regular parent structure. As a consequence, portal users of a holding company
can no longer get access to the documents of its subsidiaries. With the commercial parent,
this functionality can be restored, although this is out of scope for this module.
