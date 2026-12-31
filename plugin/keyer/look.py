# SPDX-FileCopyrightText: 2026 Dominik Zipperle
# SPDX-License-Identifier: GPL-3.0-or-later
"""
How the text on the keyer output looks. Every value has a range, so a bad request cannot break the picture.

This module does not import OpenLP, so it can be tested on its own.
"""
import math
import re
import threading

ALIGN = ('left', 'center', 'right')
VALIGN = ('top', 'middle', 'bottom')
FOOTER = ('off', 'first', 'always')
MAX_FONT_NAME = 100

# Sizes are in pixels on a 1920 x 1080 picture. The edges of the text area are in percent of the picture.
# The default is 40pt text at 28 pixels from the top left.
# The outline adds its own width to the edges, so they are a little smaller than that.
DEFAULTS = {
    'visible': True,           # the operator's switch for all text
    'follow_blank': True,      # also hide the text while the audience screen is blank
    'background': '#008000',
    'font': '',                # empty means the browser's standard sans-serif font
    'size': 53.3,
    'bold': False,
    'line_height': 115,        # percent of the font size
    'color': '#ffffff',
    'outline': 4,
    'outline_color': '#000000',
    'box': False,              # a solid box behind the text
    'box_color': '#000000',
    'align': 'left',
    'valign': 'top',
    'left': 1.3,
    'right': 0.2,
    'top': 2.2,
    'bottom': 2.2,
    'footer': 'off',           # song title and copyright: off, on the first slide, always
    'footer_size': 28,
}

RANGES = {
    'size': (16, 240), 'line_height': (80, 200), 'outline': (0, 20), 'footer_size': (12, 80),
    'left': (0, 90), 'right': (0, 90), 'top': (0, 90), 'bottom': (0, 90),
}
CHOICES = {'align': ALIGN, 'valign': VALIGN, 'footer': FOOTER}
COLORS = ('background', 'color', 'outline_color', 'box_color')
# The text area always keeps at least this much of the width and height
MIN_AREA = 10


def _check(name, value):
    """Return the value in its final form, or raise ValueError."""
    if name not in DEFAULTS:
        raise ValueError(f'unknown field: {name}')
    if name in RANGES:
        low, high = RANGES[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f'{name} must be a number')
        if not low <= value <= high:
            raise ValueError(f'{name} must be from {low} to {high}')
        return round(value, 1)
    if name in CHOICES:
        if value not in CHOICES[name]:
            raise ValueError(f'{name} must be one of ' + ', '.join(CHOICES[name]))
        return value
    if name in COLORS:
        if not isinstance(value, str) or not re.fullmatch('#[0-9a-fA-F]{6}', value):
            raise ValueError(f'{name} must be a color such as #00ff00')
        return value.lower()
    if name == 'font':
        if not isinstance(value, str) or len(value) > MAX_FONT_NAME or re.search(r'[\x00-\x1f"\\;{}<>]', value):
            raise ValueError('font must be the name of a font')
        return value.strip()
    if not isinstance(value, bool):
        raise ValueError(f'{name} must be true or false')
    return value


def _check_area(values):
    for one, other in (('left', 'right'), ('top', 'bottom')):
        if values[one] + values[other] > 100 - MIN_AREA:
            raise ValueError(f'{one} and {other} leave no room for the text')


class Look:
    """
    The current look. All methods are safe to call from several web server threads.
    """

    def __init__(self, save=None):
        self._lock = threading.Lock()
        self._save = save
        self._values = dict(DEFAULTS)

    def load(self, saved):
        """Take over saved values. Skip any that this version does not understand."""
        values = dict(DEFAULTS)
        for name, value in (saved if isinstance(saved, dict) else {}).items():
            try:
                values[name] = _check(name, value)
            except (ValueError, TypeError):
                continue
        try:
            _check_area(values)
        except ValueError:
            values.update({name: DEFAULTS[name] for name in ('left', 'right', 'top', 'bottom')})
        with self._lock:
            self._values = values

    def snapshot(self):
        with self._lock:
            return dict(self._values)

    def update(self, changes):
        """Change some values. Nothing changes if any of them is invalid."""
        if not isinstance(changes, dict) or not changes:
            raise ValueError('expected a JSON object')
        checked = {name: _check(name, value) for name, value in changes.items()}
        with self._lock:
            values = {**self._values, **checked}
            _check_area(values)
            return self._store(values)

    def reset(self):
        """Go back to the look of a new install. The text stays shown or hidden as it is."""
        with self._lock:
            return self._store({**DEFAULTS, 'visible': self._values['visible']})

    def _store(self, values):
        self._values = values
        if self._save:
            self._save(dict(values))
        return dict(values)
