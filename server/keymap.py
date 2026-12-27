"""Locate editable Devicetree bindings without reformatting the source."""
from bisect import bisect_left, bisect_right
import re

TOKEN = re.compile(
    r'(?P<trivia>\s+|//[^\n]*|/\*[\s\S]*?\*/)'
    r'|(?P<directive>#[ \t]*(?:include|define|undef|if\w*|elif|else|endif|pragma)\b'
    r'(?:[^\r\n\\]|\\[^\r\n]|\\\r?\n)*(?:\\)?)'
    r'|"(?:\\.|[^"\\])*"|&[\w-]+|[\w,#@.+/?-]+|[^\s]', re.M
)
BINDING = re.compile(r'&[A-Za-z_][\w-]*(?:[ \t]+[\w()+,.-]+)*', re.ASCII)
ARG_LIMITS = {'&kp': 1, '&mt': 2, '&lt': 2, '&sk': 1, '&kt': 1, '&mo': 1, '&tog': 1,
              '&to': 1, '&sl': 1, '&trans': 0, '&none': 0, '&key_repeat': 0, '&caps_word': 0,
              '&inc_dec_kp': 2, '&bt': 2, '&bl': 2, '&rgb_ug': 2, '&mmv': 1, '&msc': 1, '&mkp': 1,
              '&out': 1, '&ext_power': 1}
LAYER_ARGUMENT = {'&mo', '&to', '&tog', '&sl', '&lt'}
COMMAND_BEHAVIORS = {'&bt', '&bl', '&rgb_ug'}
CONDITION = re.compile(r'#[ \t]*(if\w*|elif|else|endif)\b')


def tokens(source):
    return [match for match in TOKEN.finditer(source) if not match.group('trivia')]


def binding_macros(items):
    definitions = {}
    unstable = set()
    conditional_depth = 0
    for item in items:
        if item.group('directive'):
            directive = re.sub(r'\\\r?\n', ' ', item[0])
            if condition := CONDITION.match(directive):
                conditional_depth += condition[1].startswith('if') - (condition[1] == 'endif')
            removed = re.match(r'#[ \t]*undef\s+(\w+)', directive)
            if removed:
                unstable.add(removed[1])
            match = re.match(r'#[ \t]*define\s+(\w+)(\([^()]*\))?[ \t]+(.+)', directive)
            if match:
                parts = [part[0] for part in tokens(match[3])]
                if conditional_depth or (match[1] in definitions and definitions[match[1]] != parts):
                    unstable.add(match[1])
                definitions[match[1]] = parts
    macros = {}
    expanded = {}
    for name, parts in definitions.items():
        body = parts
        visited = {name}
        while body and body[0] in definitions and body[0] not in visited:
            visited.add(body[0])
            body = definitions[body[0]]
        if body and body[0].startswith('&'):
            macros[name] = sum(part.startswith('&') for part in body)
            expanded[name] = body
        if name in macros and visited & unstable:
            macros[name] = None
    for name, body in expanded.items():
        if any(part in macros for part in body[1:]):
            macros[name] = None
    return macros


def bindings(items, macros=None, *, expand_macros=False):
    macros = macros or {}
    result = []
    start = end = None
    inside = False
    depth = 0
    macro = False
    width = 1
    limit = arguments = None
    for item in items:
        value = item[0]
        if not inside:
            if value == '<':
                inside = True
            elif value != ',':
                raise ValueError('A binding list uses preprocessing or a Devicetree expression.')
        elif not depth and (value.startswith('&') or value in macros or value == '>'):
            if start is not None:
                if expand_macros and len(result) + width > 1024:
                    raise ValueError('The binding list is too large to map key positions.')
                result.extend([(start, end)] * width)
            if value == '>':
                inside = False
                start = None
            else:
                macro = value in macros
                width = macros[value] if macro else 1
                if width is None:
                    raise ValueError(f'The number of keys produced by {value} cannot be determined from the source.')
                if width != 1 and not expand_macros:
                    raise ValueError(f'{value} expands to multiple keys; edit it in Source.')
                start = item.start()
                end = item.end()
                limit = ARG_LIMITS.get(value)
                arguments = 0
        elif start is None or item.group('directive'):
            raise ValueError('A binding list contains a macro or conditional; edit it in Source.')
        else:
            if macro and not depth and (value != '(' or item.start() != end):
                raise ValueError('A macro binding cannot be separated safely; edit it in Source.')
            if not depth and item.start() > end:
                arguments += 1
                if limit is not None and arguments > limit:
                    raise ValueError('A binding has extra cells or an unresolved key macro; edit it in Source.')
            if value == '(':
                depth += 1
            elif value == ')':
                depth -= 1
            end = item.end()
    if inside or not result:
        raise ValueError('A binding list is empty or incomplete.')
    return result


