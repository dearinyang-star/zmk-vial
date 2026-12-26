"""Generate and bind ZMK behaviors using the project's own Devicetree source."""
import json
import re
import unicodedata

from tree_sitter import Parser

from behavior_schema import SCHEMAS
from keymap import BINDING, bindings, tokens
from source_syntax import LANGUAGE

KEYCODE = re.compile(r'(?:(?:LS|RS|LC|RC|LA|RA|LG|RG)\(){0,8}[A-Z][A-Z_0-9]*\){0,8}', re.ASCII)
FLAVORS = ('hold-preferred', 'balanced', 'tap-preferred', 'tap-unless-interrupted')
MACRO_MODES = ('tap', 'press', 'release')
AUTOSHIFT_NODE = 'zmk-vial-auto-shift-'


def devicetree_nodes(source):
    root = Parser(LANGUAGE).parse(source.encode('utf-8')).root_node
    seen = [root]
    while seen:
        node = seen.pop()
        if node.type == 'node':
            yield node
        seen.extend(reversed(node.named_children))


def child_text(node, field):
    child = node.child_by_field_name(field) if node is not None else None
    return child.text.decode('utf-8') if child else ''


def custom_behaviors(source):
    actions = []
    for node in devicetree_nodes(source):
        identifier = child_text(node, 'label')
        if not identifier:
            continue
        props = {child_text(prop, 'name'): child_text(prop, 'value') for prop in node.named_children
                 if prop.type == 'property' and prop.child_by_field_name('value')}
        compatible = props.get('compatible')
        cells = props.get('#binding-cells', '')
        binding = props.get('bindings', '')
        if compatible == '"zmk,behavior-macro"' and re.fullmatch(r'<\s*0\s*>', cells):
            action = {'kind': 'macro'}
        elif compatible == '"zmk,behavior-hold-tap"' and re.fullmatch(r'<\s*2\s*>', cells):
            binding_property = next(prop for prop in node.named_children
                                    if prop.type == 'property' and child_text(prop, 'name') == 'bindings') if binding else None
            if binding_property is None:
                continue
            cells = [cell for part in binding_property.children_by_field_name('value')
                     if part.is_named for cell in part.named_children if cell.type != 'comment']
            if len(cells) != 2 or any(cell.type != 'reference' for cell in cells):
                continue
            hold, tap = (child_text(cell, 'label') for cell in cells)
            if hold not in ('kp', 'mo') or tap not in ('kp', 'tog'):
                action = {'kind': 'generic', 'typeName': 'Hold-Tap', 'parameters': 2}
            elif hold == tap == 'kp' and child_text(node, 'name').startswith(AUTOSHIFT_NODE):
                action = {'kind': 'auto-shift'}
            else:
                action = {'kind': 'hold-tap', 'hold': hold, 'tap': tap}
        else:
            kind = (compatible or '').removeprefix('"zmk,behavior-').removesuffix('"')
            match = re.fullmatch(r'<\s*([012])\s*>', cells)
            if kind not in SCHEMAS or not match or kind.startswith('sensor-rotate'):
                continue
            action = {'kind': 'generic', 'typeName': SCHEMAS[kind][0], 'parameters': int(match[1])}
        try:
            name = json.loads(props.get('display-name', 'null'))
        except ValueError:
            name = None
        actions.append({'id': identifier, 'name': name if isinstance(name, str) and name else identifier, **action})
    return actions


def keycode(value):
    if not isinstance(value, str):
        raise ValueError('Choose a ZMK keycode.')
    value = value.strip().upper()
    if not KEYCODE.fullmatch(value) or value.count('(') != value.count(')'):
        raise ValueError('Enter one ZMK keycode, for example A, SPACE, N1, or LC(C).')
    return value


def number(value, field, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f'{field} must be a whole number from {minimum} to {maximum}.')
    return value


def macro_bindings(steps):
    if not isinstance(steps, list) or not 1 <= len(steps) <= 24:
        raise ValueError('Add between 1 and 24 macro actions.')
    bindings = []
    held = set()
    mode = 'tap'
    for step in steps:
        if not isinstance(step, dict) or step.get('mode') not in MACRO_MODES:
            raise ValueError('Choose tap, press or release for each macro action.')
        code = keycode(step.get('key'))
        action = step['mode']
        if action == 'release':
            if code not in held:
                raise ValueError(f'Add a press for {code} before its release.')
            held.remove(code)
        elif code in held:
            raise ValueError(f'Release {code} before using it again.')
        elif action == 'press':
            held.add(code)
        if action != mode:
            bindings.append(f'&macro_{action}')
            mode = action
        bindings.append(f'&kp {code}')
    if held:
        raise ValueError('Add a release for each key pressed by the macro.')
    return ' '.join(bindings)


