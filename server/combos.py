"""Edit inline ZMK combos while preserving the rest of the keymap."""
import re

from custom_behaviors import child_text, devicetree_nodes, number
from keymap import BINDING, binding_problem

NAME = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,62}', re.ASCII)
INTEGER = r'(?:\(-?(?:0|[1-9][0-9]*)\)|0|[1-9][0-9]*)'
CELL_ARRAY = re.compile(rf'<\s*{INTEGER}(?:\s+{INTEGER})*\s*>', re.ASCII)
FIELDS = {
    'key-positions': 'positions', 'bindings': 'binding', 'timeout-ms': 'timeout',
    'layers': 'layers', 'require-prior-idle-ms': 'idle', 'slow-release': 'slowRelease',
}


def properties(node):
    return {child_text(prop, 'name'): prop for prop in node.named_children if prop.type == 'property'}


def combo_group(source):
    groups = []
    for node in devicetree_nodes(source):
        compatible = properties(node).get('compatible')
        if compatible is not None and child_text(compatible, 'value') == '"zmk,combos"':
            groups.append(node)
    if len(groups) > 1 or (groups and (child_text(groups[0].parent, 'name') != '/'
                                      or groups[0].parent.parent.type != 'document')):
        raise ValueError('Multiple or conditional combo groups can be edited in Source.')
    return groups[0] if groups else None


def cells(value):
    if not CELL_ARRAY.fullmatch(value):
        raise ValueError()
    return [int(part) for part in re.findall(r'-?[0-9]+', value)]


def combo_values(spec, layers):
    if not isinstance(spec, dict):
        raise ValueError('Enter combo settings.')
    name = spec.get('name', '')
    binding = spec.get('binding', '')
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError('Use a combo name starting with a letter, followed by letters, digits, underscores or hyphens.')
    if not isinstance(binding, str) or not BINDING.fullmatch(binding):
        raise ValueError('Enter one ZMK result binding, for example &kp ESC.')
    depth = 0
    for char in binding:
        if char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth < 0:
                break
    if depth != 0:
        raise ValueError('Unbalanced parentheses in the combo result.')
    scope = spec.get('layers')
    positions = spec.get('positions')
    if not isinstance(scope, list) or any(type(i) is not int or not 0 <= i < len(layers) for i in scope):
        raise ValueError('Choose valid layers for this combo.')
    available = min(len(layers[i]['keys']) for i in scope or range(len(layers)))
    if (not isinstance(positions, list) or len(positions) < 2 or
            any(type(i) is not int or not 0 <= i < available for i in positions) or len(set(positions)) != len(positions)):
        raise ValueError('Choose at least two distinct key positions available on the combo layers.')
    if type(spec.get('slowRelease')) is not bool:
        raise ValueError('Choose when the combo releases.')
    return {'name': name, 'binding': binding, 'positions': sorted(positions), 'layers': sorted(set(scope)),
            'timeout': number(spec.get('timeout'), 'Combo timeout', 1, 60000),
            'idle': number(spec.get('idle'), 'Prior idle', -1, 60000), 'slowRelease': spec['slowRelease']}


def read_entry(node, layers):
    name = child_text(node, 'name')
    props = properties(node)
    try:
        prop, = props['bindings'].children_by_field_name('value')
        binding = re.sub(r'/\*[\s\S]*?\*/|//[^\n]*', ' ', prop.text.decode())
        if not binding.startswith('<') or not binding.endswith('>'):
            raise ValueError()
        binding = ' '.join(binding[1:-1].split())
        values = {'name': name, 'binding': binding, 'timeout': 50, 'idle': -1,
                  'layers': [], 'slowRelease': 'slow-release' in props}
        for prop_name in ('key-positions', 'layers', 'timeout-ms', 'require-prior-idle-ms'):
            if prop_name not in props:
                continue
            prop, = props[prop_name].children_by_field_name('value')
            raw = re.sub(r'/\*[\s\S]*?\*/|//[^\n]*', ' ', prop.text.decode())
            numbers = cells(raw)
            if prop_name in ('key-positions', 'layers'):
                values[FIELDS[prop_name]] = numbers
            else:
                value, = numbers
                values[FIELDS[prop_name]] = value
        return {**combo_values(values, layers), 'editable': True}
    except (KeyError, ValueError):
        return {'name': name, 'editable': False}


