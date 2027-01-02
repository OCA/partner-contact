# Copyright 2023 Camptocamp SA
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)
from odoo import api, fields, models
from odoo.fields import Domain

UMLAUT_MAPPING = {
    "ä": "ae",
    "Ä": "Ae",
    "ö": "oe",
    "Ö": "Oe",
    "ü": "ue",
    "Ü": "Ue",
    "ß": "ss",
}


class ResPartner(models.Model):
    _inherit = "res.partner"

    smart_search = fields.Char(
        compute="_compute_smart_search",
        search="_search_smart_search",
        help="Technical field to search names in any word order, "
        "with both spellings of German umlauts.",
    )

    def _compute_smart_search(self):
        self.smart_search = False

    @api.model
    def _search_smart_search(self, operator, value):
        if operator not in ("like", "ilike"):
            return NotImplemented
        return self._get_smart_search_domain(operator, value or "")

    @api.model
    def _get_smart_search_domain(self, operator, name):
        """Match all the words of the name, in any order and in both spellings"""
        word_domains = []
        for word in name.split():
            without_umlaut = word
            with_umlaut = word
            for umlaut, digraph in UMLAUT_MAPPING.items():
                without_umlaut = without_umlaut.replace(umlaut, digraph)
                with_umlaut = with_umlaut.replace(digraph, umlaut)
            word_domains.append(
                Domain("display_name", operator, word)
                | Domain("display_name", operator, without_umlaut)
                | Domain("display_name", operator, with_umlaut)
            )
        return Domain.AND(word_domains)

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        results = super().name_search(name, domain, operator=operator, limit=limit)
        if not name or operator not in ("like", "ilike"):
            return results
        # names with the words in the given order come before the other matches
        for name_domain in (
            Domain("display_name", operator, name.replace(" ", "%")),
            self._get_smart_search_domain(operator, name),
        ):
            if limit and len(results) >= limit:
                break
            found_ids = [partner_id for partner_id, _name in results]
            results += super().name_search(
                "",
                Domain(domain or Domain.TRUE)
                & name_domain
                & Domain("id", "not in", found_ids),
                limit=limit - len(results) if limit else limit,
            )
        return results
