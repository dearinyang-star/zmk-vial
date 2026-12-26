import unittest

from combos import combo_model, save_combo
from keymap import describe
from source_syntax import check_source

BASE = '''#include <behaviors.dtsi>
#include <dt-bindings/zmk/keys.h>
/ {
    keymap {
        compatible = "zmk,keymap";
        base { bindings = <&kp Q &kp W &kp E>; };
        nav { bindings = <&trans &trans &trans>; };
    };
};
'''
COMBO = {'name': 'combo_escape', 'binding': '&kp ESC', 'positions': [1, 0], 'layers': [1],
         'timeout': 55, 'idle': 120, 'slowRelease': True}


class ComboTests(unittest.TestCase):
    def setUp(self):
        self.layers = describe(BASE)['layers']

    def test_creates_updates_and_deletes_an_inline_combo(self):
        text = save_combo(BASE, self.layers, COMBO, None)
        self.assertTrue(text.startswith(BASE))
        self.assertEqual(check_source(text.encode()), [])
        self.assertEqual(combo_model(text, self.layers)['items'],
                         [{**COMBO, 'positions': [0, 1], 'editable': True}])
        updated = {**COMBO, 'name': 'combo_tab', 'binding': '&kp TAB', 'idle': -1,
                   'layers': [], 'slowRelease': False}
        text = save_combo(text, self.layers, updated, COMBO['name'])
        self.assertEqual(check_source(text.encode()), [])
        self.assertEqual(combo_model(text, self.layers)['items'],
                         [{**updated, 'positions': [0, 1], 'editable': True}])
        self.assertNotIn('slow-release', text)
        self.assertNotIn('require-prior-idle-ms', text)
        text = save_combo(text, self.layers, None, 'combo_tab', remove=True)
        self.assertEqual(combo_model(text, self.layers)['items'], [])
        self.assertEqual(check_source(text.encode()), [])

    def test_edits_original_preserving_unrelated_source_and_macros(self):
        original = '''/ {
    combos {
        compatible = "zmk,combos";
        keep: combo_escape { /* 유지 */ key-positions = <0 1>; bindings = <&kp ESC>; };
        source_combo { key-positions = <LEFT_THUMB 1>; bindings = <&kp X>; };
    };
};
'''
        text = BASE + original
        self.assertEqual([item['editable'] for item in combo_model(text, self.layers)['items']], [True, False])
        text = save_combo(text, self.layers, COMBO, COMBO['name'])
        self.assertIn('keep: combo_escape { /* 유지 */', text)
        self.assertIn('source_combo { key-positions = <LEFT_THUMB 1>; bindings = <&kp X>; };', text)
        self.assertEqual(check_source(text.encode()), [])
        with self.assertRaisesRegex(ValueError, 'source expressions'):
            save_combo(text, self.layers, None, 'source_combo', remove=True)

    def test_rejects_invalid_scope_positions_and_duplicate_names(self):
        for invalid in [{'positions': [0]}, {'positions': [0, 0]}, {'layers': [2]}, {'positions': [0, 3]},
                        {'binding': '&kp A &kp B'}]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                save_combo(BASE, self.layers, {**COMBO, **invalid}, None)
        text = save_combo(BASE, self.layers, COMBO, None)
        with self.assertRaisesRegex(ValueError, 'already uses'):
            save_combo(text, self.layers, COMBO, None)