def combo_model(source, layers):
    try:
        group = combo_group(source)
    except ValueError as error:
        return {'items': [], 'error': str(error)}
    return {'items': [read_entry(node, layers) for node in group.named_children if node.type == 'node']
            if group and layers else []}


def devicetree_value(field, value):
    if field in ('layers', 'key-positions'):
        return '<' + ' '.join(map(str, value)) + '>' if value else None
    if field == 'slow-release':
        return '' if value else None
    return f'<{value}>' if value != -1 else None


def insert_before_close(raw, node, entries, newline):
    close = next(child.start_byte for child in reversed(node.children) if child.type == '}')
    start = raw.rfind(b'\n', 0, close) + 1
    indent = raw[start:close]
    if indent.strip():
        indent = b''
        start = close
    lines = [indent + b'    ' + entry.encode() for entry in entries]
    prefix = newline if start == close and raw[start - 1:start] != b'\n' else b''
    return raw[:start] + prefix + newline.join(lines) + newline + raw[start:]


def save_combo(source, layers, spec, previous, remove=False):
    if not layers:
        raise ValueError('Combos need a visual keymap to select positions. Edit this file in Source.')
    group = combo_group(source)
    entries = {child_text(node, 'name'): node for node in group.named_children if node.type == 'node'} if group else {}
    if previous is not None and (not isinstance(previous, str) or previous not in entries):
        raise ValueError('This combo no longer exists.')
    raw = source.encode()
    newline = b'\r\n' if b'\r\n' in raw else b'\n'
    if previous is not None:
        node = entries[previous]
        old = read_entry(node, layers)
        if not old['editable']:
            raise ValueError('This combo uses source expressions. Edit it in Source.')
        if remove:
            start = raw.rfind(b'\n', 0, node.start_byte) + 1
            end = raw.find(b'\n', node.end_byte)
            if end != -1 and not raw[start:node.start_byte].strip() and not raw[node.end_byte:end].strip():
                return (raw[:start] + raw[end + 1:]).decode()
            return (raw[:node.start_byte] + raw[node.end_byte:]).decode()
    elif remove:
        raise ValueError('Choose a combo to remove.')

    values = combo_values(spec, layers)
    if issue := binding_problem(values['binding'], len(layers)):
        raise ValueError(issue)
    name = values['name']
    if name in entries and name != previous:
        raise ValueError('A combo already uses this name.')
    if previous is None or any(values[key] != old[key] for key in ('positions', 'layers')):
        scope = set(values['layers'] or range(len(layers)))
        for other_name, entry in entries.items():
            if other_name == previous:
                continue
            other = read_entry(entry, layers)
            if other['editable'] and other['positions'] == values['positions'] and scope.intersection(
                    other['layers'] or range(len(layers))):
                raise ValueError(f'Combo {other_name} already uses these keys on an overlapping layer.')
    if previous is None:
        entries = [f'{name} {{']
        for field, key in FIELDS.items():
            value = devicetree_value(field, values[key])
            if value is not None:
                entries.append(f'    {field}' + (f' = {value};' if value else ';'))
        entries.append('};')
        if group:
            return insert_before_close(raw, group, entries, newline).decode()
        block = ['/ {', '    combos {', '        compatible = "zmk,combos";',
                 *(f'        {line}' for line in entries), '    };', '};', '']
        return (raw + (b'' if raw.endswith(b'\n') else newline) + newline + newline.join(line.encode() for line in block)).decode()

    changes = []
    additions = []
    props = properties(node)
    for field, key in FIELDS.items():
        if values[key] == old[key]:
            continue
        value = devicetree_value(field, values[key])
        replacement = (f'{field} = {value};' if value else f'{field};').encode()
        if field in props:
            prop = props[field]
            if value is None:
                replacement = b''
            elif value and prop.child_by_field_name('value'):
                part = prop.child_by_field_name('value')
                changes.append((part.start_byte, part.end_byte, value.encode()))
                continue
            changes.append((prop.start_byte, prop.end_byte, replacement))
        elif value is not None:
            additions.append(replacement.decode())
    if name != previous:
        part = node.child_by_field_name('name')
        changes.append((part.start_byte, part.end_byte, name.encode()))
    if additions:
        raw = insert_before_close(raw, node, additions, newline)
    for start, end, replacement in sorted(changes, reverse=True):
        raw = raw[:start] + replacement + raw[end:]
    return raw.decode()
