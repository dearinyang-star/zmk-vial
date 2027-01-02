"""Read literal ZMK physical-layout entries without running a preprocessor."""
import re
import json
import math

COMMENTS = re.compile(r'/\*[\s\S]*?\*/|//[^\n]*')
NODE = re.compile(r'(?:(\w+)\s*:\s*)?([\w@,-]+)\s*\{([^{}]*)\}')
KEY = re.compile(r'<\s*&key_physical_attrs\s+([^<>]+)>')
CELL = re.compile(r'(?<!\S)(?:(-?\d{1,6})|\(\s*(-?\d{1,6})\s*\))(?!\S)')
INCLUDE = re.compile(r'^\s*#\s*include\s*"([^"\n]+\.dtsi)"', re.M)
CHOSEN = re.compile(r'zmk,physical[-_]layout\s*=\s*(?:<\s*)?&(\w+)')
LAYOUT_LIMIT = 1024 * 1024


def json_layouts(document):
    if isinstance(document, list):
        candidates = {'Custom layout': document}
    elif isinstance(document, dict) and isinstance(document.get('layouts'), dict):
        candidates = document['layouts']
    elif isinstance(document, dict):
        name = document.get('name', 'Custom layout')
        if not isinstance(name, str):
            raise ValueError('The layout name must be text.')
        candidates = {name: document.get('layout', document.get('keys'))}
    else:
        raise ValueError('Enter a layout JSON object or list of keys.')
    if not 1 <= len(candidates) <= 24:
        raise ValueError('The file must contain 1 to 24 layouts.')
    result = []
    for name, value in candidates.items():
        if isinstance(value, dict):
            value = value.get('layout')
        if not isinstance(value, list) or not 1 <= len(value) <= 256:
            raise ValueError(f'Layout {name} must contain 1 to 256 keys.')
        positions = []
        keys = []
        for index, key in enumerate(value):
            if not isinstance(key, dict):
                raise ValueError(f'Key {index + 1} must be an object.')
            x, y, w, h, angle, rx, ry = [key.get(field, default) for field, default in
                                         [('x', None), ('y', None), ('w', key.get('u', 1)), ('h', 1),
                                          ('r', 0), ('rx', None), ('ry', None)]]
            coords = (x, y, w, h, angle)
            if any(type(item) not in (int, float) or abs(item) > 360 or not math.isfinite(item) for item in coords) or not (0 < w <= 20 and 0 < h <= 20):
                raise ValueError(f'Key {index + 1} needs valid coordinates and dimensions.')
            pivot = (x + w/2 if rx is None else rx, y + h/2 if ry is None else ry)
            if any(type(item) not in (int, float) or abs(item) > 380 or not math.isfinite(item) for item in pivot):
                raise ValueError(f'Key {index + 1} has an invalid rotation origin.')
            positions.append((key.get('row'), key.get('col')))
            keys.append([*coords, *pivot])
        if any(any(item is not None for item in pair) for pair in positions):
            if any(any(type(item) is not int or item < 0 for item in pair) for pair in positions) or len(set(positions)) != len(positions):
                raise ValueError('Use distinct nonnegative row and column values for every key.')
            keys = [keys[index] for index in sorted(range(len(keys)), key=positions.__getitem__)]
        result.append((name, keys))
    return result


def key_cells(value):
    cells = CELL.findall(value)
    if len(cells) != 7 or CELL.sub('', value).strip():
        return None
    w, h, x, y, rotation, rx, ry = (int(a or b) / 100 for a, b in cells)
    if not (0 < w <= 20 and 0 < h <= 20 and abs(rotation) <= 360
            and all(abs(v) <= 256 for v in (x, y, rx, ry))):
        return None
    return [x, y, w, h, rotation, rx, ry]


def literal_layouts(text):
    for label, node, body in NODE.findall(COMMENTS.sub('', text)):
        if not re.search(r'\bcompatible\s*=\s*"zmk,physical-layout"\s*;', body):
            continue
        prop = re.search(r'\bkeys\s*=\s*([^;]+);', body)
        if not prop or KEY.sub('', prop[1]).strip(' ,\r\n\t'):
            continue
        keys = [key_cells(value) for value in KEY.findall(prop[1])]
        if keys and len(keys) <= 256 and all(key is not None for key in keys):
            name = re.search(r'\bdisplay-name\s*=\s*"([^"]+)"', body)
            yield label or node, name[1] if name else label or node, keys


def same_geometry(first, second):
    """Compare key positions; the pivot of an unrotated key does not affect them."""
    return [key if key[4] else key[:5] for key in first] == [key if key[4] else key[:5] for key in second]


def project_layouts(root, keymap, text):
    root = root.resolve()
    chosen = list(dict.fromkeys(CHOSEN.findall(COMMENTS.sub('', text))))
    stem = re.sub(r'[_-](left|right)$', '', keymap.stem, flags=re.I)
    names = {f'{stem}-layouts.dtsi', f'{stem}-layout.dtsi'}
    hints = sorted(candidate for candidate in root.rglob('*layout*.dtsi') if candidate.name in names)
    documents = [(keymap, text)]
    seen = {keymap.resolve()}

    # Project-local includes and the conventional sibling hardware file are
    # enough to discover geometry without the build workspace.
    for path, document in documents:
        includes = [path.parent / include for include in INCLUDE.findall(COMMENTS.sub('', document))]
        for candidate in (hints + includes if path == keymap else includes):
            if len(documents) >= 32:
                break
            try:
                candidate = candidate.resolve()
                if candidate in seen or not candidate.is_relative_to(root) or not candidate.is_file():
                    continue
                seen.add(candidate)
                if candidate.stat().st_size <= LAYOUT_LIMIT:
                    documents.append((candidate, candidate.read_text(encoding='utf-8')))
            except (OSError, UnicodeError, RuntimeError):
                continue

    layouts = []
    for _, document in documents:
        for label, name, keys in literal_layouts(document):
            existing = next((layout for layout in layouts if same_geometry(layout['keys'], keys)), None)
            if existing:
                if chosen == [label]:
                    existing.update(name=f'{name} · Project', selected=True)
                continue
            layouts.append({'id': f'project-{label}-{len(layouts)}', 'name': f'{name} · Project',
                            'selected': chosen == [label], 'keys': keys})
    names = (f'{keymap.stem}.zmk-vial-layout.json', f'{stem}.json', 'info.json')
    for path in dict.fromkeys(folder / name for folder in (keymap.parent, root / 'config', root) for name in names):
        try:
            if not path.resolve().is_relative_to(root) or not path.is_file() or path.stat().st_size > LAYOUT_LIMIT:
                continue
            imported = path.name.endswith('.zmk-vial-layout.json')
            for name, keys in json_layouts(json.loads(path.read_text(encoding='utf-8'))):
                # An imported layout stays separate so that it remains selected.
                if not any(layout['keys'] == keys or not imported and same_geometry(layout['keys'], keys) for layout in layouts):
                    layouts.append({'id': f'project-json-{len(layouts)}', 'name': f'{name} · JSON',
                                    'selected': imported, 'keys': keys})
        except (OSError, TypeError, ValueError):
            continue
    return layouts
