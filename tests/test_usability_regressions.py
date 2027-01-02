from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app import ConfirmKeymap, Handler
from behavior_catalog import edit_catalog
from builds import Builds, missing_features
from combos import save_combo
from keymap import describe, edit, edit_bindings
from layers import edit_layer
from projects import add_matrix_target, add_reset_target, enable_config_options, keymap_data, matrix_rows, remove_reset_target
from source_syntax import check_source
from source_tools import keymap_warnings, required_features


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
    def test_keymap_warnings_resolve_local_includes_and_report_positions(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root / 'sample.keymap'
            (root / 'extras.h').write_text('#define LOCAL_KEY C\n')
            source = '#include "extras.h"\n' + KEYMAP.replace('&kp A &kp B', '&kp LOCAL_KEY &kp NOPE &missing A')
            warnings = keymap_warnings(source, root, path)
            self.assertTrue(any('different binding counts' in warning for warning in warnings))
            self.assertTrue(any('base, key 2' in warning and 'NOPE' in warning for warning in warnings))
            self.assertTrue(any('base, key 3' in warning and '&missing' in warning for warning in warnings))
            self.assertFalse(any('LOCAL_KEY' in warning for warning in warnings))
            self.assertEqual(keymap_warnings(KEYMAP.replace('&kp A &kp B', '&kp EXCL &kp DLLR')), [])
            custom = KEYMAP.replace('&kp A', '&local B') + '''
                / { behaviors { local: local { compatible = "zmk,behavior-hold-tap"; #binding-cells = <2>; }; }; };'''
            self.assertEqual(keymap_warnings(custom), ['base, key 1: &local declares 2 parameter(s), but this binding has 1.'])

    def test_warn_before_writing_visual_bindings_or_source_with_missing_positions(self):
        with TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            source = project / 'source'
            source.mkdir()
            path = source / 'sample.keymap'
            path.write_text(KEYMAP)
            handler = Handler.__new__(Handler)
            revision = keymap_data(path)['revision']
            update = {'revision': revision, 'action': 'binding', 'layer': 0, 'key': 0, 'binding': '&kp FOO'}
            with self.assertRaises(ConfirmKeymap) as pending:
                handler.save_keymap(project, path.name, update, False)
            self.assertIn('base, key 1: Unrecognized keycode FOO.', pending.exception.warnings)
            self.assertEqual(path.read_text(), KEYMAP)
            accepted = handler.save_keymap(project, path.name, {**update, 'acceptWarnings': True}, False)
            draft = KEYMAP.replace('&kp A &kp B', '&kp A')
            with self.assertRaises(ConfirmKeymap):
                handler.save_keymap(project, path.name, {'revision': accepted['revision'], 'source': draft}, False)
            restored = handler.save_keymap(project, path.name, {'revision': accepted['revision'], 'action': 'restore-source',
                                                               'source': KEYMAP}, False)
            batch = handler.save_keymap(project, path.name, {'revision': restored['revision'], 'action': 'bulk-binding',
                                                            'layer': 0, 'keys': [0, 1], 'binding': '&mt LCTRL A',
                                                            'keepTap': True}, False)
            self.assertEqual(batch['layers'][0]['keys'], ['&mt LCTRL A', '&mt LCTRL B'])

    def test_hold_tap_definitions_only_accept_behavior_references(self):
        spec = {'id': 'home_row', 'name': 'Home row', 'kind': 'hold-tap',
                'fields': {'bindings': '&kp A &kp B', 'tapping-term-ms': '200'}}
        with self.assertRaisesRegex(ValueError, 'references without arguments'):
            edit_catalog(KEYMAP, 'create', spec)
        spec['fields']['bindings'] = '<&kp>, <&kp>'
        self.assertIn('bindings = <&kp>, <&kp>;', edit_catalog(KEYMAP, 'create', spec))

    def test_layer_symbols_and_comments_follow_their_layer(self):
        source = '#define NAV 1 // navigation\n' + KEYMAP.replace('&kp A', '&mo NAV')
        source = source.replace('    nav {', '    // Navigation layer\n    nav {')
        result = edit_layer(source, 1, 'move', 2)
        self.assertIn('#define NAV 2 // navigation', result)
        self.assertIn('&mo NAV', result)
        self.assertIn('// Navigation layer\n    nav {', result)
        self.assertLess(result.index('sym {'), result.index('// Navigation layer'))
        self.assertEqual(edit_layer(result, 2, 'move', 1), source)

    def test_feature_config_preserves_unrelated_options_and_manual_matrix_entries(self):
        with TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            config = project / 'config'
            config.mkdir()
            path = config / 'corne_left.conf'
            path.write_bytes(b'# User config\r\nCONFIG_ZMK_BACKLIGHT=n\r\nCONFIG_ZMK_SLEEP=y\r\n')
            enable_config_options(project, path.name, required_features('&bl BL_TOG'))
            self.assertEqual(path.read_bytes(), b'# User config\r\nCONFIG_ZMK_BACKLIGHT=y\r\nCONFIG_ZMK_SLEEP=y\r\n')
            (project / 'build.yaml').write_text('board: [nice_nano_v2]\n')
            before = matrix_rows(project)
            spec = {'board': 'nice_nano_v2', 'shield': 'corne_left', 'snippet': 'studio-rpc-usb-uart',
                    'cmake-args': '-DCONFIG_ZMK_STUDIO=y', 'artifact-name': 'custom'}
            row, added = add_matrix_target(project, spec)
            self.assertTrue(added)
            self.assertEqual(matrix_rows(project), [*before, row])
            self.assertEqual(add_matrix_target(project, spec), (row, False))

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
        first = describe(source)['layers'][0]
        self.assertEqual(first['protectedKeys'][0]['bindings'], ['&kp A', '&kp C'])
        self.assertEqual(edit(source, 0, 1, '&kp Z'), source.replace('&kp B', '&kp Z'))
        with self.assertRaisesRegex(ValueError, 'Conditional binding'):
            edit_bindings(source, 0, {0: '&kp X', 1: '&kp Y'})
        self.assertTrue(check_source(source.replace('#endif', '#else').encode()))
        self.assertTrue(check_source(source.replace('&kp C', 'INVALID {').encode()))

    def test_saving_a_key_next_to_conditional_layers_preserves_the_branches(self):
        layer = '    nav { bindings = <&trans &trans>; };'
        source = KEYMAP.replace(layer, f'#ifdef FEATURE\n{layer}\n#endif')
        model = describe(source)
        self.assertTrue(model['conditionalOrder'])
        self.assertTrue(model['layers'][1]['conditional'])
        self.assertEqual(edit(source, 2, 0, '&kp A'), source.replace('<&none &none>', '<&kp A &none>'))
        with self.assertRaisesRegex(ValueError, 'preprocessor conditional'):
            edit(source, 1, 0, '&kp A')
        with self.assertRaisesRegex(ValueError, 'change layer numbers'):
            edit_layer(source, 2, 'move', 1)
        with TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            (project / 'source').mkdir()
            path = project / 'source' / 'corne.keymap'
            path.write_text(source, encoding='utf-8', newline='')
            handler = Handler.__new__(Handler)
            request = {'action': 'binding', 'layer': 2, 'key': 0, 'revision': keymap_data(path)['revision']}
            with self.assertRaisesRegex(ValueError, 'named layer'):
                handler.save_keymap(project, path.name, {**request, 'binding': '&mo 1'}, False)
            saved = handler.save_keymap(project, path.name, {**request, 'binding': '&kp A'}, False)
            self.assertEqual(saved['source'], source.replace('<&none &none>', '<&kp A &none>'))
            self.assertTrue(saved['combos'].get('error'))

    def test_unknown_positions_in_one_layer_do_not_block_other_layers(self):
        source = KEYMAP.replace('&kp A', '\n#if FEATURE\n&kp A\n#endif\n')
        base, nav, _ = describe(source)['layers']
        self.assertIn('different numbers of keys', base['visualError'])
        self.assertEqual(nav['keys'], ['&trans', '&trans'])
        self.assertEqual(edit(source, 1, 1, '&kp X'), source.replace('nav { bindings = <&trans &trans>',
                                                                  'nav { bindings = <&trans &kp X>'))
        unstable = '#if FEATURE\n#define ROW &kp A &kp B\n#else\n#define ROW &kp A\n#endif\n'
        unstable += KEYMAP.replace('&kp A &kp B', 'ROW &kp C')
        base, nav, _ = describe(unstable)['layers']
        self.assertIn('produced by ROW', base['visualError'])
        self.assertEqual(nav['keys'], ['&trans', '&trans'])

    def test_bulk_conversion_preserves_macro_positions(self):
        source = '#define ROW &kp A &kp B\n' + KEYMAP.replace('&kp A &kp B', 'ROW &kp C')
        model = describe(source)
        self.assertEqual(model['layers'][0]['protectedKeys'][0]['line'], 1)
        self.assertEqual(edit_layer(source, 0, 'fill', 'clear'), source.replace('ROW &kp C', 'ROW &trans'))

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
