import unittest

from source_syntax import check_source


KEYMAP = '''#include <behaviors.dtsi>
/ {
  keymap {
    compatible = "zmk,keymap";
    default_layer {
      bindings = <&kp A &lt 1 LS(B)>;
    };
  };
};
'''


class SourceSyntaxTests(unittest.TestCase):
    def check(self, source):
        return check_source(source.encode('utf-8'))

    def test_accepts_plain_and_preprocessed_devicetree(self):
        self.assertEqual(self.check(KEYMAP), [])
        self.assertEqual(self.check('#if ENABLED\n' + KEYMAP + '#endif\n'), [])
        self.assertEqual(self.check('#include "another.keymap"\n'), [])

    def test_reports_missing_delimiter_on_the_binding_line(self):
        issues = self.check(KEYMAP.replace('LS(B)>;', 'LS(B);'))
        self.assertEqual(issues[0]['line'], 6)
        self.assertEqual(issues[0]['message'], "Expected '>'.")

    def test_reports_missing_property_semicolon_after_unicode(self):
        line = '/ { keymap { base { display-name = "한😀"; bindings = <&kp A>'
        [issue] = self.check(line + ' }; }; };')
        self.assertEqual(issue['column'], len(line.encode('utf-16-le')) // 2 + 1)
        self.assertEqual(issue['message'], "Expected ';'.")

    def test_checks_explicit_devicetree_alongside_standalone_helpers(self):
        helper = 'ZMK_BEHAVIOR(example, hold_tap, bindings = <&kp>, <&kp>;)\n'
        self.assertEqual(self.check(helper + KEYMAP), [])
        issues = self.check(helper + KEYMAP.replace('LS(B)>;', 'LS(B)>'))
        self.assertEqual(issues[0]['line'], 7)
        self.assertEqual(issues[0]['message'], "Expected ';'.")
        self.assertTrue(self.check(helper.replace(';)\n', ';\n') + KEYMAP))

    def test_accepts_standalone_macros_declared_in_the_draft(self):
        helper = '#define PARAMS tapping-term-ms = <120>;\n&mt { PARAMS };\n'
        self.assertEqual(self.check(helper + KEYMAP), [])

    def test_reports_unclosed_comments_and_conditionals(self):
        self.assertTrue(self.check(KEYMAP + '/*'))
        self.assertTrue(self.check('#if ENABLED\n' + KEYMAP))
