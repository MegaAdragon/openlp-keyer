# SPDX-FileCopyrightText: 2026 Dominik Zipperle
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / 'plugin' / 'keyer'
sys.path.insert(0, str(PLUGIN))
from text import I18N_PATH, Text  # noqa: E402


class TestText(unittest.TestCase):
    def test_every_language_has_the_same_keys_and_placeholders(self):
        english = json.loads((I18N_PATH / 'en.json').read_text(encoding='utf-8'))
        for path in I18N_PATH.glob('*.json'):
            strings = json.loads(path.read_text(encoding='utf-8'))
            with self.subTest(path.name):
                self.assertEqual(list(english), list(strings))
                for key, value in strings.items():
                    self.assertTrue(value.strip(), key)
                    self.assertEqual(re.findall('{.*?}', english[key]), re.findall('{.*?}', value), key)

    def test_the_pages_use_exactly_the_keys_that_exist(self):
        code = {path.name: path.read_text(encoding='utf-8')
                for path in [*(PLUGIN / 'static').iterdir(), PLUGIN / 'keyerplugin.py'] if path.suffix != '.css'}
        used = set()
        for source in code.values():
            used.update(re.findall(r'data-(?:text|title)="(\w+)"|TEXT\.(\w+)|text\[\'(\w+)\'\]', source))
        self.assertEqual(set(Text().strings), {''.join(groups) for groups in used})

    def test_language_choice_and_english_as_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for name, strings in {'en': {'a': 'A', 'b': 'B'}, 'pt': {'a': 'P'}, 'pt_BR': {'a': 'Q'}}.items():
                (folder / f'{name}.json').write_text(json.dumps(strings), encoding='utf-8')
            text = Text()
            for asked, used, first in (('pt_BR', 'pt_BR', 'Q'), ('pt_PT', 'pt', 'P'), ('fr', 'en', 'A'), ('', 'en', 'A')):
                with self.subTest(asked):
                    text.load(asked, folder)
                    self.assertEqual((used, first, 'B'), (text.language, text['a'], text['b']))


if __name__ == '__main__':
    unittest.main()
