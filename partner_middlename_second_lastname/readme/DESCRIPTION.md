Glue module that reconciles `partner_middlename` and `partner_second_lastname`
so that `res.partner.name` is computed and parsed using all four name fields:
`firstname`, `middlename`, `lastname`, and `lastname2`.

It is installed automatically (`auto_install: True`) when both
`partner_middlename` and `partner_second_lastname` are installed.
