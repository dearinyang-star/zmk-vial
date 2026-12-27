import tempfile
import unittest
from pathlib import Path

from builds import cmake_args
from keymap import add_layer, describe, edit, edit_bindings
from projects import RequestError, add_reset_target, copy_source, matrix_rows, mounted_build_projects, target

SOURCE = '''#include <behaviors.dtsi>
/ {
    behaviors {
        custom: example {
            bindings = <&kp>, <&kp>;
        };
    };
    keymap {
        compatible = "zmk,keymap";
        base {
            display-name = "Base";
            bindings = <&kp LS(A) /* preserve */ &custom LC(B) TAB>, <&none>;
        };
    };
};
'''


class KeymapTests(unittest.TestCase):
    def test_edits_selected_keys_and_preserves_the_other_bindings(self):
        updated = edit_bindings(SOURCE, 0, {2: '&kp Z', 0: '&kp A'})
        self.assertEqual(describe(updated)['layers'][0]['keys'], ['&kp A', '&custom LC(B) TAB', '&kp Z'])
        self.assertIn('/* preserve */ &custom LC(B) TAB', updated)
        with self.assertRaises(ValueError):
            edit_bindings(SOURCE, 0, {0: '&kp A', 3: '&kp B'})

    def test_reads_grouped_bindings_and_keeps_non_layer_source(self):
        layer = describe(SOURCE)['layers'][0]
        self.assertEqual(layer['label'], 'Base')
        self.assertEqual(layer['keys'], ['&kp LS(A)', '&custom LC(B) TAB', '&none'])
        self.assertEqual(edit(SOURCE, 0, 1, '&kp C'), SOURCE.replace('&custom LC(B) TAB', '&kp C'))

    def test_appends_transparent_layer_without_rewriting_existing_layers(self):
        text = SOURCE.replace('\n', '\r\n')
        edited = add_layer(text, 'nav')
        self.assertNotIn('\n', edited.replace('\r\n', ''))
        layers = describe(edited)['layers']
        self.assertEqual(layers[0], describe(SOURCE)['layers'][0])
        self.assertEqual(layers[1]['keys'], ['&trans'] * 3)
        with self.assertRaises(ValueError):
            add_layer(edited, 'nav')

    def test_conditionals_are_left_for_source_editing(self):
        conditional = SOURCE.replace('&kp LS(A)', '\n#if FEATURE\n&kp LS(A)\n#endif\n')
        self.assertIn('different numbers of keys', describe(conditional)['layers'][0]['visualError'])
        with self.assertRaises(ValueError):
            edit(conditional, 0, 0, '&kp C')

    def test_rejects_missing_positions_and_multiple_bindings(self):
        with self.assertRaises(ValueError):
            edit(SOURCE, 0, -1, '&kp C')
        with self.assertRaises(ValueError):
            edit(SOURCE, 0, 0, '&kp C &kp D')