def add_custom_behavior(source, spec):
    if not isinstance(spec, dict) or spec.get('kind') not in ('macro', 'hold-tap', 'auto-shift'):
        raise ValueError('Choose a custom behavior type.')
    name = spec.get('name')
    if not isinstance(name, str) or not (1 <= len(name.strip()) <= 48) or not name.isprintable():
        raise ValueError('Enter a name of 1 to 48 characters.')
    name = name.strip()
    kind = spec['kind']
    if any(item['name'].casefold() == name.casefold() for item in custom_behaviors(source)):
        raise ValueError('A custom behavior already uses this name.')

    ascii_name = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()
    base = 'zmk_vial_' + (re.sub(r'[^a-z0-9]+', '_', ascii_name).strip('_')[:32] or 'action')
    labels = {child_text(node, 'label') for node in devicetree_nodes(source)}
    identifier = base
    suffix = 2
    while identifier in labels:
        identifier = f'{base}_{suffix}'
        suffix += 1

    group = 'macros' if kind == 'macro' else 'behaviors'
    nodename = identifier.replace('_', '-')
    properties = [f'display-name = {json.dumps(name, ensure_ascii=False)};']
    if kind == 'macro':
        wait = number(spec.get('waitMs'), 'Delay between actions', 0, 1000)
        tap = number(spec.get('tapMs'), 'Tap duration', 0, 1000)
        properties.extend(['compatible = "zmk,behavior-macro";', '#binding-cells = <0>;',
                           f'wait-ms = <{wait}>;', f'tap-ms = <{tap}>;',
                           f'bindings = <{macro_bindings(spec.get("steps"))}>;'])
    else:
        term = number(spec.get('term'), 'Hold threshold', 1, 1000)
        hold, tap, flavor = spec.get('hold'), spec.get('tap'), spec.get('flavor')
        if kind == 'auto-shift':
            hold = tap = 'kp'
            flavor = 'tap-preferred'
            nodename = AUTOSHIFT_NODE + nodename.removeprefix('zmk-vial-')
        if hold not in ('kp', 'mo') or tap not in ('kp', 'tog') or flavor not in FLAVORS:
            raise ValueError('Choose a valid hold action, tap action, and interrupt style.')
        properties.extend(['compatible = "zmk,behavior-hold-tap";', '#binding-cells = <2>;',
                           f'tapping-term-ms = <{term}>;', f'flavor = "{flavor}";',
                           f'bindings = <&{hold}>, <&{tap}>;'])
    lines = ['', '/ {', f'    {group} {{', f'        {identifier}: {nodename} {{',
             *(f'            {line}' for line in properties), '        };', '    };', '};', '']
    newline = '\r\n' if '\r\n' in source else '\n'
    return source + ('' if source.endswith('\n') else newline) + newline.join(lines), identifier


def custom_binding(source, identifier, values, layer_count):
    action = next((item for item in custom_behaviors(source) if item['id'] == identifier), None)
    if action is None:
        raise ValueError('This custom behavior is unavailable in the current keymap.')
    return build_custom_binding(action, values, layer_count)


def build_custom_binding(action, values, layer_count):
    identifier = action['id']
    kind = action['kind']
    if kind == 'macro':
        return f'&{identifier}'
    if not isinstance(values, dict):
        raise ValueError('Enter the custom behavior options.')

    if kind == 'generic':
        parameters = [values.get(f'param{index}', '') for index in range(action['parameters'])]
        if any(not isinstance(parameter, str) or not parameter.strip() for parameter in parameters):
            raise ValueError('Enter each behavior parameter.')
        parameters = [parameter.strip() for parameter in parameters]
        if any(not BINDING.fullmatch(f'&kp {parameter}') or len(bindings(tokens(f'<&kp {parameter}>'))) != 1
               or any(char.isspace() for char in parameter) for parameter in parameters):
            raise ValueError('Enter one ZMK cell per parameter.')
        return ' '.join([f'&{identifier}', *parameters])

    if kind == 'auto-shift':
        base = keycode(values.get('key'))
        return f'&{identifier} LS({base}) {base}'

    hold, tap = (keycode(values.get(slot)) if action[slot] == 'kp'
                 else number(values.get(slot), 'Layer', 0, layer_count - 1) for slot in ('hold', 'tap'))
    return f'&{identifier} {hold} {tap}'


def tap_keycode(binding, actions):
    reference, *args = binding.split() or ['']
    if reference == '&kp' and len(args) == 1:
        return args[0]
    action = actions.get(reference.removeprefix('&'), {})
    if len(args) == 2 and (reference in ('&mt', '&lt') or action.get('kind') == 'auto-shift' or
                           (action.get('kind') == 'hold-tap' and action.get('tap') == 'kp')):
        return args[1]
    return None
