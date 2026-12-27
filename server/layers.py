"""Edit layer nodes and keep the references in an inline keymap in sync."""
import json
import re

from combos import insert_before_close, properties
from behavior_schema import MACRO_CONTROLS
from custom_behaviors import child_text, devicetree_nodes
from keymap import BINDING, binding_parts, bindings, parse, tokens
from timing import definitions, refresh_timing

LAYER_ACTIONS = {'&mo': (0,), '&to': (0,), '&tog': (0,), '&sl': (0,), '&lt': (0,)}
NAME = re.compile(r'[a-zA-Z_][a-zA-Z_0-9-]{0,39}')
DECIMAL = re.compile(r'0|[1-9][0-9]*')
FORWARD = re.compile(r'&macro_param_([12])to([12])')


def apply_replacements(source, replacements):
    for start, end, value in sorted(replacements, reverse=True):
        source = source[:start] + value + source[end:]
    return source


def layer_actions(source):
    actions = LAYER_ACTIONS.copy()
    for label, props in definitions(source).items():
        children = tuple(re.findall(r'&[A-Za-z_]\w*', props.get('bindings', '')))
        if len(children) == 2:
            offsets = tuple(index for index, behavior in enumerate(children) if behavior in LAYER_ACTIONS)
            if offsets:
                actions[f'&{label}'] = offsets
    raw = source.encode()
    macros = []
    for node in devicetree_nodes(source):
        props = properties(node)
        compatible = child_text(props.get('compatible'), 'value')
        label = child_text(node, 'label')
        if not compatible.startswith('"zmk,behavior-macro') or not label or 'bindings' not in props:
            if compatible == '"zmk,behavior-toggle-layer"' and label:
                actions[f'&{label}'] = (0,)
            elif compatible == '"zmk,behavior-sticky-key"' and label and re.search(r'&mo\b', child_text(props.get('bindings'), 'value')):
                actions[f'&{label}'] = (0,)
            continue
        prop = props['bindings']
        text = prop.text.decode()
        start = text.index('=') + 1
        body = text[start:].removesuffix(';')
        try:
            spans = bindings(tokens(body))
        except ValueError:
            continue
        point = len(raw[:prop.start_byte].decode()) + start
        fields = [(body[a:b].split(maxsplit=1)[0], point + a) for a, b in spans]
        macros.append((f'&{label}', fields))
    forwarded = set()
    while True:
        changed = False
        for label, fields in macros:
            pending = []
            inferred = set(actions.get(label, ()))
            for ref, point in fields:
                forward = FORWARD.fullmatch(ref)
                if forward:
                    pending.append((int(forward[1]) - 1, int(forward[2]) - 1))
                else:
                    if ref not in MACRO_CONTROLS:
                        for caller, callee in pending:
                            if callee in actions.get(ref, ()):
                                inferred.add(caller)
                                forwarded.add((point, callee))
                        pending.clear()
            if inferred != set(actions.get(label, ())):
                actions[label] = tuple(sorted(inferred))
                changed = True
        if not changed:
            return actions, forwarded


def check_conditional_layer_bindings(source, bindings_to_check):
    actions, _ = layer_actions(source)
    for binding in bindings_to_check:
        parts = binding_parts(binding)
        if parts and any(offset + 1 < len(parts) and re.match(r'^-?[0-9]', parts[offset + 1])
                         for offset in actions.get(parts[0], ())):
            raise ValueError('Conditional layers can change layer numbers. Use a named layer or edit this binding in Source.')


