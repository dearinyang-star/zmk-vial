"""Check the written Devicetree syntax before applying an editor draft."""
import re

from tree_sitter import Language, Parser
import tree_sitter_devicetree

LANGUAGE = Language(tree_sitter_devicetree.language())
DIRECTIVES = rb'^[ \t]*#[ \t]*(?:include|define|undef|if\w*|elif|else|endif|pragma|error|warning)\b(?:[^\r\n]*\\\r?\n)*[^\r\n]*'
NON_CODE = re.compile(rb'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|' + DIRECTIVES, re.M)
DEFINITIONS = re.compile(rb'^[ \t]*#[ \t]*define[ \t]+([A-Z][A-Z0-9_]*)\b', re.M)
STATEMENT = re.compile(rb'(?:^[ \t]*|(?<=[{};])[ \t]*)([A-Z][A-Z0-9_]*)([ \t]*\()?', re.M)
CELL_BINDINGS = re.compile(rb'(?:^|(?<=[;{}]))\s*(?:sensor-)?bindings\s*=\s*(<[^;{}]*>)\s*;', re.M)
BRANCH_DIRECTIVE = re.compile(rb'^[ \t]*#[ \t]*(if|ifdef|ifndef|elif|else|endif)\b')


def spaces(data):
    return re.sub(rb'[^\r\n]', b' ', data)


def skip_statement_macros(data):
    """Leave standalone C helper calls to the preprocessor; keep offsets intact."""
    defined = {definition[1] for item in NON_CODE.finditer(data)
               if (definition := DEFINITIONS.match(item[0]))}
    code = NON_CODE.sub(lambda match: spaces(match[0]), data)
    checked = bytearray(data)
    end = 0
    for match in STATEMENT.finditer(code):
        start = match.start(1)
        if start < end:
            continue
        name = match[1]
        previous = start - 1
        while previous >= 0 and code[previous] in b' \t\r\n':
            previous -= 1
        if previous >= 0 and code[previous] not in b'{};)':
            continue

        if match[2] and (name.startswith(b'ZMK_') or name in defined):
            depth = 1
            end = match.end()
            while depth and end < len(code):
                depth += (code[end] == 40) - (code[end] == 41)
                end += 1
            if depth:
                break
        elif not match[2] and name in defined:
            end = match.end()
        else:
            continue

        line_end = code.find(b'\n', end)
        tail = code[end:line_end if line_end != -1 else len(code)].lstrip()
        if not tail or tail.startswith((b'}', b';')):
            checked[start:end] = spaces(data[start:end])
    return bytes(checked)


def skip_binding_conditionals(data):
    """Check the written cells and preserve the original preprocessor branches."""
    masked = NON_CODE.sub(lambda match: spaces(match[0]), data)
    checked = bytearray(data)
    for group in CELL_BINDINGS.finditer(masked):
        start, end = group.span(1)
        blank = []
        branches = []
        for match in NON_CODE.finditer(data, start, end):
            directive = BRANCH_DIRECTIVE.match(match[0])
            if not directive:
                continue
            kind = directive[1]
            if kind in (b'if', b'ifdef', b'ifndef'):
                branches.append(False)
            elif not branches or (kind != b'endif' and branches[-1]):
                break
            elif kind == b'endif':
                branches.pop()
            elif kind == b'else':
                branches[-1] = True
            blank.append(match)
        else:
            if not branches:
                for match in blank:
                    checked[match.start():match.end()] = spaces(match[0])
    return bytes(checked)


def diagnostics(root, data):
    lines = data.split(b'\n')
    pending = [root]
    issues = []
    while pending and len(issues) < 8:
        node = pending.pop()
        if node.is_error or node.is_missing:
            row, column = node.start_point
            before = lines[row][:column].decode('utf-8', errors='replace')
            text_column = len(before.encode('utf-16-le')) // 2 + 1
            excerpt = ' '.join(node.text[:80].decode('utf-8', errors='replace').split())[:40]
            if node.is_missing:
                message = f'Expected {node.type!r}.'
            else:
                message = f'Unexpected syntax near {excerpt!r}.' if excerpt else 'Unexpected syntax.'
            issues.append({'line': row + 1, 'column': text_column, 'message': message})
        elif node.has_error:
            pending.extend(reversed(node.children))
    return issues


def check_source(data):
    parser = Parser(LANGUAGE)
    root = parser.parse(data).root_node
    if root.has_error:
        checked = skip_binding_conditionals(skip_statement_macros(data))
        if checked != data:
            root = parser.parse(checked).root_node
    return diagnostics(root, data)
