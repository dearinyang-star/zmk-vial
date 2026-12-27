"""Keymap utilities that leave non-targeted source intact."""
import re
import sys
from functools import lru_cache
from pathlib import Path

from behavior_schema import RESERVED_LABELS
from combos import properties
from custom_behaviors import child_text, devicetree_nodes
from keymap import binding_parts, binding_problem, bindings, describe, parse, tokens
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
    'CONFIG_ZMK_BACKLIGHT': {'&bl'},
}
INCLUDE = re.compile(r'^#\s*include\s*[<"]([^">]+)[">]')
SYMBOL = re.compile(r'\b[A-Za-z_][A-Za-z_0-9]*\b')
KEY_FUNCTIONS = {'LC', 'LS', 'LA', 'LG', 'RC', 'RS', 'RA', 'RG'}
MODIFIERS = {'MOD_LCTL', 'MOD_LSFT', 'MOD_LALT', 'MOD_LGUI', 'MOD_RCTL', 'MOD_RSFT', 'MOD_RALT', 'MOD_RGUI'}
KEY_ARGS = {'&kp': (0,), '&kt': (0,), '&sk': (0,), '&mt': (0, 1), '&lt': (1,), '&inc_dec_kp': (0, 1)}


@lru_cache(maxsize=1)
def standard_keycodes():
    root = Path(__file__).resolve().parent
    catalog = (root if getattr(sys, 'frozen', False) else root.parent) / 'web' / 'zmk-keycodes.js'
    # The picker omits aliases and shifted symbols from ZMK's MIT-licensed keys.h.
    aliases = (root / 'zmk-keycode-aliases.txt').read_text(encoding='utf-8')
    return set(re.findall(r"^\s*\['([A-Z_0-9]+)',", catalog.read_text(encoding='utf-8'), re.M)) | set(aliases.split())


def keymap_documents(source, root=None, path=None):
    documents = [source]
    if root is None or path is None:
        return documents
    root = root.resolve()
    pending = [(path.parent, source)]
    seen = {path.resolve()}
    for directory, text in pending:
        for token in tokens(text):
            include = INCLUDE.match(token[0]) if token.group('directive') else None
            if not include:
                continue
            for base in (directory, root / 'config', root):
                candidate = (base / include[1]).resolve()
                if (not candidate.is_relative_to(root) or candidate in seen or not candidate.is_file()
                        or candidate.stat().st_size > 1024 * 1024):
                    continue
                seen.add(candidate)
                try:
                    body = candidate.read_text(encoding='utf-8')
                except (OSError, UnicodeError):
                    continue
                documents.append(body)
                pending.append((candidate.parent, body))
                if len(documents) >= 32:
                    return documents
                break
    return documents


