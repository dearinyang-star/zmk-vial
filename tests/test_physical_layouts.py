import tempfile
import unittest
from pathlib import Path

from physical_layouts import literal_layouts, project_layouts


LAYOUT = '''
    ortholinear: example {
        compatible = "zmk,physical-layout";
        display-name = "Two positions";
        keys = <&key_physical_attrs 100 100 200 0 0 0 0>,
               <&key_physical_attrs 125 100 0 0 (-1500) 50 100>;
    };
'''


class PhysicalLayoutTests(unittest.TestCase):
    def test_preserves_declared_binding_order_and_signed_rotation(self):
        [(label, name, keys)] = list(literal_layouts('/* Comment with braces {} */\n' + LAYOUT))
        self.assertEqual((label, name), ('ortholinear', 'Two positions'))
        self.assertEqual(keys, [[2, 0, 1, 1, 0, 0, 0], [0, 0, 1.25, 1, -15, 0.5, 1]])

    def test_rejects_an_entire_partial_or_invalid_expression(self):
        self.assertEqual(list(literal_layouts(LAYOUT.replace('125', 'WIDTH'))), [])
        self.assertEqual(list(literal_layouts(LAYOUT.replace('125', '0'))), [])
        self.assertEqual(list(literal_layouts(LAYOUT.replace('125', '125-100'))), [])

    def test_resolves_local_include_and_chosen_layout(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            keymap = root / 'test.keymap'
            (root / 'test-layouts.dtsi').write_text(LAYOUT)
            (root / 'other.dtsi').write_text(LAYOUT.replace('ortholinear', 'alternative'))
            found = project_layouts(root, keymap, '''
#include "other.dtsi"
/ { chosen { zmk,physical-layout = &alternative; }; };
''')
            self.assertEqual(len(found), 1)
            self.assertTrue(found[0]['selected'])
