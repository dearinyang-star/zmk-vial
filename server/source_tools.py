"""Keymap utilities that leave non-targeted source intact."""
import re

from custom_behaviors import child_text, devicetree_nodes
from keymap import binding_problem, describe, parse, tokens
from layers import apply_replacements

HEADERS = {
    'bt.h': ('BT_',), 'outputs.h': ('OUT_',), 'ext_power.h': ('EP_',), 'backlight.h': ('BL_',),
    'rgb.h': ('RGB_',), 'pointing.h': ('MOVE_', 'SCRL_', 'MB', 'LCLK', 'RCLK', 'MCLK'),
}
MARKER = '/* Added by ZMK Keymap Builder */'
LOCALE_HEADER = re.compile(r'^\s*#\s*include\s*"(keys_[A-Za-z0-9_]+\.h)"', re.M)
DEFINITION = re.compile(r'^\s*#\s*define\s+([A-Z][A-Z_0-9]*)\s+[^\s]', re.M)
FEATURES = {
    'CONFIG_ZMK_POINTING': {'&mmv', '&msc', '&mkp'},
    'CONFIG_ZMK_RGB_UNDERGLOW': {'&rgb_ug'},
}


def required_features(source):
    refs = set()
    for match in tokens(source):
        if directive := re.match(r'#\s*define\s+(.+)', match[0], re.S):
            refs.update(part[0] for part in tokens(directive[1]))
        else:
            refs.add(match[0])
    return [option for option, behaviors in FEATURES.items() if behaviors & refs]


def binding_issues(layers, expected_count=None):
    issues = []
    for layer in layers:
        if expected_count is not None and len(layer['keys']) != expected_count:
            issues.append(f'{layer["label"]}: {len(layer["keys"])} bindings for a layout with {expected_count} keys.')
        for index, value in enumerate(layer['keys'], 1):
            if issue := binding_problem(value, len(layers)):
                issues.append(f'{layer["label"]}, key {index}: {issue}')
    return issues


def locale_keys(root, keymap, source):
    found = {}
    for name in dict.fromkeys(LOCALE_HEADER.findall(source)):
        for path in (keymap.parent / name, root / 'config' / name, root / name):
            resolved = path.resolve()
            if resolved.is_relative_to(root.resolve()) and resolved.is_file() and resolved.stat().st_size <= 1024 * 1024:
                try:
                    found[name[5:-2]] = list(dict.fromkeys(DEFINITION.findall(resolved.read_text(encoding='utf-8'))))
                except UnicodeError:
                    pass
                break
    return found


def manage_includes(source, cleanup=False):
    body = re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"', ' ', source)
    needed = {header for header, prefixes in HEADERS.items() if any(
        re.search(r'\b' + prefix + (r'[A-Z0-9_]\w*' if prefix.endswith('_') or prefix == 'MB' else r'\b'), body)
        for prefix in prefixes)}
    include = re.compile(r'(?m)^#\s*include\s*[<"]dt-bindings/zmk/([\w-]+\.h)[>"][ \t]*(.*?)(?:\r?\n|$)')
    if cleanup:
        source = include.sub(lambda line: '' if line[2] == MARKER and line[1] not in needed else line[0], source)
    missing = sorted(needed - set(match[1] for match in include.finditer(source)))
    if not missing:
        return source
    newline = '\r\n' if '\r\n' in source else '\n'
    return ''.join(f'#include <dt-bindings/zmk/{name}> {MARKER}{newline}' for name in missing) + source


def format_bindings(source, columns=12, row_ends=None):
    if type(columns) is not int or not 1 <= columns <= 32:
        raise ValueError('Choose between 1 and 32 keys per line.')
    if row_ends is not None and (not isinstance(row_ends, list) or any(type(value) is not int for value in row_ends)):
        raise ValueError('Enter valid physical row boundaries.')
    _, layers = parse(source)
    newline = '\r\n' if '\r\n' in source else '\n'
    replacements = []
    for layer in layers:
        span = layer['node']['properties']['bindings']
        start, end = span[0].start(), span[-1].end()
        if (span[0][0] != '<' or span[-1][0] != '>' or
                re.search(r'/\*|//|>\s*,|#', source[start:end])):
            continue
        keys = [source[a:b] for a, b in layer['spans']]
        breaks = [0, *(row_ends or range(columns, len(keys), columns)), len(keys)]
        if sorted(set(breaks)) != breaks:
            raise ValueError('Physical row boundaries do not match the keymap.')
        groups = [' '.join(keys[a:b]) for a, b in zip(breaks, breaks[1:])]
        original_line = source.rfind('\n', 0, layer['node']['start']) + 1
        indent = re.match(r'\s*', source[original_line:layer['node']['start']])[0]
        value = '<' + newline + ''.join(indent + '        ' + row + newline for row in groups) + indent + '    >'
        replacements.append((start, end, value))
    return apply_replacements(source, replacements)


def source_warnings(source):
    warnings = []
    labels = set()
    for node in devicetree_nodes(source):
        label = child_text(node, 'label')
        if label in labels:
            warnings.append(f'Duplicate node label: {label}.')
        elif label:
            labels.add(label)
        names = set()
        for child in node.named_children:
            if child.type not in ('property', 'node'):
                continue
            name = child_text(child, 'name')
            key = (child.type, name)
            if name and key in names:
                warnings.append(f'Duplicate {child.type} {name} in {child_text(node, "name")}.')
            names.add(key)
    if any(part[0] == '&reset' for part in tokens(source)):
        warnings.append('The legacy &reset behavior should be replaced with &sys_reset.')
    model = describe(source)
    if model['layers']:
        if len({len(layer['keys']) for layer in model['layers']}) > 1:
            warnings.append('The keymap layers have different binding counts.')
        warnings.extend(binding_issues(model['layers']))
    else:
        warnings.append(model['visualError'])
    return list(dict.fromkeys(warnings))[:15]
