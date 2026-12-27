import unittest

from behavior_catalog import edit_catalog, catalog_model
from custom_behaviors import custom_binding
from keymap import describe, edit
from layers import conditional_model, edit_layer, save_conditional, save_sensors, describe_sensors
from physical_layouts import json_layouts
from source_syntax import check_source
from source_tools import format_bindings, manage_includes

SOURCE = '''#include <behaviors.dtsi>
#include <dt-bindings/zmk/keys.h>
#define NAV 1
#define ONE_KEY &kp Z
/ {
    keymap {
        compatible = "zmk,keymap";
        base { bindings = <&kp Q ONE_KEY &mo NAV>; };
        nav { bindings = <&kp A &lt 2 SPACE &trans>; };
        ext { bindings = <&kp B &trans &trans>; };
    };
    combos {
        compatible = "zmk,combos";
        combo_esc { key-positions = <0 1>; layers = <1 2>; bindings = <&mo 2>; };
    };
    macros {
        example: example { compatible = "zmk,behavior-macro"; #binding-cells = <0>; bindings = <&mo NAV>; };
    };
};
'''


class EditorFeatureTests(unittest.TestCase):
    def test_preserves_adjacent_key_macros_when_editing(self):
        source = SOURCE.replace('#define ONE_KEY &kp Z', '#define ONE_KEY(letter) \\\n &kp letter').replace('ONE_KEY &mo', 'ONE_KEY(Z) &mo')
        self.assertEqual(describe(source)['layers'][0]['keys'], ['&kp Q', 'ONE_KEY(Z)', '&mo NAV'])
        self.assertEqual(edit(source, 0, 0, '&kp X'), source.replace('&kp Q ONE_KEY', '&kp X ONE_KEY'))
        unknown = source.replace('ONE_KEY(Z) &mo', 'EXTERNAL &mo')
        with self.assertRaisesRegex(ValueError, 'unresolved key macro'):
            edit(unknown, 0, 0, '&kp X')
        multi = SOURCE.replace('#define ONE_KEY &kp Z', '#define ONE_KEY &kp Z &kp B')
        self.assertEqual(describe(multi)['layers'][0]['keys'], ['&kp Q', 'ONE_KEY', 'ONE_KEY', '&mo NAV'])
        self.assertEqual(edit(multi, 0, 3, '&kp X'), multi.replace('&kp Q ONE_KEY &mo NAV', '&kp Q ONE_KEY &kp X'))
        with self.assertRaisesRegex(ValueError, 'multiple keys'):
            edit(multi, 0, 2, '&kp X')

    def test_layer_reference_updates_and_conditional_safety(self):
        conditional = save_conditional(SOURCE, 3, {'name': 'both', 'inputs': [1], 'target': 2})
        moved = edit_layer(conditional, 2, 'move', 1)
        self.assertEqual([item['name'] for item in describe(moved)['layers']], ['base', 'ext', 'nav'])
        self.assertIn('#define NAV 2', moved)
        self.assertIn('&kp Q ONE_KEY &mo NAV', moved)
        self.assertIn('layers = <2 1>; bindings = <&mo 1>;', moved)
        self.assertIn('bindings = <&mo NAV>; };', moved)
        self.assertEqual(conditional_model(moved)[0]['target'], 1)
        self.assertEqual(conditional_model(moved)[0]['inputs'], [2])
        self.assertEqual(check_source(moved.encode()), [])
        with self.assertRaisesRegex(ValueError, 'combo or conditional'):
            edit_layer(moved, 2, 'delete')

    def test_duplicate_and_rename_with_encoder_bindings(self):
        changed = save_sensors(SOURCE, 0, ['&inc_dec_kp C_VOL_UP C_VOL_DN'])
        changed = edit_layer(changed, 0, 'name', 'Main keyboard')
        changed = edit_layer(changed, 0, 'duplicate')
        self.assertEqual(describe_sensors(changed, 3), ['&inc_dec_kp C_VOL_UP C_VOL_DN'])
        self.assertEqual(describe(changed)['layers'][3]['label'], 'Main keyboard copy')
        changed = save_sensors(changed, 0, [])
        self.assertEqual(describe_sensors(changed, 0), [])
        self.assertEqual(check_source(changed.encode()), [])

    def test_layer_reference_forwarded_through_macro(self):
        spec = {'id':'switch_layer', 'name':'Switch layer', 'kind':'macro-one-param', 'fields':{
            'bindings':'<&macro_param_1to1>, <&mo MACRO_PLACEHOLDER>'}}
        source = edit_catalog(SOURCE, 'create', spec)
        source = edit(source, 0, 0, '&switch_layer 1')
        source = edit_layer(source, 1, 'move', 2)
        self.assertEqual(describe(source)['layers'][0]['keys'][0], '&switch_layer 2')
        self.assertIn('&mo MACRO_PLACEHOLDER', source)

    def test_behavior_definition_and_parameterized_macro(self):
        dance = {'id': 'td', 'name': 'Tap Dance', 'kind': 'tap-dance', 'fields': {'bindings': '&kp A &kp B'}}
        text = edit_catalog(SOURCE, 'create', dance)
        self.assertEqual(custom_binding(text, 'td', {}, 3), '&td')
        text = edit_catalog(text, 'update', {**dance, 'fields': {**dance['fields'], 'tapping-term-ms': '240'}})
        self.assertIn('tapping-term-ms = <240>;', text)
        text = edit_catalog(text, 'create', {'id': 'parameter', 'name': 'Parameterized', 'kind': 'macro-one-param',
            'fields': {'bindings': '<&macro_param_1to1>, <&kp MACRO_PLACEHOLDER>'}})
        self.assertEqual(custom_binding(text, 'parameter', {'param0':'C'}, 3), '&parameter C')
        text = edit(text, 0, 0, '&td')
        with self.assertRaisesRegex(ValueError, 'still referenced'):
            edit_catalog(text, 'remove', {'id':'td'})
        self.assertEqual(check_source(text.encode()), [])
        self.assertEqual(catalog_model(text)['entries'][-1]['kind'], 'macro-one-param')

    def test_layout_import_source_formatter_and_managed_includes(self):
        layout, = json_layouts([{'x': 1, 'y': 0, 'row': 0, 'col': 1}, {'x': 0, 'y': 0, 'row': 0, 'col': 0}])
        self.assertEqual([key[0] for key in layout[1]], [0, 1])
        with self.assertRaises(ValueError): json_layouts([{'x': 0, 'y': 0, 'w': -1}])
        text = edit(SOURCE, 0, 0, '&bt BT_SEL 2')
        text = manage_includes(text)
        self.assertIn('#include <dt-bindings/zmk/bt.h>', text)
        formatted = format_bindings(text, 2)
        self.assertEqual(describe(text), describe(formatted))
        self.assertIn('ONE_KEY', formatted)
        self.assertEqual(check_source(formatted.encode()), [])

    def test_rejects_malformed_macro_parameter_forwarding(self):
        spec = {'id': 'forward', 'name': 'Forward', 'kind': 'macro-one-param', 'fields': {
            'bindings': '<&macro_param_2to1>, <&kp MACRO_PLACEHOLDER>'}}
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            edit_catalog(SOURCE, 'create', spec)
