"""Install and run the Apple Silicon ZMK cross-toolchain in an app-owned cache."""
from hashlib import file_digest, sha256
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import time

from builds import Builds, command
from desktop_builds import DesktopBuilds
from projects import RequestError, read_json


MAMBA_URL = ('https://github.com/mamba-org/micromamba-releases/releases/download/'
             '2.10.0-0/micromamba-osx-arm64')
MAMBA_HASH = 'ac64879196cd2dac613001da3ca6692d50a2ae1610abea22de054de24dae6476'
SDK_URL = 'https://github.com/zephyrproject-rtos/sdk-ng/releases/download'
SDK_VERSIONS = {(3, 5): '0.16.8', (4, 1): '0.17.0'}
SDK_ASSETS = {
    '0.16.8': ('e1432a80ad9ec85dd3fdc5607b981ef66bc93ee383e47cac47527a5debd85361',
               '91986ff78f4de0c401de7fb8cb4094ea6dc5112a9e60c8c757372ac54516baa2'),
    '0.17.0': ('d6dd38ac08d1e3e8d4653a7f03f6f52a704fc9317d8eed6e950e107829f929c4',
               '1168c50a193a7d5b8ee583dad70bd33bbe43903551096f2e4854cd527c415d5c'),
}
COMPILER_SIZES = {'0.16.8': 85438248, '0.17.0': 98951772}
WEST = 'west==1.5.0'
# nanopb imports pkg_resources, which newer setuptools releases no longer include.
SETUPTOOLS = 'setuptools<81'
HOST_PACKAGES = ('python=3.12', 'pip', 'git', 'cmake=3.31', 'ninja', 'gperf', 'dtc')


INSTALL_STEPS = ('Download the installer', 'Install Python, Git and CMake', 'Install west',
                 *(f'Install Zephyr SDK {version}' for version in SDK_ASSETS))


def select_backend(value):
    if value not in ('native', 'docker'):
        raise RequestError('Choose the native or Docker build environment.')
    return value


def sdk_version(zephyr):
    fields = dict(re.findall(r'^(VERSION_MAJOR|VERSION_MINOR)\s*=\s*(\d+)\s*$',
                             (zephyr / 'VERSION').read_text(encoding='utf-8'), re.MULTILINE))
    series = tuple(int(fields.get(name, '0')) for name in ('VERSION_MAJOR', 'VERSION_MINOR'))
    if series not in SDK_VERSIONS:
        major, minor = series
        raise RequestError(f'Native builds do not support Zephyr {major}.{minor} yet. '
                           'Use the Docker build environment for this project.')
    return SDK_VERSIONS[series]


