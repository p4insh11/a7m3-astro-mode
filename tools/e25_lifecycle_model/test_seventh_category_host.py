"""Stage 2 host specification for an appended ASTRO category.

E14 reports a seven-node shadow tree and a six-category live widget. Its
fullscreen observation motivates hiding the bar; restoring focus is a host
contract. E15 exercised private-tree selection, and E21 exercised private
values and stock star resource restoration. E23B supplies reentry evidence.
E25 supplies the draft/confirmed/applied and icon-choice contracts.

Physical input mappings pending device acceptance:
* Representative physical dial: event IDs for navigation and editing.
* Center OK: event ID and delivery to the active editor.
* Shutter half-press: event ID or lifecycle route, cancellation and exit.
* MENU/back and other exits: event IDs or lifecycle routes and their ordering.

The tests use semantic actions and single-threaded callbacks. Native object
layout, thread ordering, destructor timing, and texture state require separate
evidence. Stock categories and cursors are represented by opaque host values.
"""
import unittest

from test_integration_contract import Controller, Settings


STOCK = ("stock-1", "stock-2", "stock-3", "stock-4", "stock-5", "stock-6")
ASTRO = "ASTRO"


class CategoryMenu:
    def __init__(self, include_astro):
        self.categories = STOCK + ((ASTRO,) if include_astro else ())
        self.settings = Controller()
        self.last_owner = 0
        self.owner = None
        self.category = STOCK[0]
        self.fullscreen = False
        self.stock_cursors = dict.fromkeys(STOCK, (0, 0))

    @property
    def focused_category(self):
        if self.owner is not None and not self.fullscreen:
            return self.category
        return None

    @property
    def astro_icon(self):
        # E25 host choice: original fallback, then normal/selected artwork
        # choices. This models intent only and never loads an image.
        if self.focused_category is None:
            return None
        if ASTRO not in self.categories:
            return "original"
        return "selected" if self.focused_category == ASTRO else "normal"

    def open_view(self, owner):
        if owner <= self.last_owner:
            return
        if self.owner is not None:
            self.destroy_view(self.owner)
        self.last_owner = self.owner = owner
        self._focus_editor()

    def destroy_view(self, owner):
        if owner == self.owner:
            self.settings.close(self.settings.generation)
            self.owner = None
            self.fullscreen = False

    def exit_menu(self, owner):
        self.destroy_view(owner)

    def focus_category(self, owner, category):
        if owner != self.owner or self.fullscreen or category not in self.categories:
            return
        if category == self.category:
            return
        self.settings.close(self.settings.generation)
        self.category = category
        self._focus_editor()

    def move_category(self, owner, step):
        # Model only in-range neighboring transitions. Edge wrapping is out of scope.
        index = self.categories.index(self.category) + step
        if 0 <= index < len(self.categories):
            self.focus_category(owner, self.categories[index])

    def select_stock_cursor(self, owner, page, row):
        if owner == self.owner and self.focused_category in STOCK:
            self.stock_cursors[self.category] = (page, row)

    def enter_fullscreen(self, owner):
        if owner == self.owner and self.focused_category is not None:
            self.settings.close(self.settings.generation)
            self.fullscreen = True

    def leave_fullscreen(self, owner):
        if owner == self.owner and self.fullscreen:
            self.fullscreen = False
            self._focus_editor()

    def _focus_editor(self):
        if self.focused_category == ASTRO:
            self.settings.open(self.settings.generation + 1)


