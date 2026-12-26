"""Persist Hold-Tap defaults and key overrides as ordinary ZMK Devicetree."""
import json
import re
from collections import Counter

from custom_behaviors import FLAVORS, child_text, devicetree_nodes, number
from keymap import describe, layer_spans, tokens

FIELDS = {
    'tapping-term-ms': ('Tapping term', 1),
    'quick-tap-ms': ('Quick tap', -1),
    'require-prior-idle-ms': ('Prior idle', -1),
}
STOCK = {'mt': ('hold-preferred', 'kp'), 'lt': ('tap-preferred', 'mo')}
LABEL = re.compile(r'[A-Za-z_][A-Za-z0-9_]*', re.ASCII)
VARIANT = re.compile(r'zmk_vial_key_timing_[0-9]+', re.ASCII)
VARIANT_NAME = re.compile(r'\bzmk[-_]vial[-_]key[-_]timing[-_][0-9]+\b', re.ASCII)
SECTION = re.compile(
    r'(?m)^// ZMK Keymap Builder timing (\{[^\r\n]*\})\r?\n'
    r'[\s\S]*?^// End ZMK Keymap Builder timing(?:\r?\n|$)'
)


def timing_values(values):
    if not isinstance(values, dict) or set(values) - (FIELDS.keys() | {'flavor', 'retro-tap'}):
        raise ValueError('Enter valid Hold-Tap properties.')
    result = {}
    for key, value in values.items():
        if key == 'flavor':
            if value not in FLAVORS:
                raise ValueError('Choose a valid Hold-Tap interrupt style.')
        elif key == 'retro-tap':
            if type(value) is not bool:
                raise ValueError('Choose whether to enable retro tap.')
        else:
            name, minimum = FIELDS[key]
            number(value, name, minimum, 60000)
        result[key] = value
    return result


def read_timing(source):
    section = SECTION.search(source)
    if not section:
        return source, {}, {}
    try:
        data = json.loads(section[1])
        defaults = timing_values(data['defaults'])
        entries = data['keys']
        if not isinstance(entries, dict):
            raise ValueError()
        overrides = {}
        for label, entry in entries.items():
            if not VARIANT.fullmatch(label) or not LABEL.fullmatch(entry['base']) or VARIANT.fullmatch(entry['base']):
                raise ValueError()
            overrides[label] = {'base': entry['base'], 'values': timing_values(entry['values'])}
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError('The timing metadata is invalid. Repair it in Source.') from error
    return source[:section.start()] + source[section.end():], defaults, overrides


def definitions(source):
    """Collect inline definitions, including local Devicetree reference overrides."""
    result = {}
    if re.search(r'^\s*#\s*include\s*[<"]behaviors\.dtsi[>"]', source, re.M):
        for label, (flavor, hold) in STOCK.items():
            result[label] = {'compatible': 'compatible = "zmk,behavior-hold-tap";',
                             '#binding-cells': '#binding-cells = <2>;',
                             'bindings': f'bindings = <&{hold}>, <&kp>;',
                             'tapping-term-ms': 'tapping-term-ms = <200>;',
                             'flavor': f'flavor = "{flavor}";'}
    for node in devicetree_nodes(source):
        label = child_text(node, 'label')
        name = child_text(node, 'name')
        props = {child_text(prop, 'name'): prop.text.decode('utf-8') for prop in node.named_children
                 if prop.type == 'property'}
        if LABEL.fullmatch(label) and re.fullmatch(r'compatible\s*=\s*"zmk,behavior-hold-tap"\s*;',
                                                  props.get('compatible', '')):
            result[label] = props
        elif name.startswith('&') and name[1:] in result:
            target = result[name[1:]]
            target.update(props)
            for prop in node.named_children:
                if prop.type == 'delete_property':
                    target.pop(child_text(prop, 'name'), None)
    return result


def property_lines(values):
    lines = {}
    for key, value in values.items():
        if key == 'retro-tap':
            lines[key] = 'retro-tap;' if value else '/delete-property/ retro-tap;'
        elif key == 'flavor':
            lines[key] = f'flavor = "{value}";'
        else:
            cell = f'({value})' if value < 0 else value
            lines[key] = f'{key} = <{cell}>;'
    return lines


def timing_model(source):
    try:
        bare, defaults, overrides = read_timing(source)
    except ValueError as error:
        return {'error': str(error)}
    supported = {}
    for label, properties in definitions(bare).items():
        known = {'flavor': 'hold-preferred', 'quick-tap-ms': -1, 'require-prior-idle-ms': -1,
                 'retro-tap': 'retro-tap' in properties}
        for field in FIELDS:
            line = properties.get(field, properties.get(field.replace('-', '_')))
            if line is not None:
                literal = re.fullmatch(r'[^=]+=\s*<\s*(?:\(\s*(-?[0-9]+)\s*\)|(-?[0-9]+))\s*>\s*;', line)
                if literal:
                    known[field] = int(literal[1] or literal[2])
                else:
                    known.pop(field, None)
        flavor = re.fullmatch(r'flavor\s*=\s*"([a-z-]+)"\s*;', properties.get('flavor', ''))
        if flavor:
            known['flavor'] = flavor[1]
        elif 'flavor' in properties:
            known.pop('flavor')
        supported[label] = known
    return {'defaults': defaults, 'keys': overrides, 'supported': supported}


