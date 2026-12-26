import unittest

from custom_behaviors import add_custom_behavior, custom_behaviors, custom_binding
from keymap import describe, edit
from source_syntax import check_source

BASE = '''#include <behaviors.dtsi>
#include <dt-bindings/zmk/keys.h>
/ {
    keymap {
        compatible = "zmk,keymap";
        default_layer { bindings = <&kp A &kp B &trans>; };
        nav { bindings = <&trans &trans &trans>; };
    };
};
'''
MACRO = {
    'kind': 'macro', 'name': '저장', 'waitMs': 15, 'tapMs': 30,
    'steps': [{'mode': 'press', 'key': 'LCTRL'}, {'mode': 'tap', 'key': 'S'},
              {'mode': 'release', 'key': 'LCTRL'}],
}
HOLD = {
    'kind': 'hold-tap', 'name': 'Nav space', 'term': 200, 'flavor': 'balanced', 'hold': 'mo', 'tap': 'kp',
}
SHIFT = {'kind': 'auto-shift', 'name': 'Long press shift', 'term': 170}


class CustomBehaviorTests(unittest.TestCase):
    def test_creates_and_assigns_all_types_in_a_new_keymap(self):
        text, macro = add_custom_behavior(BASE, MACRO)
        text, hold = add_custom_behavior(text, HOLD)
        text, shift = add_custom_behavior(text, SHIFT)
        self.assertTrue(text.startswith(BASE))
        self.assertIn('&macro_press &kp LCTRL &macro_tap &kp S &macro_release &kp LCTRL', text)
        self.assertEqual([entry['kind'] for entry in custom_behaviors(text)], ['macro', 'hold-tap', 'auto-shift'])
        bindings = [custom_binding(text, macro, {}, 2),
                    custom_binding(text, hold, {'hold': 1, 'tap': 'SPACE'}, 2),
                    custom_binding(text, shift, {'key': 'B'}, 2)]
        for index, binding in enumerate(bindings):
            text = edit(text, 0, index, binding)
        self.assertEqual(check_source(text.encode()), [])
        self.assertEqual(describe(text)['layers'][0]['keys'],
                         [f'&{macro}', f'&{hold} 1 SPACE', f'&{shift} LS(B) B'])
        self.assertEqual(describe(text)['layers'][1]['keys'], ['&trans'] * 3)

    def test_rejects_invalid_steps_or_duplicate_behavior_names(self):
        with self.assertRaisesRegex(ValueError, 'release for each'):
            add_custom_behavior(BASE, {**MACRO, 'steps': MACRO['steps'][:-1]})
        text, _ = add_custom_behavior(BASE, MACRO)
        with self.assertRaisesRegex(ValueError, 'already uses'):
            add_custom_behavior(text, MACRO)
        with self.assertRaises(ValueError):
            add_custom_behavior(BASE, {**MACRO, 'steps': [{'mode': [], 'key': 'S'}]})

    def test_rejects_nonexistent_layer_and_multiple_keycodes(self):
        text, hold = add_custom_behavior(BASE, HOLD)
        with self.assertRaisesRegex(ValueError, 'Layer must'):
            custom_binding(text, hold, {'hold': 2, 'tap': 'SPACE'}, 2)
        text, shift = add_custom_behavior(text, SHIFT)
        with self.assertRaisesRegex(ValueError, 'one ZMK keycode'):
            custom_binding(text, shift, {'key': 'A &kp B'}, 2)

    def test_reuses_an_existing_hold_tap_definition(self):
        text = BASE + '''/ {
          behaviors {
            custom: custom {
              compatible = "zmk,behavior-hold-tap";
              #binding-cells = <2>;
              bindings = <&kp>, <&tog>;
            };
          };
        };'''
        self.assertEqual(custom_binding(text, 'custom', {'hold': 'LCTRL', 'tap': 1}, 2), '&custom LCTRL 1')