def keymap_warnings(source, root=None, path=None, expected_count=None):
    model = describe(source)
    layers = model['layers']
    warnings = binding_issues(layers, expected_count, conditional_order=model.get('conditionalOrder', False))
    known = [layer for layer in layers if not layer.get('visualError')]
    counts = {len(layer['keys']) for layer in known}
    if len(counts) > 1:
        sizes = ', '.join(f'{layer["label"]} ({len(layer["keys"])})' for layer in known)
        warnings.insert(0, f'Layers have different binding counts: {sizes}. Missing bindings can shift key positions.')
    labels = {}
    names = set()
    for document in keymap_documents(source, root, path):
        for match in tokens(document):
            if match.group('directive') and (definition := re.match(r'#\s*define\s+([A-Za-z_]\w*)', match[0])):
                names.add(definition[1])
        for node in devicetree_nodes(document):
            if label := child_text(node, 'label'):
                count = child_text(properties(node).get('#binding-cells'), 'value')
                labels[label] = int(count[1:-1].strip()) if re.fullmatch(r'<\s*[0-9]+\s*>', count) else None
    codes = standard_keycodes() | names
    def inspect(value, prefix, reference_only=False):
        parts = binding_parts(value)
        if not parts or not parts[0].startswith('&'):
            return
        ref, *args = parts
        label = ref[1:]
        expected = labels.get(label)
        if label not in RESERVED_LABELS and label not in labels and label not in names:
            warnings.append(f'{prefix}: {ref} was not found in standard ZMK or the available project source.')
        if reference_only:
            return
        if expected is not None and len(args) != expected:
            warnings.append(f'{prefix}: {ref} declares {expected} parameter(s), but this binding has {len(args)}.')
        for position in KEY_ARGS.get(ref, ()):
            if position >= len(args):
                continue
            expression = re.sub(r'\b(?:0[xX][0-9a-fA-F]+|0[bB][01]+|[0-9]+)\b', '', args[position])
            for symbol in SYMBOL.finditer(expression):
                function = expression[symbol.end():].startswith('(')
                if symbol[0] not in codes and not (function and symbol[0] in KEY_FUNCTIONS):
                    warnings.append(f'{prefix}: Unrecognized {"keycode expression" if function else "keycode"} {symbol[0]}.')

    for layer in layers:
        for index, value in enumerate(layer['keys'], 1):
            if index - 1 not in layer.get('protectedKeys', {}):
                inspect(value, f'{layer["label"]}, key {index}')
    for node in devicetree_nodes(source):
        props = properties(node)
        kind = child_text(props.get('compatible'), 'value')
        is_combo = child_text(properties(node.parent).get('compatible'), 'value') == '"zmk,combos"' if node.parent else False
        if not is_combo and not kind.startswith('"zmk,behavior-'):
            continue
        name = child_text(node, 'label') or child_text(node, 'name')
        if kind == '"zmk,behavior-mod-morph"':
            for field in ('mods', 'keep-mods'):
                for symbol in SYMBOL.findall(child_text(props.get(field), 'value')):
                    if symbol.startswith('MOD_') and symbol not in MODIFIERS and symbol not in names:
                        warnings.append(f'{name}: Unrecognized modifier {symbol} in {field}.')
        if prop := props.get('bindings'):
            raw = prop.text.decode().split('=', 1)[1].strip().removesuffix(';')
            try:
                positions = bindings(tokens(raw))
            except ValueError:
                continue
            ref_only = kind in ('"zmk,behavior-hold-tap"', '"zmk,behavior-sticky-key"', '"zmk,behavior-sensor-rotate-var"')
            for index, (start, end) in enumerate(positions, 1):
                inspect(raw[start:end], f'{name}, action {index}', reference_only=ref_only)
    return list(dict.fromkeys(warnings))


def selected_key_count(layouts):
    counts = {len(layout['keys']) for layout in layouts
              if layout['selected'] and not layout['id'].startswith('project-json-')}
    return next(iter(counts)) if len(counts) == 1 else None


def required_features(source):
    refs = set()
    for match in tokens(source):
        if directive := re.match(r'#\s*define\s+(.+)', match[0], re.S):
            refs.update(part[0] for part in tokens(directive[1]))
        else:
            refs.add(match[0])
    return [option for option, behaviors in FEATURES.items() if behaviors & refs]


def binding_issues(layers, expected_count=None, *, conditional_order=False):
    issues = []
    for layer in layers:
        if expected_count is not None and not layer.get('visualError') and len(layer['keys']) != expected_count:
            issues.append(f'{layer["label"]}: {len(layer["keys"])} bindings for a layout with {expected_count} keys.')
        for index, value in enumerate(layer['keys'], 1):
            if index - 1 not in layer.get('protectedKeys', {}) and (
                    issue := binding_problem(value, None if conditional_order else len(layers))):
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
        if layer.get('error') or layer['locked']:
            continue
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


def source_warnings(source, root=None, path=None, expected_count=None):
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
    warnings.extend(keymap_warnings(source, root, path, expected_count))
    if not model['layers']:
        warnings.append(model['visualError'])
    else:
        warnings.extend(f'{layer["label"]}: {layer["visualError"]}' for layer in model['layers'] if layer.get('visualError'))
    return list(dict.fromkeys(warnings))[:15]