class SeventhCategoryHostTests(unittest.TestCase):
    def test_stock_prefix_and_adjacent_navigation(self):
        stock = CategoryMenu(include_astro=False)
        extended = CategoryMenu(include_astro=True)
        self.assertEqual(stock.categories, STOCK)
        self.assertEqual(extended.categories, STOCK + (ASTRO,))

        for menu in (stock, extended):
            menu.open_view(1)
            for index, expected in enumerate(STOCK):
                self.assertEqual(menu.focused_category, expected)
                menu.select_stock_cursor(1, 0, index)
                if expected != STOCK[-1]:
                    menu.move_category(1, 1)

        extended.move_category(1, 1)
        self.assertEqual(extended.focused_category, ASTRO)
        self.assertIsNotNone(extended.settings.owner)
        extended.select_stock_cursor(1, 1, 0)
        extended.move_category(1, -1)
        self.assertIsNone(extended.settings.owner)

        for expected in reversed(STOCK):
            for menu in (stock, extended):
                self.assertEqual(menu.focused_category, expected)
                self.assertEqual(menu.stock_cursors[expected], (0, STOCK.index(expected)))
                if expected != STOCK[0]:
                    menu.move_category(1, -1)
        self.assertEqual(extended.stock_cursors, stock.stock_cursors)

    def test_fullscreen_round_trip_and_symbolic_icon_choices(self):
        stock = CategoryMenu(include_astro=False)
        stock.open_view(1)
        self.assertEqual(stock.astro_icon, "original")
        menu = CategoryMenu(include_astro=True)
        menu.open_view(1)
        menu.focus_category(1, STOCK[-1])
        menu.select_stock_cursor(1, 0, 2)
        for category, icon in ((STOCK[-1], "normal"), (ASTRO, "selected")):
            with self.subTest(category=category):
                menu.focus_category(1, category)
                self.assertEqual(menu.astro_icon, icon)
                editor = menu.settings.owner
                if category == ASTRO:
                    menu.settings.begin(editor, "mode")
                    menu.settings.move(editor, 1)
                    self.assertEqual(menu.settings.draft, ("mode", 1))
                menu.enter_fullscreen(1)
                self.assertIsNone(menu.focused_category)
                self.assertIsNone(menu.astro_icon)
                self.assertIsNone(menu.settings.owner)
                self.assertIsNone(menu.settings.draft)
                menu.move_category(1, -1)
                menu.leave_fullscreen(2)  # Unrelated owner.
                self.assertIsNone(menu.focused_category)
                menu.leave_fullscreen(1)
                self.assertEqual(menu.focused_category, category)
                self.assertEqual(menu.astro_icon, icon)
                self.assertEqual(menu.stock_cursors[STOCK[-1]], (0, 2))
                if category == ASTRO:
                    self.assertIsNotNone(menu.settings.owner)
                    self.assertNotEqual(menu.settings.owner, editor)
                    self.assertEqual(menu.settings.confirmed, Settings())

        menu.move_category(1, -1)
        self.assertEqual(menu.focused_category, STOCK[-1])
        self.assertEqual(menu.astro_icon, "normal")

    def test_owner_replacement_and_repeated_cleanup(self):
        menu = CategoryMenu(include_astro=True)
        menu.open_view(1)
        menu.focus_category(1, ASTRO)
        settings = menu.settings
        old_editor = settings.owner
        settings.begin(old_editor, "mode")
        settings.move(old_editor, 1)
        menu.open_view(2)
        new_editor = settings.owner
        self.assertIsNotNone(new_editor)
        self.assertNotEqual(new_editor, old_editor)
        self.assertIsNone(settings.draft)
        settings.begin(new_editor, "mode")
        settings.move(new_editor, 2)

        menu.open_view(2)
        menu.open_view(1)
        menu.exit_menu(1)
        menu.destroy_view(1)
        menu.move_category(1, -1)
        settings.confirm(old_editor)
        self.assertEqual(menu.owner, 2)
        self.assertEqual(menu.focused_category, ASTRO)
        self.assertEqual(settings.owner, new_editor)
        self.assertEqual(settings.draft, ("mode", 2))
        self.assertEqual(settings.revision, 0)

        menu.exit_menu(2)
        menu.exit_menu(2)
        menu.destroy_view(2)
        menu.destroy_view(2)
        self.assertIsNone(menu.owner)
        self.assertIsNone(menu.focused_category)
        self.assertIsNone(menu.astro_icon)
        self.assertIsNone(settings.owner)
        self.assertIsNone(settings.draft)
        self.assertEqual(settings.confirmed, Settings())

    def test_repeated_confirm_and_late_ack_across_focus_changes(self):
        menu = CategoryMenu(include_astro=True)
        menu.open_view(1)
        menu.focus_category(1, ASTRO)
        settings = menu.settings
        editor = settings.owner
        settings.begin(editor, "mode")
        settings.move(editor, 1)
        settings.confirm(editor)
        settings.confirm(editor)
        self.assertEqual(settings.revision, 1)
        first = settings.dispatch()
        self.assertEqual(first, (1, Settings(mode=1)))

        settings.begin(editor, "mode")
        settings.move(editor, 1)
        menu.move_category(1, -1)
        self.assertIsNone(settings.draft)
        menu.move_category(1, 1)
        next_editor = settings.owner
        self.assertNotEqual(next_editor, editor)
        settings.begin(next_editor, "mode")
        settings.move(next_editor, 1)
        settings.confirm(editor)
        self.assertEqual(settings.confirmed, Settings(mode=1))
        settings.confirm(next_editor)
        settings.confirm(next_editor)
        self.assertEqual(settings.revision, 2)
        self.assertEqual(settings.dispatch(), first)
        self.assertEqual(settings.applied, Settings())

        menu.enter_fullscreen(1)
        self.assertTrue(settings.complete(*first, True))
        self.assertEqual(settings.applied, Settings(mode=1))
        self.assertEqual(settings.confirmed, Settings(mode=2))
        latest = settings.dispatch()
        self.assertEqual(latest, (2, Settings(mode=2)))
        self.assertFalse(settings.complete(*first, True))
        self.assertEqual(settings.inflight, latest)

        menu.leave_fullscreen(1)
        menu.exit_menu(1)
        menu.open_view(2)
        self.assertTrue(settings.complete(*latest, True))
        self.assertFalse(settings.complete(*first, True))
        self.assertFalse(settings.complete(*latest, True))
        self.assertEqual(settings.applied_revision, 2)
        self.assertEqual(settings.applied, settings.confirmed)
        self.assertEqual(settings.confirmed, Settings(mode=2))


if __name__ == "__main__":
    unittest.main()
