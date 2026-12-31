# SPDX-FileCopyrightText: 2026 Dominik Zipperle
# SPDX-License-Identifier: GPL-3.0-or-later
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugin' / 'keyer'))
from look import DEFAULTS, Look  # noqa: E402


class TestLook(unittest.TestCase):
    def setUp(self):
        self.saved = []
        self.look = Look(save=self.saved.append)

    def test_update_changes_only_what_is_given_and_saves(self):
        after = self.look.update({'size': 90, 'color': '#FFEE00'})
        self.assertEqual({**DEFAULTS, 'size': 90, 'color': '#ffee00'}, after)
        self.assertEqual([after], self.saved)
        self.assertEqual(after, self.look.snapshot())

    def test_invalid_update_changes_nothing(self):
        for bad in (None, [], {}, {'x': 1}, {'size': 5}, {'size': '60'}, {'size': True}, {'size': float('nan')},
                    {'bold': 1}, {'align': 'up'}, {'color': 'red'}, {'color': '#ffffff;'}, {'font': 'a"; x'},
                    {'font': 'x' * 200}, {'size': 90, 'footer': 'maybe'}, {'left': 50, 'right': 50}):
            with self.subTest(bad), self.assertRaises(ValueError):
                self.look.update(bad)
        self.assertEqual(DEFAULTS, self.look.snapshot())
        self.assertEqual([], self.saved)

    def test_opposite_edges_must_leave_room(self):
        self.look.update({'top': 10, 'bottom': 80})
        with self.assertRaises(ValueError):
            self.look.update({'top': 11})

    def test_load_skips_what_it_does_not_understand(self):
        self.look.load({'size': 100, 'color': 7, 'align': ['x'], 'old': 1})
        self.assertEqual({**DEFAULTS, 'size': 100}, self.look.snapshot())
        self.look.load({'left': 60, 'right': 60, 'size': 50})
        self.assertEqual({**DEFAULTS, 'size': 50}, self.look.snapshot())
        self.look.load(None)
        self.assertEqual(DEFAULTS, self.look.snapshot())

    def test_reset_keeps_the_text_hidden(self):
        self.look.update({'size': 90, 'visible': False})
        self.assertEqual({**DEFAULTS, 'visible': False}, self.look.reset())


if __name__ == '__main__':
    unittest.main()
