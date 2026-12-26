from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app import Handler
from behavior_catalog import edit_catalog
from builds import Builds, missing_features
from combos import save_combo
from keymap import describe
from layers import edit_layer
from projects import add_reset_target, keymap_data, matrix_rows, remove_reset_target
from source_syntax import check_source
from source_tools import required_features


KEYMAP = '''#include <behaviors.dtsi>
/ {
    keymap {
        compatible = "zmk,keymap";
        base { bindings = <&kp A &kp B>; };
        nav { bindings = <&trans &trans>; };
        sym { bindings = <&none &none>; };
    };
};
'''


class UsabilityRegressions(unittest.TestCase):
    def test_invalid_visual_bindings_do_not_change_the_file(self):
        handler = Handler.__new__(Handler)
        with TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            source = project / 'source'
            source.mkdir()
            keymap = source / 'corne.keymap'
            keymap.write_text(KEYMAP)
            params = {'revision': keymap_data(keymap)['revision'], 'layer': 0}
            for binding in ('&kp A B', '&mo 9', '&mt LCTRL', '&none A'):
                for selection in ({'action': 'binding', 'key': 0}, {'action': 'bulk-binding', 'keys': [0, 1]}):
                    with self.subTest(binding=binding, action=selection['action']):
                        with self.assertRaisesRegex(ValueError, 'base, key'):
                            handler.save_keymap(project, keymap.name, {**params, **selection, 'binding': binding}, False)
                        self.assertEqual(keymap.read_text(), KEYMAP)
            result = handler.save_keymap(project, keymap.name,
                                         {**params, 'action': 'binding', 'key': 0, 'binding': '&mt LCTRL LS(A)'}, False)
            self.assertEqual(result['layers'][0]['keys'][0], '&mt LCTRL LS(A)')

    def test_build_rejects_a_missing_numeric_layer_before_queueing(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source = root / 'source'
            source.mkdir()
            (source / 'corne.keymap').write_text(KEYMAP.replace('&kp A', '&mo 9'))
            builds = Builds(root, None)
            self.addCleanup(builds.executor.shutdown)
            folder = builds.jobs / 'test'
            with self.assertRaisesRegex(ValueError, 'targets layer 9'):
                builds.start(folder, source, {'hasManifest': True, 'targets': []}, 'corne.keymap',
                             [], [{'board': 'nice_nano_v2'}], False)
            self.assertFalse(folder.exists())

    def test_builtin_labels_are_reserved_and_an_existing_collision_can_be_removed(self):
        spec = {'id': 'kp', 'name': 'Conflict', 'kind': 'tap-dance', 'fields': {'bindings': '&kp A &kp B'}}
        with self.assertRaisesRegex(ValueError, 'reserved'):
            edit_catalog(KEYMAP, 'create', spec)
        collision = KEYMAP + '''/ { behaviors {
            kp: conflict { compatible = "zmk,behavior-tap-dance"; #binding-cells = <0>; bindings = <&kp A>; };
        }; };'''
        fixed = edit_catalog(collision, 'remove', {'id': 'kp'})
        self.assertNotIn('kp: conflict', fixed)
        self.assertEqual(describe(fixed), describe(KEYMAP))

    def test_unrelated_conditionals_and_mod_tap_macros_allow_visual_layer_edits(self):
        source = '#define HRM_A &mt LCTRL A\n' + KEYMAP + '#ifdef FEATURE\n/ { model = "Optional"; };\n#endif\n'
        moved = edit_layer(source, 1, 'move', 2)
        self.assertEqual([layer['name'] for layer in describe(moved)['layers']], ['base', 'sym', 'nav'])
        self.assertIn('#ifdef FEATURE\n/ { model = "Optional"; };\n#endif', moved)
        self.assertFalse(describe('#ifdef FEATURE\n' + KEYMAP + '#endif\n')['layers'])

    def test_features_use_effective_config(self):
        features = required_features('#define MOUSE &mkp LCLK\n&rgb_ug RGB_TOG // &unused\n')
        self.assertEqual(features, ['CONFIG_ZMK_POINTING', 'CONFIG_ZMK_RGB_UNDERGLOW'])
        with TemporaryDirectory() as directory:
            config = Path(directory) / '.config'
            config.write_text('CONFIG_ZMK_POINTING=y\n# CONFIG_ZMK_RGB_UNDERGLOW is not set\n')
            self.assertEqual(missing_features(config, features), ['CONFIG_ZMK_RGB_UNDERGLOW'])

    def test_source_accepts_balanced_conditionals_inside_bindings(self):
        source = KEYMAP.replace('&kp A', '\n#ifdef FEATURE\n&kp A\n#else\n&kp C\n#endif\n')
        self.assertEqual(check_source(source.encode()), [])
        self.assertFalse(describe(source)['layers'])
        self.assertTrue(check_source(source.replace('#endif', '#else').encode()))
        self.assertTrue(check_source(source.replace('&kp C', 'INVALID {').encode()))

    def test_combo_rejects_duplicate_positions_only_on_overlapping_layers(self):
        layers = describe(KEYMAP)['layers']
        spec = {'name': 'first', 'binding': '&kp ESC', 'positions': [1, 0], 'layers': [0],
                'timeout': 50, 'idle': -1, 'slowRelease': False}
        source = save_combo(KEYMAP, layers, spec, None)
        source = save_combo(source, layers, {**spec, 'name': 'second', 'layers': [1]}, None)
        with self.assertRaisesRegex(ValueError, 'overlapping layer'):
            save_combo(source, layers, {**spec, 'name': 'third', 'layers': []}, None)

    def test_remove_reset_keeps_regular_matrix_targets(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            matrix = root / 'build.yaml'
            matrix.write_text('# Keep me\nboard: [nice_nano_v2]\n')
            before = matrix_rows(root)
            row, _ = add_reset_target(root, 'nice_nano_v2')
            with self.assertRaisesRegex(ValueError, 'available settings reset'):
                remove_reset_target(root, row['id'], 'another_board')
            remove_reset_target(root, row['id'], row['board'])
            self.assertEqual(matrix_rows(root), before)
            self.assertIn('# Keep me', matrix.read_text())
