"""Run desktop firmware jobs in an isolated Linux build container."""
from pathlib import Path
import shutil
import subprocess
from threading import Event
import time

from builds import Builds
from projects import RequestError, atomic_write, read_json, safe_path, write_json


class DesktopBuilds(Builds):
    image = 'zmk-keymap-builder-runner:desktop-v3'

    def __init__(self, data, docker=None):
        super().__init__(data, None)
        self.docker = str(docker) if docker else shutil.which('docker')
        self.stopping = Event()

    def docker_available(self, *arguments):
        try:
            if not self.docker:
                return False
            return subprocess.run([self.docker, *arguments], stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10).returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def environment(self):
        if not self.docker_available('info'):
            return {'state': 'docker_unavailable', 'message': 'Start Docker Desktop or your Docker engine, then check again.'}
        if not self.docker_available('image', 'inspect', self.image):
            return {'state': 'image_missing', 'message': 'Docker is running. Prepare the ZMK build environment once to build firmware.'}
        if not self.docker_available('run', '--rm', '--network=none', '--entrypoint', 'python3', self.image, '-c',
                                     "import sys; sys.path.insert(0, '/app/server'); import desktop_worker; "
                                     "from source_tools import standard_keycodes; assert 'A' in standard_keycodes()"):
            return {'state': 'image_missing', 'message': 'The build image could not start. Prepare the ZMK build environment again.'}
        return {'state': 'ready', 'message': 'Docker is ready to build firmware.'}

    def prepare(self, context):
        environment = self.environment()
        if environment['state'] == 'ready':
            return environment
        if environment['state'] == 'docker_unavailable':
            raise RequestError(environment['message'])
        if not (context / 'Dockerfile').is_file():
            raise RequestError('The app bundle is missing its build environment. Reinstall the app.')
        try:
            result = subprocess.run([self.docker, 'build', '-t', self.image, str(context)], stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                                    timeout=900)
        except (OSError, subprocess.SubprocessError) as error:
            raise RequestError(f'Could not prepare the ZMK build environment: {error}') from error
        if result.returncode:
            raise RequestError(f'Could not prepare the ZMK build environment. {result.stdout[-750:].strip()}')
        checked = self.environment()
        if checked['state'] != 'ready':
            raise RequestError('The ZMK build image was created but its worker could not start.')
        return checked

    def start(self, *args, **kwargs):
        if not self.docker_available('image', 'inspect', self.image):
            raise RequestError(self.environment()['message'])
        return super().start(*args, **kwargs)

    def stop(self):
        self.stopping.set()
        self.executor.shutdown(wait=True, cancel_futures=True)

    def run(self, folder, job, refresh):
        name = f'zmk-keymap-job-{job["id"]}'
        command = [self.docker, 'run', '--rm', '--name', name, '--init', '--cap-drop=ALL', '--no-healthcheck',
                   '--security-opt=no-new-privileges',
                   '--mount', f'type=bind,source={folder},target=/job',
                   '--mount', f'type=bind,source={folder / "source"},target=/job/source,readonly',
                   '--mount', 'type=volume,source=zmk-keymap-builder-desktop-west,target=/data',
                   self.image, 'python3', '-u', '/app/server/desktop_worker.py']
        if refresh:
            command.append('--refresh')
        log_path = folder / 'build.log'
        try:
            deadline = time.monotonic() + 7200
            with log_path.open('ab') as log, subprocess.Popen(
                    command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT) as process:
                while process.poll() is None:
                    if self.stopping.wait(0.5) or time.monotonic() >= deadline:
                        process.terminate()
                        self.stop_container(name)
                        try:
                            process.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            process.kill()
                        raise RequestError('Build interrupted.' if self.stopping.is_set() else 'Build timed out.')
                if process.returncode:
                    raise RequestError(f'Docker build worker exited with status {process.returncode}. See the build log.')
            if read_json(safe_path(folder, 'job.json'))['state'] in ('queued', 'running'):
                raise RequestError('The build worker stopped before reporting a result.')
        except (OSError, ValueError) as error:
            diagnostic = f'\n{error}\n'.encode()
            try:
                if log_path.is_symlink():
                    atomic_write(log_path, diagnostic)
                else:
                    with log_path.open('ab') as log:
                        log.write(diagnostic)
            except OSError:
                pass
            try:
                job = read_json(safe_path(folder, 'job.json'))
            except (OSError, ValueError):
                pass
            state = 'interrupted' if self.stopping.is_set() else 'failed'
            job.update(state=state, message=str(error))
            for row in job['targets']:
                if row['state'] in ('queued', 'running'):
                    row.update(state=state, message=str(error))
            write_json(folder / 'job.json', job)
        finally:
            shutil.rmtree(folder / 'source', ignore_errors=True)
            shutil.rmtree(folder / 'build', ignore_errors=True)

    def stop_container(self, name):
        try:
            subprocess.run([self.docker, 'stop', '--time', '2', name], timeout=4,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            pass