class ProjectTests(unittest.TestCase):
    def test_discovers_mounted_build_projects_without_following_external_links(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp)
            mount = parent / 'mount'
            mount.mkdir()
            outside = parent / 'outside'
            outside.mkdir()
            (outside / 'west.yml').touch()
            (mount / 'external').symlink_to(outside)
            (mount / 'corne' / 'config').mkdir(parents=True)
            (mount / 'corne' / 'config' / 'west.yml').touch()
            (mount / 'build.yml').touch()
            self.assertEqual(mounted_build_projects(mount, 'Examples'), [{'name': 'corne', 'location': 'corne'}])
            self.assertEqual(mounted_build_projects(mount, 'Examples', workspace_mounted=True), [
                {'name': 'Examples', 'location': '.'}, {'name': 'corne', 'location': 'corne'}])
            (mount / 'config').mkdir()
            (mount / 'config' / 'west.yml').touch()
            self.assertEqual(mounted_build_projects(mount, 'Examples'), [
                {'name': 'Examples', 'location': '.'}, {'name': 'corne', 'location': 'corne'}])

    def test_adds_an_independent_reset_to_the_existing_file_once_per_board(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'build.yml'
            path.write_text('# keep the build comment\nboard: [nice_nano_v2, xiao_ble//zmk]\n'
                            'shield: [corne_left, corne_right]\n')
            original = matrix_rows(root)
            reset, added = add_reset_target(root, 'nice_nano_v2')
            self.assertTrue(added)
            self.assertEqual(reset['shield'], 'settings_reset')
            self.assertEqual(matrix_rows(root), [*original, reset])
            saved = path.read_text()
            self.assertIn('# keep the build comment', saved)
            self.assertEqual(add_reset_target(root, 'nice_nano_v2'), (reset, False))
            self.assertEqual(path.read_text(), saved)
            other, _ = add_reset_target(root, 'xiao_ble//zmk')
            self.assertEqual(matrix_rows(root), [*original, reset, other])
            self.assertFalse((root / 'build.yaml').exists())

    def test_settings_reset_keeps_an_onboard_controller_job(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'build.yaml').write_text('board: [split_left, split_right]\n')
            original = matrix_rows(root)
            reset, _ = add_reset_target(root, 'split_left')
            self.assertEqual(reset['side'], '')
            self.assertEqual(reset['keyboard'], 'settings_reset')
            self.assertEqual(matrix_rows(root), [*original, reset])

    def test_creates_a_matrix_for_a_manually_entered_controller(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(RequestError):
                add_reset_target(root, '-bad-board')
            self.assertFalse((root / 'build.yaml').exists())
            reset, _ = add_reset_target(root, 'xiao_ble//zmk')
            self.assertEqual(matrix_rows(root), [reset])
            self.assertIn('shield: settings_reset', (root / 'build.yaml').read_text())

    def test_expands_matrix_and_applies_include_exclude(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'build.yaml').write_text('''board: [nice_nano_v2]
shield: [corne_left, corne_right, extra]
exclude:
  - shield: extra
include:
  - shield: corne_left
    snippet: studio-rpc-usb-uart
  - board: xiao_ble//zmk
    shield: totem_right led
    artifact-name: totem_right
''')
            rows = matrix_rows(root)
        self.assertEqual([(row['keyboard'], row['side']) for row in rows],
                         [('corne', 'left'), ('corne', 'right'), ('totem', 'right')])
        self.assertEqual(rows[0]['snippet'], 'studio-rpc-usb-uart')
        self.assertEqual(rows[2]['artifact-name'], 'totem_right')

    def test_matrix_bounds_expansion_and_preserves_board_qualifiers(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'build.yaml').write_text('board: [' + ', '.join(['test'] * 257) + ']')
            with self.assertRaises(RequestError):
                matrix_rows(root)
        row = target({'board': 'board@1.0/nrf/zmk', 'shield': 'test_left'}, 0)
        self.assertEqual(row['board'], 'board@1.0/nrf/zmk')
        self.assertEqual(row['artifact-name'], 'test_left-board_1.0_nrf_zmk-zmk')

    def test_copy_uses_only_snapshot_for_internal_links(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / 'source'
            source.mkdir()
            (source / 'base.keymap').write_text(SOURCE)
            (source / 'link.keymap').symlink_to(source / 'base.keymap')
            destination = root / 'copy'
            copy_source(source, destination)
            self.assertEqual((destination / 'link.keymap').resolve(), destination / 'base.keymap')
            (source / 'outside').symlink_to(root)
            with self.assertRaises(RequestError):
                copy_source(source, root / 'other')

    def test_cmake_options_preserve_values_and_reserve_keymap(self):
        self.assertEqual(cmake_args({'cmake-args': '-DCONFIG_ZMK_STUDIO=y -DNAME="two words"'}),
                         ['-DCONFIG_ZMK_STUDIO=y', '-DNAME=two words'])
        with self.assertRaises(RequestError):
            cmake_args({'cmake-args': '-DKEYMAP_FILE:FILEPATH=another.keymap'})


if __name__ == '__main__':
    unittest.main()