def render_timing(source, defaults, overrides, behaviors):
    # Keep referenced variants, including bindings written by hand outside layers.
    references = set(re.findall(r'&([A-Za-z_][A-Za-z0-9_]*)', source))
    overrides = {label: entry for label, entry in overrides.items() if label in references}
    if not defaults and not overrides:
        return source
    if any(entry['base'] not in behaviors for entry in overrides.values()):
        raise ValueError('A key timing override refers to a missing Hold-Tap behavior. Check Source.')
    data = json.dumps({'defaults': defaults, 'keys': overrides}, separators=(',', ':'), sort_keys=True)
    lines = [f'// ZMK Keymap Builder timing {data}']
    default_lines = property_lines(defaults)
    if default_lines:
        for label in behaviors:
            lines.append(f'&{label} {{')
            for field, line in default_lines.items():
                legacy = field.replace('-', '_')
                if field in ('tapping-term-ms', 'quick-tap-ms') and legacy in behaviors[label]:
                    lines.append(f'    /delete-property/ {legacy};')
                lines.append(f'    {line}')
            lines.append('};')
    if overrides:
        lines += ['/ {', '    behaviors {']
        for label, entry in overrides.items():
            props = {**behaviors[entry['base']], **default_lines, **property_lines(entry['values'])}
            for canonical, legacy in (('tapping-term-ms', 'tapping_term_ms'), ('quick-tap-ms', 'quick_tap_ms')):
                if canonical in default_lines or canonical in entry['values']:
                    props.pop(legacy, None)
            props.pop('display-name', None)
            lines += [f'        {label}: {label.replace("_", "-")} {{',
                      *(f'            {line}' for line in props.values() if not line.startswith('/delete-property/')),
                      '        };']
        lines += ['    };', '};']
    lines += ['// End ZMK Keymap Builder timing', '']
    newline = '\r\n' if '\r\n' in source else '\n'
    return source + ('' if not source or source.endswith('\n') else newline) + newline.join(lines)


def save_timing(source, values, layer=None, key=None):
    if layer is not None:
        return save_key_timings(source, layer, [key], values)
    values = timing_values(values)
    bare, _, overrides = read_timing(source)
    if not describe(bare)['layers']:
        raise ValueError('Timing defaults require an inline keymap. Use Source for this file.')
    return render_timing(bare, values, overrides, definitions(bare))


def save_key_timings(source, layer, keys, values, *, merge=False):
    values = timing_values(values)
    bare, defaults, overrides = read_timing(source)
    behaviors = definitions(bare)
    spans = layer_spans(bare, layer, keys)
    references = Counter(re.findall(r'&([A-Za-z_][A-Za-z0-9_-]*)', bare))
    taken = {name.replace('-', '_') for name in VARIANT_NAME.findall(bare)} | overrides.keys()
    edits = []
    index = 1
    for start, end in spans:
        parts = tokens(bare[start:end])
        head = parts[0][0]
        previous = head.removeprefix('&')
        entry = overrides.get(previous, {})
        base = entry.get('base', previous)
        if not head.startswith('&') or base not in behaviors or len(parts) < 2:
            raise ValueError('Choose a key with a supported Hold-Tap behavior.')
        old = entry.get('values', {})
        settings = {**old, **values} if merge else values
        if settings == old:
            continue
        label = base
        if settings:
            if entry and references[previous] == 1:
                label = previous
            else:
                while f'zmk_vial_key_timing_{index}' in taken:
                    index += 1
                label = f'zmk_vial_key_timing_{index}'
                taken.add(label)
                index += 1
            overrides[label] = {'base': base, 'values': settings}
        if label != previous:
            edits.append((start, head, f'&{label}'))
    for start, head, replacement in sorted(edits, reverse=True):
        bare = bare[:start] + replacement + bare[start + len(head):]
    return render_timing(bare, defaults, overrides, behaviors)


def refresh_timing(source):
    bare, defaults, overrides = read_timing(source)
    return render_timing(bare, defaults, overrides, definitions(bare)) if defaults or overrides else source


def preserve_key_timing(source, old, new):
    _, _, overrides = read_timing(source)
    return binding_with_timing(overrides, old, new)


def binding_with_timing(overrides, old, new):
    label = old.split(' ', 1)[0].removeprefix('&')
    entry = overrides.get(label)
    parts = new.split(maxsplit=1)
    if entry and len(parts) == 2 and parts[0] == f'&{entry["base"]}':
        return f'&{label} {parts[1]}'
    return new
