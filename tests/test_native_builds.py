from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import ANY, patch

from native_builds import MacBuilds, SDK_ASSETS, sdk_version
from projects import RequestError, read_json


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
