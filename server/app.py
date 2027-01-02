from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
from threading import Lock
from unicodedata import normalize
from urllib.parse import parse_qs, unquote, urlsplit
from uuid import uuid4

from builds import Builds, build_steps, cmake_args
from custom_behaviors import add_custom_behavior, build_custom_binding, custom_behaviors, custom_binding, tap_keycode
from combos import save_combo
from layers import check_conditional_layer_bindings, edit_layer, save_conditional, save_sensors
from behavior_catalog import edit_catalog
from physical_layouts import json_layouts, project_layouts
from source_tools import format_bindings, keymap_warnings, manage_includes, required_features, selected_key_count, source_warnings
from timing import binding_with_timing, definitions, read_timing, refresh_timing, render_timing, save_key_timings, save_timing
from keymap import add_layer, binding_parts, binding_problem, binding_value, check_positions, describe, edit_bindings
from projects import (GITHUB, MAX_KEYMAP, RequestError, add_matrix_target, add_reset_target, atomic_write, config_dir,
                      enable_config_options, feature_config_names, target,
                      copy_source, keymap_data, keymap_path, matrix_file, project_data, read_json,
                      mounted_build_projects, remove_reset_target, remove_tree, safe_path, write_json)
from source_syntax import check_source

DATA = Path(os.environ.get('ZMK_DATA', '/data')).resolve()
SOURCES = Path(os.environ.get('ZMK_SOURCES', '/sources')).resolve()
WEB = Path(os.environ.get('ZMK_WEB', '/app/web')).resolve()
WEST = Path('/firmware') if os.environ.get('ZMK_MOUNTED_WEST') == '1' else None
OUTPUT = Path('/output') if os.environ.get('ZMK_HOST_OUTPUT') == '1' else None
PORT = int(os.environ.get('ZMK_PORT', '8080'))
ID = r'[a-f0-9]{32}'
PROJECT = re.compile(rf'/api/projects/({ID})(?:/(keymap(?:/validate)?|builds|build-config|feature-config|reset-target))?')
JOB = re.compile(rf'/api/builds/({ID})(?:/(log|download/([\w.-]{{1,250}})))?', re.ASCII)
LOCK = Lock()


def body_string(data, field):
    value = data.get(field)
    if not isinstance(value, str):
        raise RequestError(f'Expected text for {field}.')
    return value


def source_content(source):
    content = source.encode('utf-8')
    if len(content) > MAX_KEYMAP or not source.strip():
        raise RequestError('Enter a nonempty keymap under 1 MiB.')
    return content


class InvalidSource(RequestError):
    def __init__(self, issues):
        super().__init__('Fix the source syntax before applying it.', 422)
        self.issues = issues