def binding_variants(items):
    """Enumerate branch alternatives without evaluating the C preprocessor."""
    paths = [[]]
    stack = []
    for item in items:
        match = CONDITION.match(item[0]) if item.group('directive') else None
        if not match:
            if item.group('directive'):
                raise ValueError('The binding list contains an include or another preprocessor directive.')
            for path in paths:
                path.append(item)
            continue
        kind = match[1]
        if kind.startswith('if'):
            stack.append((paths, [], False))
            paths = [[]]
        elif not stack or (kind != 'endif' and stack[-1][2]):
            raise ValueError('The binding list contains an incomplete conditional.')
        elif kind == 'endif':
            prefix, alternatives, has_else = stack.pop()
            alternatives.extend(paths)
            if not has_else:
                alternatives.append([])
            if len(prefix) * len(alternatives) > 32:
                raise ValueError('The binding list has too many conditional alternatives to map key positions.')
            paths = [left + right for left in prefix for right in alternatives]
        else:
            prefix, alternatives, _ = stack[-1]
            alternatives.extend(paths)
            stack[-1] = (prefix, alternatives, kind == 'else')
            paths = [[]]
            if len(alternatives) >= 32:
                raise ValueError('The binding list has too many conditional alternatives to map key positions.')
    if stack:
        raise ValueError('The binding list contains an incomplete conditional.')
    return paths


def binding_positions(items, macros):
    variants = [bindings(path, macros, expand_macros=True) for path in binding_variants(items)]
    widths = {len(variant) for variant in variants}
    if len(widths) != 1:
        raise ValueError('Conditional alternatives contain different numbers of keys.')
    repeated = set()
    for variant in variants:
        repeated.update(left for left, right in zip(variant, variant[1:]) if left == right)
    spans = []
    locked = {}
    directives = [item.start() for item in items if item.group('directive')]
    for index, alternatives in enumerate(zip(*variants)):
        options = sorted(set(alternatives))
        span = options[0]
        spans.append(span)
        if len(options) > 1 or bisect_left(directives, span[0]) != bisect_left(directives, span[1]):
            locked[index] = ('Conditional binding', options)
        elif span in repeated:
            locked[index] = ('Macro expands to multiple keys', options)
    return spans, locked


