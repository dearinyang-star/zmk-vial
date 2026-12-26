import unittest

from custom_behaviors import add_custom_behavior
from keymap import describe, edit
from source_syntax import check_source
from timing import preserve_key_timing, refresh_timing, save_key_timings, save_timing, timing_model

SOURCE = '''#include <behaviors.dtsi>
#include <dt-bindings/zmk/keys.h>

&mt { quick-tap-ms = <115>; retro-tap; };
/ {
    keymap {
        compatible = "zmk,keymap";
        base { bindings = <&mt LSHIFT /* keep */ A &mt LCTRL B &lt 1 SPACE>; };
        nav { bindings = <&mt LALT C &trans &trans>; };
    };
};
'''


class TimingTests(unittest.TestCase):
    def test_updates_multiple_keys_without_replacing_existing_options_or_arguments(self):
        source = save_timing(SOURCE, {'retro-tap': True}, 0, 0)
        source = save_key_timings(source, 0, [0, 1], {'quick-tap-ms': 155}, merge=True)
        keys = describe(source)['layers'][0]['keys']
        settings = timing_model(source)['keys']
        self.assertEqual(settings[keys[0].split()[0][1:]]['values'], {'retro-tap': True, 'quick-tap-ms': 155})
        self.assertEqual(settings[keys[1].split()[0][1:]]['values'], {'quick-tap-ms': 155})
        self.assertEqual([binding.split()[1:] for binding in keys], [['LSHIFT', 'A'], ['LCTRL', 'B'], ['1', 'SPACE']])
        self.assertIn('LSHIFT /* keep */ A', source)
        self.assertEqual(save_key_timings(source, 0, [0, 1], {}), SOURCE)

    def test_shared_timing_is_split_only_for_selected_key_and_mixed_selection_is_rejected(self):
        source = save_timing(SOURCE, {'quick-tap-ms': 110}, 0, 0)
        label = describe(source)['layers'][0]['keys'][0].split()[0]
        source = edit(source, 0, 1, f'{label} LCTRL B')
        source = save_key_timings(source, 0, [0], {'quick-tap-ms': 220}, merge=True)
        settings = timing_model(source)['keys']
        self.assertEqual(settings[label[1:]]['values']['quick-tap-ms'], 110)
        with self.assertRaisesRegex(ValueError, 'supported Hold-Tap'):
            save_key_timings(source, 1, [0, 1], {'quick-tap-ms': 180}, merge=True)

    def test_key_override_isolated_and_inherits_new_defaults(self):
        source = save_timing(SOURCE, {'tapping-term-ms': 230})
        source = save_timing(source, {'quick-tap-ms': 145, 'retro-tap': False}, 0, 0)
        label = next(iter(timing_model(source)['keys']))
        self.assertEqual(describe(source)['layers'][0]['keys'],
                         [f'&{label} LSHIFT A', '&mt LCTRL B', '&lt 1 SPACE'])
        self.assertIn('LSHIFT /* keep */ A', source)
        self.assertIn('bindings = <&mt LALT C', source)
        source = save_timing(source, {'tapping-term-ms': 280, 'require-prior-idle-ms': -1})
        clone = source.split(f'{label}:')[1]
        self.assertIn('tapping-term-ms = <280>;', clone)
        self.assertIn('require-prior-idle-ms = <(-1)>;', clone)
        self.assertIn('quick-tap-ms = <145>;', clone)
        self.assertNotIn('retro-tap;', clone)
        self.assertEqual(check_source(source.encode()), [])
        self.assertEqual(save_timing(save_timing(source, {}, 0, 0), {}), SOURCE)

    def test_custom_timing_preserves_positional_properties_and_multiple_overrides(self):
        source, custom = add_custom_behavior(SOURCE, {'kind': 'auto-shift', 'name': 'Auto', 'term': 173})
        source += f'&{custom} {{ hold-trigger-key-positions = <1 2>; hold-trigger-on-release; }};\n'
        source = edit(source, 0, 0, f'&{custom} LS(A) A')
        source = edit(source, 1, 0, f'&{custom} LS(C) C')
        source = save_timing(source, {'tapping-term-ms': 190}, 0, 0)
        source = save_timing(source, {'tapping-term-ms': 250}, 1, 0)
        self.assertEqual(len(timing_model(source)['keys']), 2)
        self.assertEqual(source.count('hold-trigger-key-positions = <1 2>;'), 3)
        old = describe(source)['layers'][0]['keys'][0]
        changed = preserve_key_timing(source, old, f'&{custom} LS(D) D')
        self.assertEqual(changed, old.replace('LS(A) A', 'LS(D) D'))
        source = refresh_timing(edit(source, 0, 0, '&kp D'))
        self.assertEqual(len(timing_model(source)['keys']), 1)
        self.assertEqual(check_source(source.encode()), [])

    def test_invalid_properties_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'whole number'):
            save_timing(SOURCE, {'tapping-term-ms': 0})
        with self.assertRaisesRegex(ValueError, 'layer and key'):
            save_timing(SOURCE, {}, 3, 0)
        with self.assertRaisesRegex(ValueError, 'supported Hold-Tap'):
            save_timing(SOURCE, {'tapping-term-ms': 240}, 1, 1)