def layer_references(source, mapping):
    replacements = []
    actions, forwarded = layer_actions(source)
    constants = {}
    ambiguous = set()
    used = {}
    items = tokens(source)
    for item in items:
        definition = re.match(r'#[ \t]*(define|undef)[ \t]+(\w+)\b', item[0]) if item.group('directive') else None
        directive = re.match(r'#[ \t]*define[ \t]+(\w+)[ \t]+(0|[1-9][0-9]*)(?=[ \t]*(?://|/\*|$))', item[0])
        if definition:
            name = definition[2]
            if name in constants or not directive:
                ambiguous.add(name)
            if directive:
                constants[name] = (int(directive[2]), item.start() + directive.start(2), item.start() + directive.end(2))
            if not directive and any(part[0] in actions for part in tokens(item[0][definition.end():])):
                raise ValueError('A preprocessor macro defines a layer binding. Change its references in Source.')

    def resolve(text, start, end, direct):
        if DECIMAL.fullmatch(text):
            old = int(text)
        elif text in constants and text not in ambiguous:
            old = constants[text][0]
        else:
            raise ValueError(f'Layer reference {text} cannot be resolved. Check Source before changing layer order.')
        if old not in mapping:
            raise ValueError(f'Layer reference {text} points outside the keymap.')
        new = mapping[old]
        if new is None and not direct:
            raise ValueError('This layer is used by a combo or conditional layer. Change that rule before deleting it.')
        if text in constants and new is not None:
            used.setdefault(text, set()).add((start, end))
        elif old != new:
            replacements.append((start, end, str(new if new is not None else 0)))
    for index, item in enumerate(items):
        offsets = actions.get(item[0], ())
        if not offsets or index + 1 == len(items) or items[index + 1][0] in ('{', ',', '>', '&macro_param_1to1'):
            continue
        for offset in offsets:
            if (item.start(), offset) in forwarded:
                continue
            if index + offset + 1 >= len(items):
                raise ValueError('A layer binding has no layer argument. Check Source.')
            arg = items[index + offset + 1]
            if arg[0] in ('>', ',', '&mo', '&tog') or arg[0].startswith('&'):
                # Definitions like bindings = <&mo>, <&kp> supply no argument here.
                continue
            resolve(arg[0], arg.start(), arg.end(), direct=True)
    raw = source.encode()
    for node in devicetree_nodes(source):
        for field, prop in properties(node).items():
            if field not in ('layers', 'if-layers', 'then-layer'):
                continue
            values = prop.children_by_field_name('value')
            if len(values) != 1:
                raise ValueError('A layer list is defined by an expression. Check Source.')
            value = values[0]
            parts = [part for part in value.named_children if part.type != 'comment']
            if value.type != 'integer_cells' or not parts:
                raise ValueError('A layer list is defined by an expression. Check Source.')
            for part in parts:
                text = part.text.decode()
                start = len(raw[:part.start_byte].decode())
                resolve(text, start, start + len(text), direct=False)
    for name, references in used.items():
        old, start, end = constants[name]
        if mapping[old] == old:
            continue
        others = [(item.start(), item.end()) for item in items if item[0] == name]
        indirect = any(re.search(r'\b' + re.escape(name) + r'\b', re.sub(r'//[^\r\n]*|/\*[\s\S]*?\*/', '', item[0]))
                       for item in items if item.group('directive') and not item.start() <= start < item.end())
        if indirect or any(span not in references for span in others):
            raise ValueError(f'{name} is also used outside a layer reference. Update it in Source before moving layers.')
        replacements.append((start, end, str(mapping[old])))
    return apply_replacements(source, set(replacements))


def leading_layer_comments(source, node):
    start = node['start']
    line = source.rfind('\n', 0, start) + 1
    if source[line:start].strip():
        return start
    pattern = re.compile(r'(?m)^[ \t]*(?://[^\r\n]*|/\*[\s\S]*?\*/)[ \t]*\r?\n')
    while line:
        match = next((comment for comment in reversed(list(pattern.finditer(source, 0, line))) if comment.end() == line), None)
        if match is None:
            break
        line = match.start()
    return line


