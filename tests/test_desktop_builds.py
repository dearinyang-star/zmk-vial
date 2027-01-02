import os
import tempfile
import unittest
from pathlib import Path

from desktop_builds import DesktopBuilds
from projects import RequestError, read_json

KEYMAP = '/ { keymap { compatible = "zmk,keymap"; base { bindings = <&kp A>; }; }; };'


@unittest.skipIf(os.name == 'nt', 'The fake docker command is a shell script.')
class ContainerBuildTests(unittest.TestCase):
    def test_setup_only_becomes_ready_when_the_worker_can_start(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            docker = root / 'docker'
            image = root / 'image'
            readable_worker = root / 'readable-worker'
            docker.write_text(
                '#!/bin/sh\ncase "$1" in\n'
                f'  run) test -f "{readable_worker}" ;;\n'
                '  info) exit 0 ;;\n'
                f'  image) test -f "{image}" ;;\n'
                f'  build) touch "{image}" ;;\nesac\n'
            )
            docker.chmod(0o700)
            (root / 'Dockerfile').write_text('FROM scratch\n')
            builds = DesktopBuilds(root, docker=docker)
            try:
                self.assertEqual(builds.environment()['state'], 'image_missing')
                with self.assertRaisesRegex(RequestError, 'worker could not start'):
                    builds.prepare(root)
                self.assertTrue(image.exists())
                self.assertEqual(builds.environment()['state'], 'image_missing')
                readable_worker.touch()
                self.assertEqual(builds.prepare(root)['state'], 'ready')
            finally:
                builds.stop()

    def test_worker_cannot_redirect_the_host_failure_log(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            protected = root / 'outside.log'
            protected.write_text('keep this file\n')
            docker = root / 'docker'
            docker.write_text(
                '#!/bin/sh\n'
                'if [ "$1" = image ]; then exit 0; fi\n'
                'for arg in "$@"; do\n'
                '  case "$arg" in type=bind,source=*,target=/job) job=${arg#type=bind,source=}; job=${job%,target=/job};; esac\n'
                'done\n'
                f'ln -sf "{protected}" "$job/build.log"\n'
                'exit 17\n'
            )
            docker.chmod(0o700)
            source = root / 'source'
            source.mkdir()
            builds = DesktopBuilds(root, docker=docker)
            job = builds.jobs / 'test'
            try:
                builds.start(job, source, {'id': 'test', 'hasManifest': True, 'targets': []},
                             '', [], [{'board': 'nice_nano_v2'}], False)
                builds.executor.submit(lambda: None).result(timeout=5)
                self.assertEqual(protected.read_text(), 'keep this file\n')
                self.assertIn('exited with status 17', (job / 'build.log').read_text())
            finally:
                builds.stop()

    def test_unavailable_engine_does_not_leave_a_queued_job(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / 'source'
            source.mkdir()
            builds = DesktopBuilds(root, docker=root / 'missing-docker')

            try:
                with self.assertRaisesRegex(RequestError, 'Docker'):
                    builds.start(builds.jobs / 'test', source, {'id': 'test', 'hasManifest': True, 'targets': []},
                                 '', [], [{'board': 'nice_nano_v2'}], False)
                self.assertFalse((builds.jobs / 'test').exists())
            finally:
                builds.stop()

    def test_worker_failure_is_visible_in_the_existing_build_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / 'source'
            source.mkdir()
            (source / 'default.keymap').write_text(KEYMAP)
            (source / 'west.yml').write_text('manifest: {}')
            docker = root / 'docker'
            docker.write_text('#!/bin/sh\nif [ "$1" = image ]; then exit 0; fi\necho "Worker failed" >&2\nexit 17\n')
            docker.chmod(0o700)
            builds = DesktopBuilds(root, docker=docker)
            job = builds.jobs / 'test'
            try:
                queued = builds.start(job, source, {'id': 'test', 'hasManifest': True, 'targets': []},
                                      'default.keymap', [], [{'board': 'nice_nano_v2'}], False)
                self.assertEqual(queued['state'], 'queued')
                builds.executor.submit(lambda: None).result(timeout=5)
                saved = read_json(job / 'job.json')
                self.assertEqual(saved['state'], 'failed')
                self.assertEqual(saved['targets'][0]['state'], 'failed')
                self.assertIn('Worker failed', (job / 'build.log').read_text())
                self.assertFalse((job / 'source').exists())
            finally:
                builds.stop()
