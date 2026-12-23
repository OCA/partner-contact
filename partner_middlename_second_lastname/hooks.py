# Copyright 2026 ARCME
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).


def post_init_hook(env):
    """Recompute partner names for individuals with middlename or lastname2."""
    partners = (
        env["res.partner"]
        .with_context(active_test=False)
        .search(
            [
                ("is_company", "=", False),
                "|",
                ("middlename", "!=", False),
                ("lastname2", "!=", False),
            ]
        )
    )
    if partners:
        env.add_to_compute(env["res.partner"]._fields["name"], partners)
        env.flush_all()
