from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import time

from projects import RequestError, config_dir, copy_source, keymap_data, keymap_path, read_json, target, write_json
from source_tools import binding_issues, keymap_warnings, selected_key_count


def is_reset_target(row):
    return row['board'] == 'settings_reset' or 'settings_reset' in row['shield'].split()


def missing_features(config, features):
    enabled = set(config.read_text(encoding='utf-8').splitlines()) if config.is_file() else set()
    return [option for option in features if f'{option}=y' not in enabled]


def command(args, cwd, log, timeout, extra_env=None, *, stop=None):
    if stop is not None and stop.is_set():
        raise RequestError('Build interrupted.')
    log.write(('\n$ ' + shlex.join(str(arg) for arg in args) + '\n').encode())
    log.flush()
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', **(extra_env or {})}
    with subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                          start_new_session=True) as process:
        try:
            if stop is None:
                code = process.wait(timeout=timeout)
            else:
                deadline = time.monotonic() + timeout
                while (code := process.poll()) is None:
                    if stop.wait(0.25):
                        raise RequestError('Build interrupted.')
                    if time.monotonic() >= deadline:
                        raise subprocess.TimeoutExpired(args, timeout)
        except (subprocess.TimeoutExpired, RequestError) as error:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            if isinstance(error, subprocess.TimeoutExpired):
                raise RequestError(f'Timed out running {args[0]} after {timeout // 60} min.') from None
            raise
        if code:
            raise RequestError(f'{args[0]} exited with status {code}. See the build log.')