class ConfirmKeymap(RequestError):
    def __init__(self, warnings):
        super().__init__('Review the keymap warnings before saving.', 422)
        self.warnings = warnings


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.handle_route('GET')

    def do_POST(self):
        self.handle_route('POST')

    def do_PUT(self):
        self.handle_route('PUT')

    def do_DELETE(self):
        self.handle_route('DELETE')

    def handle_route(self, method):
        try:
            host = self.headers.get('Host', '')
            if not re.fullmatch(r'(?:localhost|127\.0\.0\.1|\[::1\])(?::\d{1,5})?', host):
                raise RequestError('Open the app using localhost.', 403)
            if method != 'GET':
                origin = self.headers.get('Origin')
                if origin and origin != f'http://{host}':
                    raise RequestError('Cross-origin requests are unavailable.', 403)
            url = urlsplit(self.path)
            path = unquote(url.path)
            if path.startswith('/api/'):
                result, status = self.api(method, path, parse_qs(url.query))
                if status:
                    self.json(result, status)
            elif method == 'GET':
                self.web(path)
            else:
                raise RequestError('Route not found.', 404)
        except InvalidSource as error:
            self.json({'error': str(error), 'diagnostics': error.issues}, error.status)
        except ConfirmKeymap as error:
            self.json({'error': str(error), 'warnings': error.warnings}, error.status)
        except RequestError as error:
            self.json({'error': str(error)}, error.status)
        except (ValueError, UnicodeError) as error:
            self.json({'error': str(error)}, 400)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except OSError as error:
            self.log_error(str(error))
            self.json({'error': 'A file operation failed. Check the container log.'}, 500)

    def web(self, path):
        if path == '/healthz':
            self.respond(b'ok\n', 'text/plain')
            return
        file = safe_path(WEB, path.lstrip('/'))
        if path == '/' or (path.count('/') == 1 and '.' not in path):
            file = WEB / 'index.html'
        if not file.is_file():
            raise RequestError('Page not found.', 404)
        self.file(file)

    def api(self, method, path, query):
        if path == '/api/projects':
            if method == 'GET':
                projects = [dict(id=file.parent.name, **read_json(file))
                            for file in (DATA / 'projects').glob('*/project.json') if re.fullmatch(ID, file.parent.name)]
                mounted = mounted_build_projects(SOURCES, os.environ.get('ZMK_SOURCE_NAME', 'Mounted project'), WEST is not None)
                return {'projects': sorted(projects, key=lambda project: project['name'].casefold()), 'mountedProjects': mounted,
                        'localMounted': SOURCES.is_dir(), 'workspaceMounted': WEST is not None}, 200
            if method == 'POST':
                return self.import_project(self.payload()), 201
        match = PROJECT.fullmatch(path)
        if match:
            folder = DATA / 'projects' / match[1]
            if not (folder / 'project.json').is_file():
                raise RequestError('Project not found.', 404)
            if not match[2] and method == 'GET':
                return project_data(folder), 200
            if match[2] == 'reset-target' and method == 'POST':
                board = body_string(self.payload(), 'board').strip()
                with LOCK:
                    row, added = add_reset_target(folder / 'source', board)
                    return {'project': project_data(folder), 'targetId': row['id'], 'added': added}, 200
            if match[2] == 'reset-target' and method == 'DELETE':
                with LOCK:
                    remove_reset_target(folder / 'source', query.get('target', [''])[0], query.get('board', [''])[0])
                    return project_data(folder), 200
            if match[2] == 'build-config' and method == 'GET':
                path = matrix_file(folder / 'source')
                if not path:
                    raise RequestError('Build config not found.', 404)
                self.file(path, download=True)
                return None, None
            if match[2] == 'build-config' and method == 'POST':
                data = self.payload()
                fields = {name: data[name] for name in ('board', 'shield', 'snippet', 'cmake-args', 'artifact-name')
                          if data.get(name) not in ('', None)}
                cmake_args(target(fields, 'preview'))
                with LOCK:
                    row, added = add_matrix_target(folder / 'source', fields)
                    return {'project': project_data(folder), 'targetId': row['id'], 'added': added}, 200
            if match[2] == 'feature-config' and method == 'POST':
                data = self.payload()
                source = folder / 'source'
                with LOCK:
                    name = body_string(data, 'config')
                    if name not in feature_config_names(project_data(folder)['targets']):
                        raise RequestError('Choose a project .conf file.')
                    path = keymap_path(source, body_string(data, 'file'))
                    model = keymap_data(path)
                    if model['revision'] != data.get('revision'):
                        raise RequestError('The keymap changed. Reload it before updating its configuration.', 409)
                    options = required_features(model['source'])
                    if not options:
                        raise RequestError('This keymap does not request any of the supported features.')
                    enable_config_options(source, name, options)
                    return {'file': (config_dir(source) / name).relative_to(source).as_posix(), 'options': options}, 200
            if match[2] == 'keymap/validate' and method == 'POST':
                relative = query.get('file', [''])[0]
                root = folder / 'source'
                path = keymap_path(root, relative)
                content = source_content(body_string(self.payload(), 'source'))
                edited = content.decode()
                count = selected_key_count(project_layouts(root, path, edited))
                return {'diagnostics': check_source(content), 'warnings': source_warnings(edited, root, path, count)}, 200
            if match[2] == 'keymap':
                relative = query.get('file', [''])[0]
                if method == 'GET':
                    source = folder / 'source'
                    return keymap_data(keymap_path(source, relative), source), 200
                if method in ('PUT', 'POST'):
                    return self.save_keymap(folder, relative, self.payload(), method == 'POST'), 200
            if match[2] == 'builds':
                if method == 'GET':
                    items = sorted(BUILDS.jobs.glob('*/job.json'), key=lambda f: f.stat().st_mtime, reverse=True)
                    jobs = [job for file in items if not file.is_symlink() and not file.parent.is_symlink() and
                            (job := read_json(file))['project'] == folder.name]
                    for job in jobs[:20]:
                        if job['state'] in ('queued', 'running'):
                            log = safe_path(BUILDS.jobs / job['id'], 'build.log')
                            job['steps'] = build_steps(job, log.read_text('utf-8', 'replace') if log.is_file() else '')
                    return jobs[:20], 200
                if method == 'POST':
                    return self.start_build(folder, self.payload()), 202
        match = JOB.fullmatch(path)
        if match and method == 'GET':
            folder = safe_path(BUILDS.jobs, match[1])
            record = safe_path(folder, 'job.json')
            if not record.is_file():
                raise RequestError('Build not found.', 404)
            job = read_json(record)
            if match[2] == 'log':
                log = safe_path(folder, 'build.log')
                tail = b''
                if log.is_file():
                    with log.open('rb') as stream:
                        stream.seek(max(0, log.stat().st_size - 65536))
                        tail = stream.read(65536)
                return {'log': tail.decode('utf-8', errors='replace')}, 200
            if match[3]:
                if not any(match[3] in row['files'] for row in job['targets']):
                    raise RequestError('Firmware not found.', 404)
                self.file(safe_path(folder, f'firmware/{match[3]}'), download=True)
                return None, None
            return job, 200
        raise RequestError('Route not found.', 404)

    def import_project(self, data, *, chosen_folder=None):
        kind = data.get('kind')
        temp = DATA / 'projects' / f'.import-{uuid4().hex}'
        source = temp / 'source'
        temp.mkdir()
        skipped = []
        try:
            if kind == 'github':
                url = body_string(data, 'location').strip()
                match = GITHUB.fullmatch(url)
                if not match or any(part in ('.', '..') for part in match.groups()):
                    raise RequestError('Use a public GitHub repository URL, for example https://github.com/owner/repo.')
                ref = data.get('ref', '').strip() if isinstance(data.get('ref', ''), str) else ''
                if ref and not re.fullmatch(r'[A-Za-z0-9_][\w./-]{0,199}', ref, flags=re.ASCII):
                    raise RequestError('Enter a GitHub branch or tag.')
                cmd = ['git', 'clone', '--depth', '1', '--config', 'core.autocrlf=false']
                if ref:
                    cmd.extend(['--branch', ref])
                repository = '/'.join(match.groups())
                cmd.extend(['--', f'https://github.com/{repository}.git', str(source)])
                try:
                    subprocess.run(cmd, check=True, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', **self.git_environment()},
                                   capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
                except FileNotFoundError:
                    raise RequestError('Git was not found. Install Git, restart the app, then import the project again.') from None
                except subprocess.CalledProcessError as error:
                    raise RequestError(f'GitHub import failed: {error.stderr.strip()[-800:]}') from None
                except subprocess.TimeoutExpired:
                    raise RequestError('The GitHub import timed out.') from None
                # Copy through the same source checks as a mounted project.
                clone = temp / 'clone'
                source.rename(clone)
                skipped = copy_source(clone, source)
                remove_tree(clone)
                metadata = {'name': match[2], 'kind': kind, 'location': repository, 'ref': ref}
            elif kind == 'local':
                if chosen_folder is None:
                    if not SOURCES.is_dir():
                        raise RequestError('Mount a local project with ./devrun.sh --source FOLDER.')
                    relative = body_string(data, 'location').strip() or '.'
                    origin = safe_path(SOURCES, relative)
                else:
                    origin = Path(chosen_folder).resolve()
                    relative = origin.name
                if not origin.is_dir():
                    raise RequestError('The mounted project folder was not found.', 404)
                skipped = copy_source(origin, source)
                metadata = {'name': origin.name if origin != SOURCES else os.environ.get('ZMK_SOURCE_NAME', 'Mounted project'),
                            'kind': kind, 'location': relative}
            elif kind == 'standalone':
                name = normalize('NFC', body_string(data, 'name'))
                if not re.fullmatch(r'[^\W_][\w .-]{0,95}\.keymap', name) or len(name.encode('utf-8')) > 255:
                    raise RequestError('Enter a filename such as corne.keymap.')
                content = source_content(body_string(data, 'source'))
                issues = check_source(content)
                if issues:
                    raise InvalidSource(issues)
                source.mkdir()
                atomic_write(source / name, content)
                metadata = {'name': name.removesuffix('.keymap'), 'kind': kind}
                if data.get('origin') in ('demo', 'clipboard', 'file'):
                    metadata['origin'] = data['origin']
            else:
                raise RequestError('Choose GitHub or a mounted local folder.')
            write_json(temp / 'project.json', metadata)
            project = project_data(temp)
            if not (project['keymaps'] or project['targets'] or project['hasManifest']):
                raise RequestError('No ZMK keymaps, build matrix or west manifest were found in this folder.')
            final = DATA / 'projects' / uuid4().hex
            temp.rename(final)
            project['id'] = final.name
            return {**project, 'skippedLinks': skipped}
        finally:
            shutil.rmtree(temp, ignore_errors=True)

    def save_keymap(self, folder, relative, data, create):
        source = folder / 'source'
        action = data.get('action')
        with LOCK:
            if create:
                name = body_string(data, 'name')
                if not re.fullmatch(r'[A-Za-z0-9][\w.-]{0,95}\.keymap', name, re.ASCII):
                    raise RequestError('Enter a filename such as corne.keymap.')
                path = config_dir(source) / name
                if path.exists() or path.is_symlink():
                    raise RequestError('A keymap with that name already exists.', 409)
                edited = body_string(data, 'source')
            else:
                path = keymap_path(source, relative)
                current = keymap_data(path)
                if data.get('revision') != current['revision']:
                    raise RequestError('The keymap changed. Reopen the file to load the saved version.', 409)
                if action == 'layout-json':
                    document = data.get('layout')
                    if not all(len(keys) in {len(layer['keys']) for layer in current['layers']}
                               for _, keys in json_layouts(document)):
                        raise RequestError('The JSON key count must match a keymap layer.')
                    layout_content = json.dumps(document, ensure_ascii=False, separators=(',', ':')).encode()
                    if len(layout_content) > MAX_KEYMAP:
                        raise RequestError('Choose a layout under 1 MiB.')
                    atomic_write(path.with_suffix('.zmk-vial-layout.json'), layout_content)
                    return {'file': relative, **keymap_data(path, source)}
                if action in ('binding', 'assign-behavior', 'bulk-binding', 'bulk-assign-behavior'):
                    layer = data.get('layer')
                    if type(layer) is not int or not 0 <= layer < len(current['layers']):
                        raise RequestError('Choose an available layer and key position.')
                    keys = data.get('keys') if action.startswith('bulk-') else [data.get('key')]
                    old = current['layers'][layer]['keys']
                    check_positions(keys, len(old))
                    _, _, overrides = read_timing(current['source'])
                    if action == 'bulk-binding' and data.get('keepTap') is True:
                        ref, *args = binding_parts(binding_value(body_string(data, 'binding')))
                        if ref != '&mt' or not 1 <= len(args) <= 2:
                            raise RequestError('Enter &mt with a hold keycode to keep the selected keys’ taps.')
                        actions = {item['id']: item for item in custom_behaviors(current['source'])}
                        replacements = {}
                        for key in keys:
                            code = tap_keycode(old[key], actions)
                            if not code:
                                raise RequestError('Every selected key must have a tap keycode.')
                            replacements[key] = binding_with_timing(overrides, old[key], f'&mt {args[0]} {code}')
                    elif action == 'bulk-assign-behavior' and data.get('keepTap') is True:
                        identifier = body_string(data, 'behavior')
                        actions = {item['id']: item for item in custom_behaviors(current['source'])}
                        behavior = actions.get(identifier, {})
                        slot = 'key' if behavior.get('kind') == 'auto-shift' else 'tap'
                        if slot == 'tap' and (behavior.get('kind') != 'hold-tap' or behavior.get('tap') != 'kp'):
                            raise RequestError('Choose a custom behavior that taps a keycode.')
                        values = data.get('values')
                        if not isinstance(values, dict):
                            raise RequestError('Enter the custom behavior options.')
                        replacements = {}
                        for key in keys:
                            code = tap_keycode(old[key], actions)
                            if not code:
                                raise RequestError('Every selected key must have a tap keycode.')
                            binding = build_custom_binding(behavior, {**values, slot: code}, len(current['layers']))
                            replacements[key] = binding_with_timing(overrides, old[key], binding)
                    else:
                        binding = binding_value(custom_binding(current['source'], body_string(data, 'behavior'),
                                                               data.get('values'), len(current['layers']))
                                                if action.endswith('assign-behavior') else body_string(data, 'binding'))
                        issue = binding_problem(binding, None if current.get('conditionalOrder') else len(current['layers']))
                        if issue:
                            positions = ', '.join(str(key + 1) for key in keys)
                            raise RequestError(f'{current["layers"][layer]["label"]}, key(s) {positions}: {issue}')
                        replacements = {key: binding_with_timing(overrides, old[key], binding) for key in keys}
                    if current.get('conditionalOrder'):
                        check_conditional_layer_bindings(current['source'], replacements.values())
                    edited = refresh_timing(edit_bindings(current['source'], layer, replacements))
                elif action == 'layer':
                    edited = add_layer(current['source'], body_string(data, 'name'))
                elif action == 'edit-layer':
                    edited = edit_layer(current['source'], data.get('layer'), data.get('operation'), data.get('value'))
                elif action == 'sensor-bindings':
                    edited = save_sensors(current['source'], data.get('layer'), data.get('bindings'))
                elif action in ('save-conditional', 'remove-conditional'):
                    if current.get('conditionalOrder'):
                        raise RequestError('Conditional layers can change layer numbers. Edit layer rules in Source.')
                    edited = save_conditional(current['source'], len(current['layers']), data.get('rule'),
                                              data.get('previous'), remove=action == 'remove-conditional')
                elif action == 'custom-behavior':
                    edited, _ = add_custom_behavior(current['source'], data.get('behavior'))
                    edited = refresh_timing(edited)
                elif action == 'behavior-properties':
                    bare, defaults, overrides = read_timing(current['source'])
                    edited = edit_catalog(bare, data.get('operation'), data.get('behavior'))
                    edited = render_timing(edited, defaults, overrides, definitions(edited))
                elif action in ('save-combo', 'remove-combo'):
                    if current.get('conditionalOrder') or any(not layer['keys'] for layer in current['layers']):
                        raise RequestError('Layer numbers or key positions depend on preprocessing. Edit combos in Source.')
                    spec = data.get('combo')
                    if action == 'save-combo' and data.get('behavior') is not None and isinstance(spec, dict):
                        binding = custom_binding(current['source'], body_string(data, 'behavior'),
                                                 data.get('values'), len(current['layers']))
                        spec = {**spec, 'binding': binding}
                    edited = save_combo(current['source'], current['layers'], spec, data.get('previous'),
                                        remove=action == 'remove-combo')
                elif action == 'timing-defaults':
                    edited = save_timing(current['source'], data.get('values'))
                elif action == 'key-timing':
                    if type(data.get('layer')) is not int or type(data.get('key')) is not int:
                        raise RequestError('Choose a layer and key position.')
                    edited = save_timing(current['source'], data.get('values'), data['layer'], data['key'])
                elif action == 'bulk-key-timing':
                    reset = data.get('reset') is True
                    edited = save_key_timings(current['source'], data.get('layer'), data.get('keys'),
                                              {} if reset else data.get('values'), merge=not reset)
                elif action == 'format-source':
                    edited = format_bindings(current['source'], data.get('columns', 12), data.get('rowEnds'))
                elif action == 'source-includes':
                    edited = manage_includes(current['source'], cleanup=True)
                else:
                    edited = body_string(data, 'source')
            if action in ('binding', 'assign-behavior', 'bulk-binding', 'bulk-assign-behavior', 'save-combo',
                          'sensor-bindings', 'custom-behavior', 'behavior-properties', 'edit-layer'):
                edited = manage_includes(edited)
            content = source_content(edited)
            issues = check_source(content)
            if issues:
                raise InvalidSource(issues)
            if action == 'format-source' and data.get('preview') is True:
                return {'source': edited}
            if not create and action in ('binding', 'assign-behavior', 'bulk-binding', 'bulk-assign-behavior', 'layer'):
                visual = describe(edited)
                if problem := visual.get('visualError'):
                    raise RequestError(problem)
                if action != 'layer':
                    updated = visual['layers'][layer]
                    if updated.get('visualError') or len(updated['keys']) != len(old) or any(
                            key in updated.get('protectedKeys', {}) for key in keys):
                        raise RequestError('The replacement would make these key positions ambiguous. Edit it in Source.')
            if action is None or action in ('binding', 'assign-behavior', 'bulk-binding', 'bulk-assign-behavior', 'edit-layer',
                                            'save-combo', 'behavior-properties', 'custom-behavior'):
                count = selected_key_count(project_layouts(source, path, edited)) if action is None else None
                warnings = keymap_warnings(edited, source, path, count)
                if action is not None:
                    previous = set(keymap_warnings(current['source'], source, path))
                    warnings = [warning for warning in warnings if warning not in previous]
                if warnings and data.get('acceptWarnings') is not True:
                    raise ConfirmKeymap(warnings[:15])
            atomic_write(path, content)
            return {'file': path.relative_to(source).as_posix(), **keymap_data(path, source),
                    'validationWarnings': warnings[:15] if action is None else []}

    def git_environment(self):
        return {}

    def start_build(self, folder, data):
        with LOCK:
            source = folder / 'source'
            project = project_data(folder)
            relative = body_string({'file': '', **data}, 'file')
            if relative:
                path = keymap_path(source, relative)
                if data.get('revision') != keymap_data(path)['revision']:
                    raise RequestError('The keymap changed. Reopen the file before building.', 409)
            return BUILDS.start(BUILDS.jobs / uuid4().hex, source, project, relative,
                                data.get('targets', []), data.get('manual', []), data.get('refresh') is True,
                                **self.build_options(data))

    def build_options(self, data):
        return {}

    def payload(self):
        if self.headers.get_content_type() != 'application/json':
            raise RequestError('Send application/json.', 415)
        length = int(self.headers.get('Content-Length', '0'))
        if length <= 0 or length > MAX_KEYMAP * 6 + 65536:
            raise RequestError('Request body is missing or too large.', 413)
        data = json.loads(self.rfile.read(length))
        if not isinstance(data, dict):
            raise RequestError('Expected a JSON object.')
        return data

    def headers_for(self, status, mime, length):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(length))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')

    def respond(self, content, mime, status=HTTPStatus.OK):
        self.headers_for(status, mime, len(content))
        self.end_headers()
        self.wfile.write(content)

    def json(self, data, status=HTTPStatus.OK):
        self.respond(json.dumps(data, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8', status)

    def file(self, path, download=False):
        mime = 'application/octet-stream' if download else mimetypes.guess_type(path.name)[0]
        with path.open('rb') as stream:
            self.headers_for(200, mime or 'application/octet-stream', os.fstat(stream.fileno()).st_size)
            if download:
                self.send_header('Content-Disposition', f'attachment; filename="{path.name}"')
            self.end_headers()
            shutil.copyfileobj(stream, self.wfile)


if __name__ == '__main__':
    (DATA / 'projects').mkdir(parents=True, exist_ok=True)
    if WEST and not (WEST / '.west' / 'config').is_file():
        raise SystemExit('The mounted firmware workspace must contain .west/config. Run west init and west update first.')
    BUILDS = Builds(DATA, OUTPUT, WEST)
    ThreadingHTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
