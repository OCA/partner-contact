# Copyright 2023 ForgeFlow, S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from unittest import mock

from odoo.exceptions import ValidationError

from odoo.addons.base.tests.common import BaseCommon


class TestResPartnerCategory(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Category = cls.env["res.partner.category"]
        cls.selection_patch = mock.patch.object(
            type(cls.Category),
            "_get_category_type_selection",
            lambda self: [("generic", "Generic"), ("test", "Test")],
        )

    def test_default_and_inherited_type(self):
        parent = self.Category.create({"name": "Parent"})
        self.assertEqual(parent.category_type, "generic")
        with self.selection_patch:
            other = self.Category.create({"name": "Other", "category_type": "test"})
            child = self.Category.create({"name": "Child", "parent_id": parent.id})
            child.parent_id = other
            self.assertEqual(child.category_type, "test")
            child.parent_id = parent
            self.assertEqual(child.category_type, "generic")
            child.parent_id = False
            self.assertEqual(child.category_type, "generic")

    def test_create_inherits_parent_type(self):
        with self.selection_patch:
            root = self.Category.create({"name": "Root"})
            other = self.Category.create({"name": "Other", "category_type": "test"})
            for vals_list, expected in (
                ([{"name": "C1", "parent_id": other.id}], ["test"]),
                (
                    [
                        {"name": "C2", "parent_id": other.id},
                        {"name": "R2"},
                        {"name": "C3", "parent_id": root.id},
                        {"name": "R3", "category_type": "test"},
                    ],
                    ["test", "generic", "generic", "test"],
                ),
            ):
                with self.subTest(expected=expected):
                    records = self.Category.create(vals_list)
                    self.assertEqual(records.mapped("category_type"), expected)

    def test_parent_type_propagates_to_descendants(self):
        with self.selection_patch:
            parents = self.Category.create([{"name": "P1"}, {"name": "P2"}])
            children = self.Category.create(
                [{"name": "C1", "parent_id": parents[0].id}]
                + [{"name": "C2", "parent_id": parents[1].id}]
            )
            grandchild = self.Category.create(
                {"name": "G1", "parent_id": children[0].id}
            )
            parents.category_type = "test"
            self.assertEqual(children.mapped("category_type"), ["test", "test"])
            self.assertEqual(grandchild.category_type, "test")

    def test_type_must_match_parent(self):
        parent = self.Category.create({"name": "Parent"})
        with self.selection_patch:
            with self.assertRaisesRegex(ValidationError, "different type"):
                self.Category.create(
                    {
                        "name": "Invalid Child",
                        "parent_id": parent.id,
                        "category_type": "test",
                    }
                )
            child = self.Category.create({"name": "Child", "parent_id": parent.id})
            with self.assertRaisesRegex(ValidationError, "different type"):
                child.category_type = "test"