def build_steps(job, log):
    """Describe a queued or running job from its record and build log."""
    current = re.split(r'^\$ ', log, flags=re.M)[-1]
    rows = job['targets']
    preparing = job['state'] == 'running' and all(row['state'] == 'queued' for row in rows)
    first = {'label': 'Prepare ZMK sources',
             'state': 'active' if preparing else 'pending' if job['state'] == 'queued' else 'done'}
    if preparing:
        repositories = re.findall(r'^=== updating (\S+)', current, re.M)
        if repositories:
            first['detail'] = f'Fetching {repositories[-1]} · repository {len(repositories)}'
        elif ' -m pip ' in current.partition('\n')[0]:
            first['detail'] = 'Installing Python packages'
        else:
            first['detail'] = 'Setting up the workspace'
    steps = [first]
    for row in rows:
        state = {'queued': 'pending', 'running': 'active', 'succeeded': 'done'}.get(row['state'], 'failed')
        step = {'label': ' · '.join(filter(None, (row['side'].capitalize(), row['shield'] or row['board']))), 'state': state}
        if state == 'active':
            step['detail'] = 'Configuring'
            counts = re.findall(r'^\[(\d+)/(\d+)\]', current, re.M)
            if counts and current.startswith('west build') and int(counts[-1][1]):
                done, total = map(int, counts[-1])
                step.update(detail=f'Compiling {done} of {total}', percent=min(100, done * 100 // total))
        steps.append(step)
    return steps


def manifest_hash(config):
    checksum = hashlib.sha256()
    for file in sorted(config.rglob('*')):
        if file.is_file() and file.suffix in ('.yaml', '.yml'):
            checksum.update(str(file.relative_to(config)).encode())
            checksum.update(b'\0')
            checksum.update(hashlib.sha256(file.read_bytes()).digest())
    return checksum.hexdigest()


def cmake_args(target_row):
    args = shlex.split(target_row['cmake-args'])
    reserved = {'ZMK_CONFIG', 'KEYMAP_FILE', 'SHIELD', 'ZMK_EXTRA_MODULES', 'DTC_OVERLAY_FILE',
                'BOARD', 'Zephyr_DIR', 'ZEPHYR_BASE', 'USER_CACHE_DIR'}
    for arg in args:
        if not arg.startswith('-D') or '=' not in arg or arg[2:].split('=', 1)[0].split(':', 1)[0] in reserved:
            raise RequestError('Matrix cmake-args must use -DNAME=value without replacing managed build settings.')
    return args


class Builds:
    def __init__(self, data, output, mounted_workspace=None):
        self.jobs = data / 'jobs'
        self.cache = data / 'west'
        self.output = output
        self.mounted_workspace = mounted_workspace
        self.jobs.mkdir(exist_ok=True)
        self.cache.mkdir(exist_ok=True)
        self.zephyr_cache = self.cache / '.zephyr-cache'
        self.zephyr_cache.mkdir(exist_ok=True)
        self.executor = ThreadPoolExecutor(max_workers=1)
        for file in self.jobs.glob('*/job.json'):
            job = read_json(file)
            if job['state'] in ('queued', 'running'):
                job.update(state='interrupted', message='The server stopped before this build finished.')
                for row in job['targets']:
                    if row['state'] in ('queued', 'running'):
                        row['state'] = 'interrupted'
                write_json(file, job)
                shutil.rmtree(file.parent / 'source', ignore_errors=True)
                shutil.rmtree(file.parent / 'build', ignore_errors=True)
                (file.parent / 'west.config').unlink(missing_ok=True)

    def start(self, folder, source, project, relative, selected, manual, refresh, *, backend=None):
        if not project['hasManifest'] and not self.mounted_workspace:
            raise RequestError('Building requires a west.yml in the config folder or project root.')
        if not isinstance(selected, list) or not all(isinstance(id_, str) for id_ in selected):
            raise RequestError('Choose the targets to build.')
        selected = set(selected)
        rows = [row.copy() for row in project['targets'] if row['id'] in selected]
        if len(rows) != len(selected):
            raise RequestError('A selected build target is unavailable.')
        if not isinstance(manual, list) or len(manual) > 8:
            raise RequestError('Provide up to eight manual build targets.')
        rows.extend(target(row, f'manual-{index}') for index, row in enumerate(manual))
        if not rows:
            raise RequestError('Select or add at least one build target.')
        if len(rows) > 16:
            raise RequestError('Build up to 16 targets at a time.')
        if relative and any(not is_reset_target(row) for row in rows):
            model = keymap_data(keymap_path(source, relative), source)
            issues = binding_issues(model['layers'], selected_key_count(model['physicalLayouts']),
                                    conditional_order=model.get('conditionalOrder', False))
            if issues:
                raise RequestError(issues[0])
            different_counts = len({len(layer['keys']) for layer in model['layers'] if not layer.get('visualError')}) > 1
            for row in rows:
                if not is_reset_target(row):
                    row['requiredFeatures'] = model['requiredFeatures']
                    if different_counts:
                        row['warnings'] = ['Layers have different binding counts. Check the keyboard’s key positions before flashing.']
        for row in rows:
            cmake_args(row)
            row.update(state='queued', files=[])
        folder.mkdir()
        try:
            copy_source(source, folder / 'source')
            job = {'id': folder.name, 'project': project['id'], 'keymap': relative,
                   'state': 'queued', 'startedAt': time.time(), 'targets': rows}
            if backend:
                job['backend'] = backend
            write_json(folder / 'job.json', job)
            self.executor.submit(self.run, folder, deepcopy(job), refresh)
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        return job

    run_command = staticmethod(command)

    def workspace(self, config, log, refresh, west_env):
        if self.mounted_workspace:
            return self.mounted_workspace
        workspace = self.cache / manifest_hash(config)
        ready = workspace / '.west-ready'
        if refresh or not ready.is_file():
            ready.unlink(missing_ok=True)
            workspace.mkdir(exist_ok=True)
            manifest = workspace / 'manifest'
            if not (workspace / '.west' / 'config').is_file():
                shutil.rmtree(workspace / '.west', ignore_errors=True)
                shutil.rmtree(manifest, ignore_errors=True)
                shutil.copytree(config, manifest, symlinks=True)
                self.run_command(['west', 'init', '-l', manifest], workspace, log, 120, west_env)
            self.run_command(['west', 'update', '--fetch-opt=--filter=tree:0'], workspace, log, 2400, west_env)
            ready.touch()
        return workspace

    def run(self, folder, job, refresh, work_dir=None):
        def save():
            write_json(folder / 'job.json', job)

        source = folder / 'source'
        work_source = source
        job['state'] = 'running'
        save()
        with (folder / 'build.log').open('ab') as log:
            try:
                if work_dir is not None:
                    work_dir.mkdir(parents=True)
                    work_source = work_dir / 'source'
                    shutil.move(source, work_source)
                config = config_dir(work_source)
                west_env = self.west_environment()
                workspace = self.workspace(config, log, refresh, west_env)
                if self.mounted_workspace:
                    local_config = folder / 'west.config'
                    shutil.copyfile(workspace / '.west' / 'config', local_config)
                    west_env['WEST_CONFIG_LOCAL'] = str(local_config)
                env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', **west_env}
                paths = subprocess.check_output(
                    ['west', 'list', '-f', '{abspath}', 'zmk', 'zephyr'], cwd=workspace, env=env,
                    stderr=log, text=True, timeout=120
                ).splitlines()
                zmk, zephyr = map(Path, paths)
                if not (zmk / 'app' / 'CMakeLists.txt').is_file():
                    raise RequestError('The west manifest must provide the ZMK application as the zmk project.')
                if not (zephyr / 'share' / 'zephyr-package' / 'cmake' / 'ZephyrConfig.cmake').is_file():
                    raise RequestError('The west workspace does not contain a complete Zephyr checkout.')
                west_env = self.target_environment(workspace, zephyr, log, west_env)
                for row in job['targets']:
                    row['state'] = 'running'
                    save()
                    try:
                        self.build_target(folder, work_source, config, workspace, zmk, zephyr,
                                          job['keymap'], row, log, west_env)
                        row['state'] = 'succeeded'
                    except (OSError, ValueError, subprocess.SubprocessError) as error:
                        row.update(state='failed', message=row.get('diagnostic') or str(error))
                        if job['keymap'] and not is_reset_target(row):
                            path = keymap_path(work_source, job['keymap'])
                            hints = keymap_warnings(path.read_text(encoding='utf-8'), work_source, path)
                            if hints:
                                row.setdefault('warnings', []).extend(hints[:5])
                    save()
                count = sum(row['state'] == 'succeeded' for row in job['targets'])
                job['state'] = 'succeeded' if count == len(job['targets']) else 'partial' if count else 'failed'
            except Exception as error:
                job.update(state='failed', message=str(error))
                for row in job['targets']:
                    if row['state'] in ('running', 'queued'):
                        row.update(state='failed', message=str(error))
            finally:
                shutil.rmtree(source, ignore_errors=True)
                shutil.rmtree(folder / 'build', ignore_errors=True)
                if work_source != source:
                    shutil.rmtree(work_source.parent, ignore_errors=True)
                (folder / 'west.config').unlink(missing_ok=True)
                save()

    def west_environment(self):
        return {}

    def target_environment(self, workspace, zephyr, log, west_env):
        return west_env

    def build_target(self, folder, source, config, workspace, zmk, zephyr, relative, row, log, west_env):
        build_dir = source.parent / 'build' / row['id']
        args = ['west', 'build', '-s', zmk / 'app', '-d', build_dir, '-b', row['board']]
        for snippet in row['snippet'].split():
            args.extend(['-S', snippet])
        args.extend(['--', f'-DZephyr_DIR={zephyr / "share" / "zephyr-package" / "cmake"}',
                     f'-DUSER_CACHE_DIR={self.zephyr_cache}', f'-DZMK_CONFIG={config}'])
        if row['shield']:
            args.append(f"-DSHIELD={row['shield']}")
        if (source / 'zephyr' / 'module.yml').is_file():
            args.append(f'-DZMK_EXTRA_MODULES={source}')
        if relative and not is_reset_target(row):
            args.append(f'-DKEYMAP_FILE={source / relative}')
        args.extend(cmake_args(row))
        start = log.tell()
        try:
            self.run_command(args, workspace, log, 1800, {**west_env, 'ZEPHYR_BASE': str(zephyr)})
        except RequestError:
            with (folder / 'build.log').open('rb') as output:
                output.seek(start)
                for line in output:
                    message = line.decode('utf-8', errors='replace').strip()
                    lower = message.lower()
                    if 'devicetree error:' in lower or 'fatal error:' in lower or ': error:' in lower:
                        row['diagnostic'] = message[:350]
                        break
            raise
        features = row.get('requiredFeatures', [])
        config_file = build_dir / 'zephyr' / '.config'
        if features and config_file.is_file():
            missing = missing_features(config_file, features)
            if missing:
                options = ', '.join(f'{option}=y' for option in missing)
                row.setdefault('warnings', []).append(f'Keymap features may be unavailable on this target. Effective Kconfig is missing {options}.')
        artifact_dir = folder / 'firmware'
        artifact_dir.mkdir(exist_ok=True)
        candidates = [build_dir / 'zephyr' / f'{name}.{ext}'
                      for ext in ('uf2', 'hex', 'bin') for name in ('zmk', 'zephyr')]
        firmware = next((file for file in candidates if file.is_file() and file.stat().st_size), None)
        if not firmware:
            raise RequestError('The build finished without a UF2, HEX or BIN file.')
        base = row['artifact-name']
        name = base + firmware.suffix
        for index in range(1, 17):
            if not (artifact_dir / name).exists():
                break
            name = f'{base}-{index}{firmware.suffix}'
        shutil.copyfile(firmware, artifact_dir / name)
        row['files'].append(name)
        if self.output:
            try:
                host = self.output / folder.name
                host.mkdir(exist_ok=True)
                shutil.copyfile(artifact_dir / name, host / name)
            except OSError as error:
                row['outputWarning'] = f'Host output could not be copied: {error}'
