"""Create and edit native behavior definitions without rewriting peer nodes."""
import json
import re

from behavior_schema import BOOL_FIELDS, BUILTINS, MACRO_CONTROLS, RESERVED_LABELS, SCHEMAS
from combos import insert_before_close, properties
from custom_behaviors import child_text, devicetree_nodes
from keymap import binding_parts, bindings, tokens
from layers import apply_replacements

LABEL = re.compile(r'[A-Za-z_]\w{0,62}', re.ASCII)
CELL = re.compile(r'[-A-Za-z_0-9&(),+|~*\s/<>]+', re.ASCII)
STRINGS = {'flavor': {'hold-preferred', 'balanced', 'tap-preferred', 'tap-unless-interrupted'},
           'toggle-mode': {'off', 'on', 'flip'}}
REQUIRED = {'hold-tap': ('bindings', 'tapping-term-ms'), 'tap-dance': ('bindings',),
            'mod-morph': ('bindings', 'mods'), 'sticky-key': ('bindings', 'release-after-ms'),
            'sensor-rotate': ('bindings',), 'sensor-rotate-var': ('bindings',), 'key-repeat': ('usage-pages',),
            'input-two-axis': ('x-input-code', 'y-input-code', 'time-to-max-speed-ms'), 'send-string': ('text',)}
MACRO_REQUIRED = ('bindings',)
FORWARD = re.compile(r'&macro_param_([12])to([12])')


def kind_of(node):
    compatible = child_text(properties(node).get('compatible'), 'value')
    return compatible.removeprefix('"zmk,behavior-').removesuffix('"') if compatible.startswith('"zmk,behavior-') else ''


def catalog_model(source):
    items = []
    overrides = {}
    for node in devicetree_nodes(source):
        label = child_text(node, 'label')
        kind = kind_of(node)
        if label and kind in SCHEMAS and not label.startswith('zmk_vial_key_timing_'):
            props = properties(node)
            display = child_text(props.get('display-name'), 'value')
            try:
                name = json.loads(display) if display else label
            except ValueError:
                name = label
            fields = {key: prop_value(props[key]) for key in SCHEMAS[kind][2] if key in props}
            items.append({'id': label, 'name': name, 'kind': kind, 'fields': fields,
                          'uses': len(re.findall(r'&' + re.escape(label) + r'\b', source))})
        reference = child_text(node, 'name')
        if reference.startswith('&') and reference[1:] in BUILTINS:
            target = reference[1:]
            overrides.setdefault(target, {}).update({field: prop_value(prop) for field, prop in properties(node).items()
                                                     if field in SCHEMAS[BUILTINS[target]][2]})
    return {'entries': items, 'overrides': overrides, 'schemas': SCHEMAS, 'builtins': BUILTINS, 'booleans': BOOL_FIELDS}


def prop_value(prop):
    if prop is None:
        return None
    value = prop.text.decode().removesuffix(';')
    if '=' not in value:
        return True
    name, raw = (part.strip() for part in value.split('=', 1))
    if name == 'text':
        try:
            return json.loads(raw)
        except ValueError:
            pass
    return raw


def full_property(field, value):
    if field in BOOL_FIELDS:
        if value is True:
            return f'{field};'
        raise ValueError(f'Choose whether to enable {field}.')
    if not isinstance(value, str) or not value or len(value) > 4096:
        raise ValueError(f'Enter a valid value for {field}.')
    if field == 'text':
        if any(ord(char) < 32 and char not in '\r\n\t' for char in value):
            raise ValueError('Send String text includes an unsupported control character.')
        value = json.dumps(value, ensure_ascii=False)
    elif field in STRINGS:
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        if value not in STRINGS[field]:
            raise ValueError(f'Choose a valid {field}.')
        value = json.dumps(value)
    else:
        if not CELL.fullmatch(value) or '/*' in value or '//' in value:
            raise ValueError(f'Enter Devicetree cells for {field}.')
        if not value.startswith('<'):
            value = f'<{value}>'
    return f'{field} = {value};'


def check_actions(kind, count, line):
    value = line.split('=', 1)[1].strip().removesuffix(';')
    steps = [binding_parts(value[a:b]) for a, b in bindings(tokens(value))]
    maximum = {'hold-tap': 2, 'mod-morph': 2, 'sticky-key': 1, 'sensor-rotate': 2, 'sensor-rotate-var': 2}.get(kind)
    if maximum and len(steps) != maximum:
        raise ValueError(f'This behavior requires {maximum} result bindings.')
    if kind == 'hold-tap' and any(len(parts) != 1 for parts in steps):
        raise ValueError('Hold-Tap requires two behavior references without arguments, such as <&kp>, <&kp>.')
    if not kind.startswith('macro'):
        return
    pending = set()
    results = 0
    for items in steps:
        ref = items[0]
        forwarding = FORWARD.fullmatch(ref)
        if forwarding:
            source, target = map(int, forwarding.groups())
            if source > count or target in pending:
                raise ValueError('A macro parameter is unavailable or assigned twice to the same action parameter.')
            pending.add(target)
        elif ref not in MACRO_CONTROLS:
            if any(target >= len(items) for target in pending):
                raise ValueError('A macro parameter needs a placeholder in the following action.')
            pending.clear()
            results += 1
    if pending or not results:
        raise ValueError('A macro needs an action after its parameter forwarding controls.')


