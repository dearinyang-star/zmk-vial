"""Locate editable Devicetree bindings without reformatting the source."""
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


def tokens(source):
    return [match for match in TOKEN.finditer(source) if not match.group('trivia')]


def binding_macros(items):
    definitions = {}
    unstable = set()
    for item in items:
        if item.group('directive'):
            directive = re.sub(r'\\\r?\n', ' ', item[0])
            removed = re.match(r'#[ \t]*undef\s+(\w+)', directive)
            if removed and removed[1] in definitions:
                unstable.add(removed[1])
            match = re.match(r'#[ \t]*define\s+(\w+)(\([^()]*\))?[ \t]+(.+)', directive)
            if match:
                parts = [part[0] for part in tokens(match[3])]
                if match[1] in definitions and definitions[match[1]] != parts:
                    unstable.add(match[1])
                definitions[match[1]] = parts
    macros = {}
    for name, parts in definitions.items():
        body = parts
        visited = {name}
        while body and body[0] in definitions and body[0] not in visited:
            visited.add(body[0])
            body = definitions[body[0]]
        if body and body[0].startswith('&'):
            macros[name] = sum(part.startswith('&') for part in body)
        if visited & unstable:
            macros[name] = 2
    return macros


def bindings(items, macros=None):
    macros = macros or {}
    result = []
    start = end = None
    inside = False
    depth = 0
    macro = False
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
                result.append((start, end))
            if value == '>':
                inside = False
                start = None
            else:
                macro = value in macros
                if macro and macros[value] != 1:
                    raise ValueError('A macro expands to multiple keys; edit this keymap in Source.')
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
            directive = re.match(r'#[ \t]*(if\w*|elif|else|endif)\b', value)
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
            if start == index or not directive:
                start = index + 1
            continue
        if value == '{':
            header = items[start:index]
            node = {'name': header[-1][0] if header else '', 'children': [], 'properties': {},
                    'start': header[0].start() if header else item.start(), 'open': item.start(),
                    'branch': tuple(branches), 'conditionalProperties': set()}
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
                if branches or any(part.group('directive') for part in statement[2:]):
                    stack[-1]['conditionalProperties'].add(statement[0][0])
            start = index + 1
    if branches:
        raise ValueError('Unbalanced preprocessor conditionals.')
    if stack:
        raise ValueError('Unbalanced Devicetree braces.')
    if len(keymaps) != 1:
        raise ValueError('Expected one inline keymap node. Included keymaps can be edited in Source.')
    keymap = keymaps[0]
    if keymap['branch'] or 'compatible' in keymap['conditionalProperties']:
        raise ValueError('Conditional keymaps can be edited in Source.')
    layers = []
    for node in keymap['children']:
        props = node['properties']
        if 'bindings' not in props:
            continue
        if node['branch'] or 'bindings' in node['conditionalProperties']:
            raise ValueError('A layer or its bindings are conditional. Edit this keymap in Source.')
        label = props.get('display-name', props.get('label', []))
        spans = bindings(props['bindings'], macros)
        layers.append({'name': node['name'], 'label': label[0][0][1:-1] if label else node['name'],
                       'spans': spans, 'node': node})
    if not layers:
        raise ValueError('No inline layer bindings were found.')
    return keymap['close'], layers


def describe(source):
    try:
        _, layers = parse(source)
        return {'layers': [
            {'name': layer['name'], 'label': layer['label'],
             'keys': [re.sub(r'\s+', ' ', re.sub(r'/\*[\s\S]*?\*/|//[^\n]*', ' ', source[start:end])).strip()
                      for start, end in layer['spans']]}
            for layer in layers
        ]}
    except ValueError as error:
        return {'layers': [], 'visualError': str(error)}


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


def binding_problem(value, layer_count):
    parts = []
    depth = 0
    for item in tokens(value):
        if not parts or (depth == 0 and item.start() > end and item[0] != '('):
            parts.append(item[0])
        else:
            parts[-1] += item[0]
        depth += (item[0] == '(') - (item[0] == ')')
        end = item.end()
    if not parts:
        return 'Enter a ZMK binding.'
    ref, *args = parts
    expected = ARG_LIMITS.get(ref)
    if expected is not None:
        minimum = 1 if ref in COMMAND_BEHAVIORS else expected
        if not minimum <= len(args) <= expected:
            count = str(expected) if minimum == expected else f'{minimum} or {expected}'
            return f'{ref} expects {count} parameter(s).'
    if ref in LAYER_ARGUMENT and re.fullmatch(r'-?(?:[0-9]+|0[xX][0-9A-Fa-f]+)', args[0]):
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
    spans = layers[layer]['spans']
    check_positions(keys, len(spans))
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
    keys = len(layers[0]['spans'])
    rows = [' '.join(['&trans'] * min(12, keys - i)) for i in range(0, keys, 12)]
    body = '\n'.join(indent + '        ' + row for row in rows)
    addition = f"\n{indent}    {name} {{\n{indent}        bindings = <\n{body}\n{indent}        >;\n{indent}    }};\n"
    if '\r\n' in source:
        addition = addition.replace('\n', '\r\n')
    return source[:close_line] + addition + source[close_line:]
