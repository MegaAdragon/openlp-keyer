# SPDX-FileCopyrightText: 2026 Dominik Zipperle
# SPDX-License-Identifier: GPL-3.0-or-later
"""
The add-on's own text, one JSON file per language in the folder i18n. To add a language, copy en.json and translate it.

This module does not import OpenLP, so it can be tested on its own.
"""
import json
from pathlib import Path

I18N_PATH = Path(__file__).resolve().parent / 'i18n'


class Text:
    """
    The text in one language. English fills in for anything a language does not have.
    """
    def __init__(self):
        self.load('en')

    def load(self, language, folder=I18N_PATH):
        """Use the file for a language such as "de" or "pt_BR". Also accepts "pt" for the latter."""
        self.language = 'en'
        self.strings = self._read(folder / 'en.json')
        names = [path.stem for path in folder.glob('*.json')]
        for name in (language, language.split('_')[0]):
            if name in names:
                self.strings.update(self._read(folder / f'{name}.json'))
                self.language = name
                break

    def __getitem__(self, key):
        return self.strings[key]

    def script(self):
        """The text as JavaScript for the web pages."""
        language = json.dumps(self.language.replace('_', '-'))
        return f"'use strict';\nconst LANGUAGE = {language};\nconst TEXT = {json.dumps(self.strings)};\n"

    @staticmethod
    def _read(path):
        return json.loads(path.read_text(encoding='utf-8'))