def parse(source):
    items = tokens(source)
    macros = binding_macros(items)
    stack = []
    keymaps = []
    branches = []
    start = 0
    for index, item in enumerate(items):
        value = item[0]
        if item.group('directive'):
            directive = CONDITION.match(value)
            if directive:
                kind = directive[1]
                if kind.startswith('if'):
                    branches.append(index)
                elif not branches:
                    raise ValueError('Unbalanced preprocessor conditionals.')
                elif kind == 'endif':
                    branches.pop()
                else:
                    branches[-1] = index
            if start == index:
                start = index + 1
            continue
        if value == '{':
            header = items[start:index]
            node = {'name': header[-1][0] if header else '', 'children': [], 'properties': {},
                    'start': header[0].start() if header else item.start(), 'open': item.start(),
                    'branch': tuple(branches), 'conditionalProperties': set(), 'conditionalValues': set()}
            if stack:
                stack[-1]['children'].append(node)
            stack.append(node)
            start = index + 1
        elif value == '}':
            if not stack:
                raise ValueError('Unbalanced Devicetree braces.')
            node = stack.pop()
            if node['branch'] != tuple(branches):
                raise ValueError('A preprocessor conditional crosses Devicetree nodes. Edit this keymap in Source.')
            node['close'] = item.start()
            node['end'] = items[index + 1].end() if index + 1 < len(items) and items[index + 1][0] == ';' else item.end()
            compatible = node['properties'].get('compatible', [])
            if node['name'] == 'keymap' or any(part[0] == '"zmk,keymap"' for part in compatible):
                keymaps.append(node)
            start = index + 1
        elif value == ';':
            statement = items[start:index]
            if stack and len(statement) > 2 and statement[1][0] == '=':
                stack[-1]['properties'][statement[0][0]] = statement[2:]
                if branches:
                    stack[-1]['conditionalProperties'].add(statement[0][0])
                if any(part.group('directive') for part in statement[2:]):
                    stack[-1]['conditionalValues'].add(statement[0][0])
            start = index + 1
    if branches:
        raise ValueError('Unbalanced preprocessor conditionals.')
    if stack:
        raise ValueError('Unbalanced Devicetree braces.')
    if len(keymaps) != 1:
        raise ValueError('Expected one inline keymap node. Included keymaps can be edited in Source.')
    keymap = keymaps[0]
    if keymap['branch'] or any('compatible' in keymap[field] for field in ('conditionalProperties', 'conditionalValues')):
        raise ValueError('Conditional keymaps can be edited in Source.')
    layers = []
    for node in keymap['children']:
        props = node['properties']
        if 'bindings' not in props:
            continue
        conditional_layer = bool(node['branch'])
        conditional_property = 'bindings' in node['conditionalProperties'] and not conditional_layer
        label = props.get('display-name', props.get('label', []))
        layer = {'name': node['name'], 'label': label[0][0][1:-1] if label else node['name'],
                 'spans': [], 'locked': {}, 'node': node}
        try:
            if conditional_property:
                raise ValueError('This layer declares bindings inside a conditional.')
            layer['spans'], layer['locked'] = binding_positions(props['bindings'], macros)
        except ValueError as error:
            layer['error'] = str(error)
        if conditional_layer:
            layer['conditional'] = True
            layer['error'] = 'This layer is defined inside a preprocessor conditional.'
        layers.append(layer)
    if not layers:
        raise ValueError('No inline layer bindings were found.')
    return keymap['close'], layers


def describe(source):
    try:
        _, layers = parse(source)
    except ValueError as error:
        return {'layers': [], 'visualError': str(error)}
    newlines = [match.start() for match in re.finditer('\n', source)]
    definitions = {}
    for token in tokens(source):
        if token.group('directive') and (definition := re.match(r'#[ \t]*define[ \t]+(\w+)', token[0])):
            definitions[definition[1]] = token.start()

    def display(span):
        start, end = span
        return re.sub(r'\s+', ' ', re.sub(r'/\*[\s\S]*?\*/|//[^\n]*', ' ', source[start:end])).strip()

    def protected_binding(reason, options):
        values = list(dict.fromkeys(display(span) for span in options))
        offset = options[0][0]
        if reason == 'Macro expands to multiple keys':
            name = re.match(r'\w+', values[0])
            if name:
                offset = definitions.get(name[0], offset)
        return {'reason': reason, 'line': bisect_right(newlines, offset) + 1, 'bindings': values}

    result = []
    for layer in layers:
        item = {'name': layer['name'], 'label': layer['label'], 'keys': [display(span) for span in layer['spans']]}
        if layer.get('error'):
            item.update(visualError=layer['error'], sourceLine=bisect_right(newlines, layer['node']['start']) + 1)
        if layer.get('conditional'):
            item['conditional'] = True
        if layer['locked']:
            item['protectedKeys'] = {
                index: protected_binding(reason, options)
                for index, (reason, options) in layer['locked'].items()
            }
        result.append(item)
    return {'layers': result, **({'conditionalOrder': True} if any(layer.get('conditional') for layer in layers) else {})}