def edit_layer(source, index, operation, value=None):
    close, layers = parse(source)
    if type(index) is not int or not 0 <= index < len(layers):
        raise ValueError('Choose a layer.')
    layer = layers[index]
    node = layer['node']
    if layer.get('conditional'):
        raise ValueError('This layer is conditional. Edit it in Source.')
    if operation == 'name':
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= 48 or not value.isprintable():
            raise ValueError('Enter a layer display name of 1 to 48 characters.')
        name = json.dumps(value.strip(), ensure_ascii=False)
        if any('display-name' in node[field] for field in ('conditionalProperties', 'conditionalValues')):
            raise ValueError('This layer has a conditional display name. Edit it in Source.')
        prop = node['properties'].get('display-name')
        if prop:
            return apply_replacements(source, [(prop[0].start(), prop[-1].end(), name)])
        return source[:node['open'] + 1] + f' display-name = {name};' + source[node['open'] + 1:]
    if operation == 'duplicate':
        names = {item['name'] for item in layers}
        base = layer['name'][:30] + '_copy'
        candidate, suffix = base, 2
        while candidate in names:
            candidate, suffix = f'{base}_{suffix}', suffix + 1
        # Only copy the node body. A Devicetree label on the original must stay unique.
        body = source[node['open']:node['end']]
        if re.search(r'\b\w+\s*:\s*[\w@-]+\s*\{', body):
            raise ValueError('This layer has a labeled child node. Duplicate it in Source.')
        duplicate = body
        display = node['properties'].get('display-name') or node['properties'].get('label')
        display_name = json.dumps(f'{layer["label"]} copy', ensure_ascii=False)
        if display and node['properties'].get('display-name'):
            duplicate = apply_replacements(duplicate, [(display[0].start() - node['open'],
                                                          display[-1].end() - node['open'], display_name)])
        else:
            duplicate = '{ display-name = ' + display_name + ';' + body[1:]
        newline = '\r\n' if '\r\n' in source else '\n'
        return source[:close] + newline + f'        {candidate} {duplicate}' + newline + source[close:]
    if operation in ('delete', 'move'):
        if any(entry.get('conditional') for entry in layers):
            raise ValueError('Conditional layers can change layer numbers. Reorder or delete layers in Source.')
        order = list(range(len(layers)))
        if operation == 'delete':
            if index == 0:
                raise ValueError('The base layer cannot be deleted.')
            del order[index]
        elif type(value) is not int or not 0 < value < len(layers) or index == 0:
            raise ValueError('Choose a destination layer.')
        else:
            order.insert(value, order.pop(index))
        mapping = {original: new for new, original in enumerate(order)}
        if operation == 'delete':
            mapping[index] = None
            # Keep a temporary slot so reference rewrites use the original layer numbering.
            updated = layer_references(source, mapping)
            _, refreshed = parse(updated)
            deleted = refreshed[index]['node']
            return refresh_timing(updated[:deleted['start']] + updated[deleted['end']:])
        source = layer_references(source, mapping)
        _, layers = parse(source)
        nodes = [item['node'] for item in layers]
        spans = [(leading_layer_comments(source, node), node['end']) for node in nodes]
        replacements = [(a, b, source[spans[original][0]:spans[original][1]]) for (a, b), original in zip(spans, order)]
        return refresh_timing(apply_replacements(source, replacements))
    if operation == 'fill':
        if layer.get('error'):
            raise ValueError('This layer’s key positions cannot be determined. Edit its bindings in Source.')
        pairs = {'transparent-to-none': ('&trans', '&none'), 'none-to-transparent': ('&none', '&trans'),
                 'empty-to-transparent': ('&kp', '&trans'), 'empty-to-none': ('&kp', '&none'),
                 'clear': (None, '&trans')}
        mode, binding = (value.get('mode'), value.get('binding')) if isinstance(value, dict) else (value, None)
        if mode in ('transparent-to-binding', 'none-to-binding'):
            if not isinstance(binding, str) or not BINDING.fullmatch(binding):
                raise ValueError('Enter one replacement ZMK binding.')
            old, new = ('&trans' if mode == 'transparent-to-binding' else '&none'), binding
        elif isinstance(mode, str) and mode in pairs:
            old, new = pairs[mode]
        else:
            raise ValueError('Choose a layer conversion.')
        if any(entry.get('conditional') for entry in layers):
            check_conditional_layer_bindings(source, [new])
        return refresh_timing(apply_replacements(source, [(a, b, new) for index, (a, b) in enumerate(layer['spans'])
                                                          if index not in layer['locked'] and (old is None or source[a:b] == old)]))
    raise ValueError('Choose a layer operation.')


def conditional_rules(source):
    return [node for node in devicetree_nodes(source)
            if child_text(properties(node).get('compatible'), 'value') == '"zmk,conditional-layers"']


def rule_entries(group):
    return [node for node in group.named_children if node.type == 'node'] if group else []


def conditional_model(source):
    groups = conditional_rules(source)
    result = []
    for node in (node for group in groups for node in rule_entries(group)):
        props = properties(node)
        entry = {'name': child_text(node, 'name'), 'editable': len(groups) == 1}
        for field, key in [('if-layers', 'inputs'), ('then-layer', 'target')]:
            raw = child_text(props.get(field), 'value')
            if not re.fullmatch(r'<\s*\d+(?:\s+\d+)*\s*>', raw):
                entry['editable'] = False
                continue
            values = [int(part) for part in raw[1:-1].split()]
            entry[key] = values if field == 'if-layers' else values[0]
            if field == 'then-layer' and len(values) != 1:
                entry['editable'] = False
        result.append(entry)
    return result


