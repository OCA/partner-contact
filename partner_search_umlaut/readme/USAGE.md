Type a name in any field that selects a contact, for example the customer of a
sales order. The standard matches come first, then the other spellings and word
orders.

The search bar of the Contacts app is unchanged. To use the same search there, or
in a filter, add the technical field `smart_search` to the domain:
`[("smart_search", "ilike", "Mueller Götz")]`.