def block(source, group, node_label, body):
    lines = ['/ {', f'    {group} {{', f'        {node_label} {{',
             *(f'            {prop}' for prop in body), '        };', '    };', '};', '']
    newline = '\r\n' if '\r\n' in source else '\n'
    return source + ('' if source.endswith('\n') else newline) + newline + newline.join(lines)


def edit_catalog(source, operation, spec):
    if not isinstance(spec, dict):
        raise ValueError('Enter behavior settings.')
    label = spec.get('id')
    if not isinstance(label, str) or not LABEL.fullmatch(label):
        raise ValueError('Use a Devicetree label with letters, underscores, and digits.')
    nodes = list(devicetree_nodes(source))
    node = next((candidate for candidate in nodes if child_text(candidate, 'label') == label), None)
    raw = source.encode()
    if operation not in ('remove', 'create', 'update', 'override'):
        raise ValueError('Choose a behavior operation.')
    if operation == 'remove':
        if node is None or kind_of(node) not in SCHEMAS:
            raise ValueError('Choose a custom behavior to delete.')
        restores_builtin = label in RESERVED_LABELS and re.search(
            r'^\s*#\s*include\s*[<"]behaviors\.dtsi[>"]', source, re.M
        ) and sum(child_text(candidate, 'label') == label for candidate in nodes) == 1
        if not restores_builtin and re.search(r'&' + re.escape(label) + r'\b', source):
            raise ValueError('This behavior is still referenced. Remove its bindings before deleting it.')
        return (raw[:node.start_byte] + raw[node.end_byte:]).decode()
    builtin = operation == 'override'
    kind = BUILTINS.get(label) if builtin else spec.get('kind')
    if not isinstance(kind, str) or kind not in SCHEMAS:
        raise ValueError('Choose a behavior type.')
    title, cells, fields = SCHEMAS[kind]
    values = spec.get('fields')
    if not isinstance(values, dict) or set(values) - set(fields) or (builtin and 'bindings' in values):
        raise ValueError('Choose properties for this behavior type.')
    if builtin:
        node = next((candidate for candidate in nodes if child_text(candidate, 'name') == '&' + label), None)
    previous = properties(node) if node is not None else {}
    requested = values.copy()
    values = {field: previous[field].text.decode() if value == prop_value(previous.get(field)) else full_property(field, value)
              for field, value in values.items() if value not in ('', False, None)}
    if builtin:
        if node is None:
            newline = '\r\n' if '\r\n' in source else '\n'
            return source + newline + newline.join([f'&{label} {{', *(f'    {line}' for line in values.values()), '};', ''])
        existing = {key: prop for key, prop in properties(node).items() if key in fields and key != 'bindings'}
    else:
        name = spec.get('name')
        if not isinstance(name, str) or not name.isprintable() or not 1 <= len(name) <= 48:
            raise ValueError('Enter a behavior display name of 1 to 48 characters.')
        required = MACRO_REQUIRED if kind.startswith('macro') else REQUIRED.get(kind, ())
        if any(field not in values for field in required):
            raise ValueError(f'{title} needs {", ".join(required)}.')
        if 'bindings' in values and (operation == 'create' or node is None or
                                     requested['bindings'] != prop_value(previous.get('bindings'))):
            check_actions(kind, cells, values['bindings'])
        values['display-name'] = f'display-name = {json.dumps(name, ensure_ascii=False)};'
        if operation == 'create':
            if label in RESERVED_LABELS:
                raise ValueError('That label is reserved by ZMK. Choose a different label.')
            if node is not None:
                raise ValueError('That behavior label already exists.')
            cell_name = '#sensor-binding-cells' if kind.startswith('sensor-rotate') else '#binding-cells'
            body = [f'compatible = "zmk,behavior-{kind}";', f'{cell_name} = <{cells}>;', *values.values()]
            return block(source, 'macros' if kind.startswith('macro') else 'behaviors',
                         f'{label}: {label.replace("_", "-")}', body)
        if node is None or kind_of(node) != kind:
            raise ValueError('Choose an existing behavior of this type.')
        existing = {key: prop for key, prop in properties(node).items() if key in (*fields, 'display-name')}
    replacements = []
    for key, prop in existing.items():
        value = values.pop(key, '')
        original = prop.text.decode()
        if key in requested and requested[key] == prop_value(prop):
            continue
        if value != original:
            replacements.append((prop.start_byte, prop.end_byte, value.encode()))
    if values:
        raw = insert_before_close(raw, node, list(values.values()), b'\r\n' if b'\r\n' in raw else b'\n')
    return apply_replacements(raw, replacements).decode()