def save_conditional(source, count, spec, previous=None, remove=False):
    groups = conditional_rules(source)
    if len(groups) > 1:
        raise ValueError('Multiple conditional layer groups can be edited in Source.')
    group = groups[0] if groups else None
    nodes = {child_text(node, 'name'): node for node in rule_entries(group)}
    if previous is not None and (not isinstance(previous, str) or previous not in nodes):
        raise ValueError('The conditional layer is unavailable.')
    raw = source.encode()
    newline = b'\r\n' if b'\r\n' in raw else b'\n'
    node = nodes.get(previous)
    if node is not None:
        old = next(item for item in conditional_model(source) if item['name'] == previous)
        if not old['editable']:
            raise ValueError('Edit this conditional layer in Source.')
        if remove:
            return (raw[:node.start_byte] + raw[node.end_byte:]).decode()
    if not isinstance(spec, dict):
        raise ValueError('Enter conditional layer settings.')
    name, inputs, target = (spec.get(key) for key in ('name', 'inputs', 'target'))
    if not isinstance(name, str) or not NAME.fullmatch(name) or (name in nodes and name != previous):
        raise ValueError('Choose a unique conditional layer name.')
    if type(target) is not int or not 0 < target < count or not isinstance(inputs, list) or not inputs or any(
            type(value) is not int or not 0 <= value < count or value == target for value in inputs):
        raise ValueError('Choose a target distinct from its input layers.')
    dependencies = {}
    for item in conditional_model(source):
        if item['editable'] and item['name'] != previous:
            dependencies.setdefault(item['target'], set()).update(item['inputs'])
    search = list(inputs)
    visited = set()
    while search:
        candidate = search.pop()
        if candidate == target:
            raise ValueError('This conditional layer would depend on itself.')
        if candidate not in visited:
            visited.add(candidate)
            search.extend(dependencies.get(candidate, ()))
    fields = {'if-layers': '<' + ' '.join(map(str, sorted(set(inputs)))) + '>', 'then-layer': f'<{target}>'}
    if node is not None:
        replacements = []
        for field, value in fields.items():
            part = properties(node)[field].child_by_field_name('value')
            replacements.append((part.start_byte, part.end_byte, value.encode()))
        part = node.child_by_field_name('name')
        return apply_replacements(raw, [*replacements, (part.start_byte, part.end_byte, name.encode())]).decode()
    lines = [f'{name} {{', *(f'    {field} = {value};' for field, value in fields.items()), '};']
    if group:
        return insert_before_close(raw, group, lines, newline).decode()
    lines = ['/ {', '    conditional_layers {', '        compatible = "zmk,conditional-layers";',
             *(f'        {line}' for line in lines), '    };', '};', '']
    return (raw + newline + newline.join(line.encode() for line in lines)).decode()


def save_sensors(source, index, bindings):
    _, layers = parse(source)
    if type(index) is not int or not 0 <= index < len(layers):
        raise ValueError('Choose a layer.')
    if not isinstance(bindings, list) or len(bindings) > 32 or any(
            not isinstance(binding, str) or not BINDING.fullmatch(binding) for binding in bindings):
        raise ValueError('Enter one ZMK sensor binding for each encoder.')
    node = layers[index]['node']
    if node['branch'] or any('sensor-bindings' in node[field] for field in ('conditionalProperties', 'conditionalValues')):
        raise ValueError('This layer has conditional encoder bindings. Edit them in Source.')
    if any(layer.get('conditional') for layer in layers):
        check_conditional_layer_bindings(source, bindings)
    prop = node['properties'].get('sensor-bindings')
    if prop:
        if not describe_sensors(source, index):
            raise ValueError('This layer uses sensor expressions. Edit its bindings in Source.')
        if bindings:
            return apply_replacements(source, [(prop[0].start(), prop[-1].end(), '<' + ' '.join(bindings) + '>')])
        name = source.rfind('sensor-bindings', node['open'], prop[0].start())
        semicolon = source.index(';', prop[-1].end(), node['close'])
        return source[:name] + source[semicolon + 1:]
    if not bindings:
        return source
    offset = node['open'] + 1
    return source[:offset] + ' sensor-bindings = <' + ' '.join(bindings) + '>;' + source[offset:]


def describe_sensors(source, index):
    _, layers = parse(source)
    node = layers[index]['node']
    if node['branch'] or any('sensor-bindings' in node[field] for field in ('conditionalProperties', 'conditionalValues')):
        return None
    items = node['properties'].get('sensor-bindings')
    if not items:
        return []
    try:
        return [' '.join(source[a:b].split()) for a, b in bindings(items)]
    except ValueError:
        return None
