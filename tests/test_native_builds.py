from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import ANY, patch

from builds import build_steps
from native_builds import COMPILER_SIZES, INSTALL_STEPS, MacBuilds, NativeToolchain, SDK_ASSETS, sdk_version
from projects import RequestError, read_json, write_json


class NativeBuildTests(unittest.TestCase):
    def test_selects_sdk_for_checked_out_zephyr_version(self):
        with TemporaryDirectory() as directory:
            zephyr = Path(directory)
            for major, minor, expected in ((3, 5, '0.16.8'), (4, 1, '0.17.0')):
                (zephyr / 'VERSION').write_text(f'VERSION_MAJOR = {major}\nVERSION_MINOR = {minor}\n')
                self.assertEqual(sdk_version(zephyr), expected)
            (zephyr / 'VERSION').write_text('VERSION_MAJOR = 4\nVERSION_MINOR = 2\n')
            with self.assertRaisesRegex(RequestError, 'Use the Docker'):
                sdk_version(zephyr)

    def test_activity_reports_work_that_quitting_would_stop(self):
        with TemporaryDirectory() as directory:
            data = Path(directory)
            builds = MacBuilds(data, data / 'cache')
            self.assertEqual(builds.activity(), 'idle')
            for state, expected in (('queued', 'building'), ('running', 'building'), ('failed', 'idle')):
                (builds.jobs / 'sample').mkdir(exist_ok=True)
                write_json(builds.jobs / 'sample' / 'job.json', {'state': state, 'targets': []})
                self.assertEqual(builds.activity(), expected)
            release = Event()
            builds.installation = builds.executor.submit(release.wait, 10)
            self.assertEqual(builds.activity(), 'installing')
            release.set()
            builds.stop()

    @patch('native_builds.platform.system', return_value='Darwin')
    @patch('native_builds.platform.machine', return_value='arm64')
    def test_native_installation_and_submission_do_not_invoke_docker(self, _machine, _system):
        with TemporaryDirectory() as directory:
            data = Path(directory)
            builds = MacBuilds(data, data / 'cache')
            source = data / 'source'
            source.mkdir()
            job = builds.jobs / 'test'
            project = {'id': 'test', 'hasManifest': True, 'targets': []}
            arguments = (job, source, project, '', [], [{'board': 'nice_nano'}], False)
            try:
                with patch.object(builds, 'docker_available', side_effect=AssertionError('Docker invoked')):
                    with self.assertRaisesRegex(RequestError, 'Install the macOS build tools'):
                        builds.start(*arguments, backend='native')
                    self.assertFalse(job.exists())

                    def install(_stop):
                        bin_dir = builds.toolchain.bin
                        bin_dir.mkdir(parents=True)
                        tools = [bin_dir / name for name in ('python3', 'west', 'git', 'cmake', 'ninja', 'gperf', 'dtc')]
                        tools.extend(builds.toolchain.compiler(version) for version in SDK_ASSETS)
                        for tool in tools:
                            tool.parent.mkdir(parents=True, exist_ok=True)
                            tool.touch(mode=0o700)
                        builds.toolchain.ready.touch()

                    with patch.object(builds.toolchain, 'install', side_effect=install) as setup:
                        builds.prepare_native()
                        builds.installation.result(timeout=5)
                        self.assertEqual(builds.prepare_native()['state'], 'ready')
                        setup.assert_called_once()
                    with patch('builds.Builds.run') as run:
                        builds.start(*arguments, backend='native')
                        builds.executor.submit(lambda: None).result(timeout=5)
                        run.assert_called_once_with(builds, job, ANY, False,
                                                    data / 'cache' / 'jobs-native' / job.name)
                    self.assertEqual(read_json(job / 'job.json')['backend'], 'native')
            finally:
                builds.stop()

    def test_build_stages_source_outside_application_support_and_cleans_it(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / 'Application Support'
            data.mkdir()
            builds = MacBuilds(data, root / 'Caches')
            folder = builds.jobs / 'test'
            source = folder / 'source'
            source.mkdir(parents=True)
            (source / 'west.yml').write_text('manifest: {}')
            staged = root / 'Caches' / 'jobs-native' / 'test'

            def workspace(config, *args):
                self.assertEqual(config, staged / 'source')
                self.assertTrue((config / 'west.yml').is_file())
                raise RequestError('Build diagnostic')

            try:
                job = {'id': 'test', 'state': 'queued', 'backend': 'native', 'targets': []}
                with patch.object(builds, 'workspace', side_effect=workspace) as locate:
                    builds.run(folder, job, False)
                    locate.assert_called_once()
                self.assertFalse(source.exists())
                self.assertFalse(staged.exists())
                self.assertEqual(read_json(folder / 'job.json')['message'], 'Build diagnostic')
            finally:
                builds.stop()

    def test_install_steps_report_the_active_download(self):
        with TemporaryDirectory() as directory:
            toolchain = NativeToolchain(Path(directory))
            archive = Path(directory) / 'toolchain.tar.xz'
            size = COMPILER_SIZES['0.16.8']
            toolchain.progress = (3, 'Downloading', archive, size)
            self.assertEqual(toolchain.steps()[3]['percent'], 0)
            with archive.open('wb') as stream:
                stream.truncate(size // 2)
            steps = toolchain.steps()
            self.assertEqual([step['state'] for step in steps], ['done'] * 3 + ['active', 'pending'])
            self.assertEqual((steps[3]['percent'], steps[3]['detail']), (50, 'Downloading 43 of 85 MB'))
            self.assertEqual(len(steps), len(INSTALL_STEPS))

    def test_build_steps_follow_the_job_and_its_latest_command(self):
        rows = [{'side': side, 'shield': f'corne_{side}', 'board': 'nice_nano_v2', 'state': 'queued'} for side in ('left', 'right')]
        job = {'state': 'queued', 'targets': rows}
        self.assertEqual([step['state'] for step in build_steps(job, '')], ['pending'] * 3)
        job['state'] = 'running'
        log = '\n$ west init -l manifest\n\n$ west update\n=== updating zmk (zmk):\n=== updating zephyr (zephyr):\n'
        first = build_steps(job, log)[0]
        self.assertEqual((first['state'], first['detail']), ('active', 'Fetching zephyr · repository 2'))
        rows[0]['state'] = 'failed'
        rows[1]['state'] = 'running'
        log += '\n$ west build -b nice_nano_v2\n[300/300] Linking\n\n$ west build -b nice_nano_v2\n-- west build: configuring\n'
        steps = build_steps(job, log)
        self.assertEqual([step['state'] for step in steps], ['done', 'failed', 'active'])
        self.assertEqual(steps[2]['label'], 'Right · corne_right')
        self.assertEqual(steps[2]['detail'], 'Configuring')
        self.assertNotIn('percent', steps[2])
        steps = build_steps(job, log + '[1/200] Generating\n[50/200] Building C object\n')
        self.assertEqual((steps[2]['percent'], steps[2]['detail']), (25, 'Compiling 50 of 200'))

    def test_target_environment_installs_nanopb_requirements(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            builds = MacBuilds(root, root / 'cache')
            zephyr = root / 'zephyr'
            nanopb = root / 'modules' / 'lib' / 'nanopb' / 'extra' / 'requirements.txt'
            for file in (zephyr / 'scripts' / 'requirements-base.txt', nanopb):
                file.parent.mkdir(parents=True)
                file.write_text('packaging\n')
            (zephyr / 'VERSION').write_text('VERSION_MAJOR = 3\nVERSION_MINOR = 5\n')

            def run(args, *_):
                python = Path(args[-1]) / 'bin' / 'python3'
                if 'venv' in args:
                    python.parent.mkdir(parents=True)
                    python.touch(mode=0o700)

            try:
                with patch.object(builds, 'run_command', side_effect=run) as command:
                    builds.target_environment(root, zephyr, None, builds.west_environment())
                self.assertIn(nanopb, command.call_args.args[0])
                self.assertIn('setuptools<81', command.call_args.args[0])
            finally:
                builds.stop()