class NativeToolchain:
    def __init__(self, root):
        self.root = root
        self.bin = root / 'host' / 'bin'
        self.ready = root / '.ready'
        self.log = root / 'install.log'
        self.progress = (0, 'Starting', None, 0)

    def sdk(self, version):
        return self.root / f'zephyr-sdk-{version}'

    def compiler(self, version):
        return self.sdk(version) / 'arm-zephyr-eabi' / 'bin' / 'arm-zephyr-eabi-gcc'

    def installed(self):
        tools = [self.bin / name for name in ('python3', 'west', 'git', 'cmake', 'ninja', 'gperf', 'dtc')]
        tools.extend(self.compiler(version) for version in SDK_ASSETS)
        return self.ready.is_file() and all(os.access(path, os.X_OK) for path in tools)

    def env(self):
        cert = str(self.bin.parent / 'ssl' / 'cacert.pem')
        return {'PATH': os.pathsep.join((str(self.bin), '/usr/bin', '/bin', '/usr/sbin', '/sbin')),
                'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
                'WEST_CONFIG_SYSTEM': '/dev/null', 'WEST_CONFIG_GLOBAL': '/dev/null',
                'GIT_SSL_CAINFO': cert, 'PIP_CONFIG_FILE': '/dev/null', 'PYTHONPATH': '',
                'PYTHONNOUSERSITE': '1', 'ZEPHYR_TOOLCHAIN_VARIANT': 'zephyr'}

    def steps(self):
        current, detail, file, size = self.progress
        steps = [{'label': label, 'state': 'done' if index < current else 'active' if index == current else 'pending'}
                 for index, label in enumerate(INSTALL_STEPS)]
        steps[current]['detail'] = detail
        if file and size:
            try:
                received = min(file.stat().st_size, size)
            except OSError:
                received = 0
            steps[current].update(detail=f'{detail} {received / 1e6:.0f} of {size / 1e6:.0f} MB',
                                  percent=received * 100 // size)
        return steps

    def install(self, stop):
        import fcntl  # Not available on Windows, where only Docker builds run.

        self.progress = (0, 'Starting', None, 0)
        self.root.mkdir(parents=True, exist_ok=True)
        with (self.root / '.install-lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RequestError('Another app instance is installing the build tools.') from None
            if self.installed():
                return
            self.ready.unlink(missing_ok=True)
            with self.log.open('wb') as log, TemporaryDirectory(dir=self.root) as temporary:
                stage = Path(temporary)

                def run(args, timeout=900, env=None):
                    command(args, stage, log, timeout, env, stop=stop)

                def download(url, checksum):
                    file = stage / url.rsplit('/', 1)[1]
                    run(['/usr/bin/curl', '--fail', '--silent', '--show-error', '--location', '--retry', '2',
                         '--output', file, url])
                    with file.open('rb') as stream:
                        if file_digest(stream, 'sha256').hexdigest() != checksum:
                            raise RequestError(f'The checksum for {file.name} does not match.')
                    return file

                self.progress = (0, 'Downloading', None, 0)
                mamba = download(MAMBA_URL, MAMBA_HASH)
                mamba.chmod(0o700)
                self.progress = (1, 'Downloading and installing packages', None, 0)
                shutil.rmtree(self.bin.parent, ignore_errors=True)
                run([mamba, '--no-rc', '--root-prefix', stage / 'mamba', 'create', '--yes',
                     '--prefix', self.bin.parent, '--override-channels', '--platform', 'osx-arm64',
                     '-c', 'https://conda.anaconda.org/conda-forge', *HOST_PACKAGES])
                self.progress = (2, 'Downloading and installing packages', None, 0)
                run([self.bin / 'python3', '-m', 'pip', '--isolated', 'install', '--disable-pip-version-check',
                     '--cache-dir', self.root / 'pip', '--index-url', 'https://pypi.org/simple', WEST], env=self.env())

                for index, (version, (sdk_hash, compiler_hash)) in enumerate(SDK_ASSETS.items(), 3):
                    base = f'{SDK_URL}/v{version}'
                    assets = [(f'zephyr-sdk-{version}_macos-aarch64_minimal.tar.xz', sdk_hash, stage),
                              ('toolchain_macos-aarch64_arm-zephyr-eabi.tar.xz', compiler_hash,
                               stage / self.sdk(version).name)]
                    for name, checksum, destination in assets:
                        size = COMPILER_SIZES[version] if checksum == compiler_hash else 0
                        self.progress = (index, 'Downloading', stage / name, size)
                        file = download(f'{base}/{name}', checksum)
                        self.progress = (index, 'Extracting', None, 0)
                        with tarfile.open(file) as archive:
                            archive.extractall(destination, filter='data')
                        file.unlink()
                    shutil.rmtree(self.sdk(version), ignore_errors=True)
                    (stage / self.sdk(version).name).rename(self.sdk(version))
                    run([self.compiler(version), '--version'], env=self.env())
                self.ready.touch()


class MacBuilds(DesktopBuilds):
    def __init__(self, data, cache):
        super().__init__(data)
        self.toolchain = NativeToolchain(cache / 'native-v1')
        self.cache = cache / 'west-native'
        self.cache.mkdir(parents=True, exist_ok=True)
        self.zephyr_cache = self.cache / '.zephyr-cache'
        self.zephyr_cache.mkdir(exist_ok=True)
        self.installation = None
        self.install_error = ''
        self.install_started = 0

    def environment(self, backend='docker'):
        if backend == 'docker':
            return super().environment()
        if (platform.system(), platform.machine()) != ('Darwin', 'arm64'):
            return {'state': 'unsupported', 'message': 'Native builds require an Apple Silicon Mac.'}
        if self.installation and not self.installation.done():
            return {'state': 'installing', 'message': 'Downloading and installing the macOS build tools…',
                    'steps': self.toolchain.steps(), 'startedAt': self.install_started}
        if self.toolchain.installed():
            return {'state': 'ready', 'message': 'The macOS build tools are ready.'}
        return {'state': 'tools_missing', 'message': self.install_error or
                'Install the macOS build tools once to build ARM firmware.'}

    def activity(self):
        if self.installation and not self.installation.done():
            return 'installing'
        active = any(read_json(file)['state'] in ('queued', 'running') for file in self.jobs.glob('*/job.json'))
        return 'building' if active else 'idle'

    def prepare_native(self):
        if self.environment('native')['state'] == 'tools_missing':
            self.install_error = ''
            self.install_started = time.time()
            self.installation = self.executor.submit(self.install_native_tools)
        return self.environment('native')

    def install_native_tools(self):
        try:
            self.toolchain.install(self.stopping)
        except (OSError, ValueError, tarfile.TarError) as error:
            self.install_error = f'Could not install the macOS build tools. {error}'
            if self.toolchain.log.is_file():
                with self.toolchain.log.open('rb') as log:
                    log.seek(max(0, self.toolchain.log.stat().st_size - 600))
                    self.install_error += ' ' + log.read().decode(errors='replace').strip()

    def start(self, *args, backend='docker', **kwargs):
        if select_backend(backend) == 'docker':
            return super().start(*args, backend=backend, **kwargs)
        status = self.environment('native')
        if status['state'] != 'ready':
            raise RequestError(status['message'])
        return Builds.start(self, *args, backend=backend, **kwargs)

    def run(self, folder, job, refresh):
        if job.get('backend') == 'native':
            # Zephyr splits devicetree overlay paths at spaces, including in Application Support.
            return Builds.run(self, folder, job, refresh, self.cache.parent / 'jobs-native' / folder.name)
        return super().run(folder, job, refresh)

    def run_command(self, args, cwd, log, timeout, extra_env=None):
        command(args, cwd, log, timeout, extra_env, stop=self.stopping)

    def west_environment(self):
        return self.toolchain.env()

    def target_environment(self, workspace, zephyr, log, west_env):
        version = sdk_version(zephyr)
        # ZMK Studio targets generate their protocol sources with nanopb.
        requirements = [file for file in (zephyr / 'scripts' / 'requirements-base.txt',
                                          workspace / 'modules' / 'lib' / 'nanopb' / 'extra' / 'requirements.txt')
                        if file.is_file()]
        packages = [WEST, SETUPTOOLS]
        digest = sha256(b''.join(file.read_bytes() for file in requirements) + ' '.join(packages).encode()).hexdigest()
        venv = workspace / f'.venv-{digest[:16]}'
        ready = venv / '.ready'
        python = venv / 'bin' / 'python3'
        env = {**west_env, 'PATH': os.pathsep.join((str(venv / 'bin'), west_env['PATH'])),
               'VIRTUAL_ENV': str(venv), 'ZEPHYR_SDK_INSTALL_DIR': str(self.toolchain.sdk(version))}
        if not ready.is_file() or not os.access(python, os.X_OK):
            shutil.rmtree(venv, ignore_errors=True)
            self.run_command([self.toolchain.bin / 'python3', '-m', 'venv', venv], workspace, log, 120, west_env)
            self.run_command([python, '-m', 'pip', '--isolated', 'install', '--disable-pip-version-check',
                              '--cache-dir', self.toolchain.root / 'pip', '--index-url', 'https://pypi.org/simple',
                              *packages, *(part for file in requirements for part in ('-r', file))],
                             workspace, log, 900, env)
            ready.touch()
        return env