def binding_value(value):
    value = value.strip()
    if not BINDING.fullmatch(value) or value.count('(') != value.count(')'):
        raise ValueError('Enter one ZMK binding, for example &kp A or &lt 1 SPACE.')
    depth = 0
    for char in value:
        if char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth < 0:
                raise ValueError('Unbalanced parentheses in the binding.')
    return value


def binding_parts(value):
    parts = []
    depth = 0
    for item in tokens(value):
        if not parts or (depth == 0 and item.start() > end and item[0] != '('):
            parts.append(item[0])
        else:
            parts[-1] += item[0]
        depth += (item[0] == '(') - (item[0] == ')')
        end = item.end()
    return parts


def binding_problem(value, layer_count):
    parts = binding_parts(value)
    if not parts:
        return 'Enter a ZMK binding.'
    ref, *args = parts
    expected = ARG_LIMITS.get(ref)
    if expected is not None:
        minimum = 1 if ref in COMMAND_BEHAVIORS else expected
        if not minimum <= len(args) <= expected:
            count = str(expected) if minimum == expected else f'{minimum} or {expected}'
            return f'{ref} expects {count} parameter(s).'
    if layer_count is not None and ref in LAYER_ARGUMENT and re.fullmatch(r'-?(?:[0-9]+|0[xX][0-9A-Fa-f]+)', args[0]):
        number = int(args[0], 16 if 'x' in args[0].lower() else 10)
        if not 0 <= number < layer_count:
            return f'{ref} targets layer {number}, but only layers 0–{layer_count - 1} exist.'
    return None


def check_positions(keys, count):
    if (not isinstance(keys, list) or not keys or len(keys) > count or
            any(type(key) is not int or not 0 <= key < count for key in keys) or len(set(keys)) != len(keys)):
        raise ValueError('Choose available layer and key positions without duplicates.')


def layer_spans(source, layer, keys):
    _, layers = parse(source)
    if type(layer) is not int or not 0 <= layer < len(layers):
        raise ValueError('Choose an available layer and key position.')
    entry = layers[layer]
    if entry.get('error'):
        raise ValueError(f'{entry["label"]}: {entry["error"]} Edit this layer in Source.')
    spans = entry['spans']
    check_positions(keys, len(spans))
    for key in keys:
        if key in entry['locked']:
            reason, _ = entry['locked'][key]
            raise ValueError(f'{entry["label"]}, key {key + 1}: {reason}. Edit this binding in Source.')
    return [spans[key] for key in keys]


def edit_bindings(source, layer, replacements):
    spans = layer_spans(source, layer, list(replacements))
    edits = [(start, end, binding_value(value)) for (start, end), value in zip(spans, replacements.values())]
    for start, end, value in sorted(edits, reverse=True):
        source = source[:start] + value + source[end:]
    return source


def edit(source, layer, key, value):
    return edit_bindings(source, layer, {key: value})


def add_layer(source, name):
    close, layers = parse(source)
    if not re.fullmatch(r'[a-zA-Z_][a-zA-Z_0-9-]{0,39}', name) or name in {
        layer['name'] for layer in layers
    }:
        raise ValueError('Use a unique layer name with letters, digits, underscores or hyphens.')
    close_line = source.rfind('\n', 0, close) + 1
    indent = source[close_line:close]
    if indent.strip():
        close_line, indent = close, ''
    keys = next((len(layer['spans']) for layer in layers if not layer.get('error')), 0)
    if not keys:
        raise ValueError('The number of keys cannot be determined here. Add the layer in Source.')
    rows = [' '.join(['&trans'] * min(12, keys - i)) for i in range(0, keys, 12)]
    body = '\n'.join(indent + '        ' + row for row in rows)
    addition = f"\n{indent}    {name} {{\n{indent}        bindings = <\n{body}\n{indent}        >;\n{indent}    }};\n"
    if '\r\n' in source:
        addition = addition.replace('\n', '\r\n')
    return source[:close_line] + addition + source[close_line:]
