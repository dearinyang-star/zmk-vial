import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import time

import yaml
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError as RoundTripError

from custom_behaviors import custom_behaviors
from combos import combo_model
from layers import conditional_model, describe_sensors
from behavior_catalog import catalog_model
from timing import read_timing, timing_model
from keymap import describe
from physical_layouts import project_layouts
from source_tools import locale_keys, required_features


class RequestError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


GITHUB = re.compile(r'https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?', re.ASCII)
IGNORE = shutil.ignore_patterns('.git', '.west', '.DS_Store', '__pycache__', '.env', '.env.*')
MAX_KEYMAP = 1024 * 1024
FIRMWARE_KIND_AXIS = 'zmk-vial-firmware-kind'


def safe_path(root, relative):
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise RequestError('Enter a path relative to the mounted folder.')
    result = (root / relative).resolve()
    if not result.is_relative_to(root.resolve()):
        raise RequestError('The path must stay inside the mounted folder.')
    return result


def yaml_file(path):
    try:
        value = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise RequestError(f'Unable to read {path.name}: {error}') from error
    if not isinstance(value, dict):
        raise RequestError(f'{path.name} must contain a YAML mapping.')
    return value


def atomic_write(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(content)
            # Windows cannot rename an open file.
            stream.close()
            replace(temporary, path)
        finally:
            stream.close()
            temporary.unlink(missing_ok=True)


def replace(temporary, path):
    for delay in (0.05, 0.1, 0.2, 0.4):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            # Windows refuses while another reader has the destination open.
            time.sleep(delay)
    temporary.replace(path)


def remove_tree(path):
    def writable(function, name, _error):
        # Git marks its object files read-only, which blocks deletion on Windows.
        os.chmod(name, stat.S_IWRITE)
        function(name)

    shutil.rmtree(path, onexc=writable)


def write_json(path, value):
    atomic_write(path, json.dumps(value, ensure_ascii=False).encode('utf-8'))


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def copy_source(source, destination):
    """Copy a project and return the broken external links that were left out."""
    absolute_links = []
    skipped = []

    def ignore(folder, names):
        excluded = set(IGNORE(folder, names))
        for name in set(names) - excluded:
            entry = Path(folder) / name
            if entry.is_symlink():
                resolved = entry.resolve()
                if not resolved.is_relative_to(source.resolve()):
                    if not entry.exists():
                        skipped.append(entry.relative_to(source).as_posix())
                        excluded.add(name)
                        continue
                    raise RequestError(f'Source link points outside the project: {entry.relative_to(source)}')
                if entry.readlink().is_absolute():
                    absolute_links.append((entry.relative_to(source), resolved.relative_to(source.resolve())))
            elif not entry.is_file() and not entry.is_dir():
                excluded.add(name)
        return excluded

    shutil.copytree(source, destination, symlinks=True, ignore=ignore)
    for link, target in absolute_links:
        path = destination / link
        path.unlink()
        path.symlink_to(os.path.relpath(destination / target, path.parent))
    return sorted(skipped)


def config_dir(source):
    for folder in (source / 'config', source):
        if (folder / 'west.yml').is_file():
            return folder
    return source / 'config' if (source / 'config').is_dir() else source


def feature_config_names(targets):
    names = {'default.conf'}
    for row in targets:
        names.update(f'{shield}.conf' for shield in row['shield'].split() if shield != 'settings_reset')
        board = row['board'].split('/')[0].split('@')[0]
        if board != 'settings_reset':
            names.add(f'{board}.conf')
    return sorted(names)


def enable_config_options(source, name, options):
    config = config_dir(source)
    path = safe_path(source, str((config / name).relative_to(source)))
    if path.parent != config.resolve() or path.suffix != '.conf':
        raise RequestError('Choose a project .conf file.')
    text = path.read_bytes().decode('utf-8') if path.is_file() else ''
    newline = '\r\n' if '\r\n' in text else '\n'
    for option in options:
        assignment = re.compile(rf'(?m)^[ \t]*(?:{re.escape(option)}[ \t]*=[^\r\n]*|#[ \t]*{re.escape(option)} is not set)[ \t]*(?=\r?$)')
        if matches := list(assignment.finditer(text)):
            last = matches[-1]
            text = text[:last.start()] + f'{option}=y' + text[last.end():]
        else:
            text += (newline if text and not text.endswith('\n') else '') + f'{option}=y' + newline
    atomic_write(path, text.encode('utf-8'))


def matrix_file(source):
    return next((source / name for name in ('build.yaml', 'build.yml') if (source / name).is_file()), None)


def matrix_rows(source):
    file = matrix_file(source)
    return matrix_targets(yaml_file(file) if file else {})


def matrix_targets(matrix):
    axes = {}
    for key in ('board', 'shield', 'snippet', 'cmake-args', 'artifact-name', FIRMWARE_KIND_AXIS):
        if key in matrix:
            axis = matrix[key]
            if not isinstance(axis, list) or not all(isinstance(item, str) for item in axis):
                raise RequestError(f'Build matrix {key} must be a list of strings.')
            axes[key] = axis
    combinations = itertools.product(*axes.values()) if axes else ()
    rows = [dict(zip(axes, values)) for values in itertools.islice(combinations, 257)]
    if len(rows) > 256:
        raise RequestError('The build matrix has more than 256 combinations.')
    includes = matrix.get('include', [])
    excludes = matrix.get('exclude', [])
    if any(not isinstance(entries, list) or not all(isinstance(row, dict) for row in entries)
           for entries in (includes, excludes)):
        raise RequestError('Build matrix include and exclude must be lists of mappings.')
    original = [row for row in rows
                if not any(all(row.get(k) == v for k, v in excluded.items()) for excluded in excludes)]
    rows = [row.copy() for row in original]
    for included in includes:
        matching = [i for i, row in enumerate(original)
                    if all(key not in included or included[key] == value for key, value in row.items())]
        if matching:
            for index in matching:
                rows[index].update(included)
        else:
            rows.append(included)
    if len(rows) > 256:
        raise RequestError('The build matrix has more than 256 targets.')
    return [target(row, index) for index, row in enumerate(rows)]


def add_reset_target(source, board):
    return add_matrix_target(source, {'board': board, 'shield': 'settings_reset'}, 'settings-reset')


def add_matrix_target(source, row, kind='manual-target'):
    original = matrix_rows(source)
    added = target(row, len(original))
    existing = next((item for item in original
                     if (kind == 'settings-reset' and item['board'] == added['board'] and item['shield'] == 'settings_reset')
                     or {**item, 'id': added['id']} == added), None)
    if existing:
        return existing, False

    path = matrix_file(source) or source / 'build.yaml'
    raw = path.read_bytes().decode('utf-8') if path.exists() else ''
    editor = YAML()
    editor.preserve_quotes = True
    editor.indent(mapping=2, sequence=4, offset=2)
    editor.line_break = '\r\n' if '\r\n' in raw else '\n'
    editor.explicit_start = any(line.rstrip() == '---' for line in raw.splitlines())
    editor.explicit_end = any(line.rstrip() == '...' for line in raw.splitlines())
    try:
        matrix = editor.load(raw)
        preamble = raw if matrix is None and all(not line.strip() or line.lstrip().startswith('#')
                                                 for line in raw.splitlines()) else ''
        if matrix is None:
            matrix = {}
        matrix.setdefault('include', []).append(row)
        expected = [*original, added]
        if matrix_targets(matrix) != expected:
            # Without a shield axis, GitHub Actions can merge the new entry
            # into an existing board-only job. Give the added target its own kind.
            kinds = matrix.setdefault(FIRMWARE_KIND_AXIS, ['normal'])
            while kind in kinds:
                kind += '-only'
            row[FIRMWARE_KIND_AXIS] = kind
        output = io.StringIO()
        editor.dump(matrix, output)
        content = preamble + (editor.line_break if preamble and not preamble.endswith('\n') else '') + output.getvalue()
        if matrix_targets(yaml.safe_load(content)) != expected:
            raise RequestError('Adding this target would change existing build targets.')
    except (RoundTripError, yaml.YAMLError) as error:
        raise RequestError(f'Unable to update {path.name}: {error}') from error
    atomic_write(path, content.encode('utf-8'))
    return added, True


def remove_reset_target(source, target_id, board):
    path = matrix_file(source)
    original = matrix_rows(source)
    selected = next((row for row in original if row['id'] == target_id and row['board'] == board
                     and row['shield'] == 'settings_reset'), None)
    if selected is None:
        raise RequestError('Choose an available settings reset target.')
    raw = path.read_bytes().decode('utf-8')
    editor = YAML()
    editor.preserve_quotes = True
    editor.indent(mapping=2, sequence=4, offset=2)
    editor.line_break = '\r\n' if '\r\n' in raw else '\n'
    editor.explicit_start = any(line.rstrip() == '---' for line in raw.splitlines())
    editor.explicit_end = any(line.rstrip() == '...' for line in raw.splitlines())
    expected = [{**row, 'id': str(index)} for index, row in enumerate(
        row for row in original if row['id'] != target_id)]
    matrix = editor.load(raw)
    includes = matrix.get('include', [])
    for index, entry in enumerate(includes):
        if (entry.get('board'), entry.get('shield')) != (selected['board'], 'settings_reset'):
            continue
        removed = includes.pop(index)
        if matrix_targets(matrix) == expected:
            output = io.StringIO()
            editor.dump(matrix, output)
            atomic_write(path, output.getvalue().encode('utf-8'))
            return
        includes.insert(index, removed)
    raise RequestError('This reset target is shared by the build matrix. Remove it in the build configuration.')


def target(row, index):
    if not isinstance(row, dict):
        raise RequestError('Each build target must be a mapping.')
    board = row.get('board', '')
    shield = row.get('shield', '')
    snippet = row.get('snippet', '')
    args = row.get('cmake-args', '')
    artifact = row.get('artifact-name', '')
    for value, field, pattern in (
        (board, 'board', r'[\w][\w./@+-]{0,119}'),
        (shield, 'shield', r'(?:[\w][\w.-]*(?: [\w][\w.-]*)*)?'),
        (snippet, 'snippet', r'(?:[\w][\w.-]*(?: [\w][\w.-]*)*)?'),
        (artifact, 'artifact-name', r'(?:[\w][\w.-]{0,119})?'),
    ):
        if not isinstance(value, str) or len(value) > 120 or not re.fullmatch(pattern, value, re.ASCII):
            raise RequestError(f'Invalid build target {field}.')
    if any(part in ('.', '..') for part in board.split('/')):
        raise RequestError('Invalid build target board.')
    if not isinstance(args, str) or len(args) > 4096:
        raise RequestError('Invalid build target cmake-args.')
    side, keyboard = '', (shield.split() or [board.split('/')[0].split('@')[0]])[0]
    for value in [*shield.split(), *board.split('/')]:
        match = re.fullmatch(r'(.+)[_-](left|right)', value, re.I)
        if match:
            keyboard, side = match.group(1), match.group(2).lower()
            break
        if value in ('left', 'right'):
            side = value
            break
    if 'settings_reset' in shield.split():
        side, keyboard = '', 'settings_reset'
    default_artifact = re.sub(r'[^A-Za-z0-9_.-]', '_', '-'.join([*shield.split(), board]))[:220] + '-zmk'
    return {'id': str(index), 'board': board, 'shield': shield, 'snippet': snippet, 'cmake-args': args,
            'side': side, 'keyboard': keyboard,
            'artifact-name': artifact or default_artifact}


def keymap_files(source):
    config = config_dir(source)
    return sorted(file.relative_to(source).as_posix() for file in config.rglob('*.keymap')
                  if file.is_file() and file.resolve().is_relative_to(source.resolve()))


def keymap_path(source, relative):
    if relative not in keymap_files(source):
        raise RequestError('Keymap file not found.', 404)
    return safe_path(source, relative)


def keymap_data(path, project_root=None):
    if path.stat().st_size > MAX_KEYMAP:
        raise RequestError('The keymap exceeds 1 MiB.')
    try:
        content = path.read_bytes()
        source = content.decode('utf-8')
    except UnicodeError as error:
        raise RequestError('The keymap must be UTF-8.') from error
    result = {'source': source, 'revision': hashlib.sha256(content).hexdigest(), **describe(source)}
    result['requiredFeatures'] = required_features(source)
    if project_root is not None:
        result['physicalLayouts'] = project_layouts(project_root, path, source)
        result['localeKeys'] = locale_keys(project_root, path, source)
        if result.get('conditionalOrder'):
            result['combos'] = {'items': [], 'error': 'Conditional layers can change layer numbers. Edit combos in Source.'}
        elif any(not layer['keys'] for layer in result['layers']):
            result['combos'] = {'items': [], 'error': 'Some key positions cannot be determined. Edit combos in Source.'}
        else:
            result['combos'] = combo_model(source, result['layers'])
        result['conditionalLayers'] = conditional_model(source)
        for index, layer in enumerate(result['layers']):
            layer['sensors'] = describe_sensors(source, index)
        timing = timing_model(source)
        result['timing'] = timing
        result['behaviorCatalog'] = catalog_model(source if timing.get('error') else read_timing(source)[0])
        result['customBehaviors'] = [action for action in custom_behaviors(source)
                                     if action['id'] not in timing.get('keys', {})]
    return result


def project_data(folder):
    source = folder / 'source'
    targets = matrix_rows(source)
    names = keymap_files(source)
    keyboards = list(dict.fromkeys(
        [item['keyboard'] for item in targets if item['side']]
        + [item['keyboard'] for item in targets if not item['side'] and item['keyboard'] != 'settings_reset']
    ))
    build_file = matrix_file(source)
    return {'id': folder.name, **read_json(folder / 'project.json'), 'targets': targets, 'keymaps': names,
            'buildFile': build_file.name if build_file else None,
            'keyboards': keyboards, 'featureConfigs': feature_config_names(targets),
            'hasManifest': (config_dir(source) / 'west.yml').is_file()}


def mounted_build_projects(root, root_name, workspace_mounted=False):
    """List the mounted root and immediate children with build configuration."""
    root = root.resolve()
    if not root.is_dir():
        return []
    projects = []
    seen_manifests = set()
    children = (child for child in root.iterdir() if not child.name.startswith('.') and not child.is_symlink())
    for folder in [root, *sorted(children, key=lambda path: path.name.casefold())]:
        if len(projects) >= 20:
            break
        if not folder.is_dir() or not folder.resolve().is_relative_to(root):
            continue
        manifest = (config_dir(folder) / 'west.yml').resolve()
        matrix = matrix_file(folder) if workspace_mounted else None
        has_manifest = manifest.is_relative_to(root) and manifest.is_file()
        if has_manifest and manifest in seen_manifests:
            continue
        if has_manifest or (matrix and matrix.resolve().is_relative_to(root)):
            projects.append({'name': root_name if folder == root else folder.name,
                             'location': folder.relative_to(root).as_posix()})
            if has_manifest:
                seen_manifests.add(manifest)
    return projects
