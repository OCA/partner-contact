On the form of a company, set the *Commercial Parent* in the *Misc* section of the
*Sales & Purchase* tab. The field is not available on contacts that have a regular
parent. In the list of contacts, search on *Commercial Parent* to find a company with
all of its direct and indirect subsidiaries, including their contacts, or group by it.

The commercial parent is not copied to the contacts of the company, so always go
through the commercial entity in domains. For example, to give portal users read
access to the sales orders of their own company and all of its subsidiaries, add an
access record for the portal group on `sale.order` with this domain:

    [("partner_id.commercial_partner_id.commercial_parent_id", "child_of", user.commercial_partner_id.id)]

Note that portal pages can apply a domain of their own in code, which then needs to be
extended as well.
