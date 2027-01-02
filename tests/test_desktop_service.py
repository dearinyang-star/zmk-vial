import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
KEYMAP = '''/ { keymap { compatible = "zmk,keymap";
    base { bindings = <&kp A &kp B>; };
}; };'''


class DesktopServiceTests(unittest.TestCase):
    def request(self, *requests, seed=False):
        with TemporaryDirectory() as directory:
            if seed:
                project = Path(directory) / 'projects' / ('a' * 32)
                (project / 'source').mkdir(parents=True)
                (project / 'project.json').write_text('{"name":"Sample","kind":"standalone"}')
                (project / 'source' / 'sample.keymap').write_text(KEYMAP, newline='')
            process = subprocess.run(
                [sys.executable, str(ROOT / 'server' / 'desktop_service.py'), '--data', directory],
                input=''.join(json.dumps(request, ensure_ascii=False) + '\n' for request in requests),
                encoding='utf-8', capture_output=True, timeout=10, check=True,
                env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'},
            )
            return [json.loads(line) for line in process.stdout.splitlines()]

    def test_desktop_lists_and_creates_projects_over_stdio(self):
        results = self.request(
            {'id': 1, 'method': 'GET', 'path': '/api/projects'},
            {'id': 2, 'method': 'POST', 'path': '/api/projects',
             'body': {'kind': 'standalone', 'name': 'sample.keymap', 'source': KEYMAP}},
            {'id': 3, 'method': 'GET', 'path': '/api/projects'},
        )
        self.assertEqual([result['id'] for result in results], [1, 2, 3])
        self.assertEqual([result['status'] for result in results], [200, 201, 200])
        self.assertEqual(results[0]['body']['projects'], [])
        self.assertEqual(results[2]['body']['projects'][0]['name'], 'sample')

    def test_native_folder_selection_imports_a_copy(self):
        with TemporaryDirectory() as directory:
            source = Path(directory)
            (source / 'sample.keymap').write_text(KEYMAP, encoding='utf-8')
            result, = self.request({'id': 1, 'method': 'POST', 'path': '/api/projects',
                                    'folder': directory, 'body': {'kind': 'local'}})
            self.assertEqual(result['status'], 201)
            self.assertEqual(result['body']['keymaps'], ['sample.keymap'])
            self.assertEqual((source / 'sample.keymap').read_text(encoding='utf-8'), KEYMAP)

    def test_import_skips_broken_external_links_and_rejects_live_ones(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'project'
            (source / 'docs').mkdir(parents=True)
            (source / 'sample.keymap').write_text(KEYMAP, encoding='utf-8')
            (source / 'docs' / 'README.md').symlink_to('/nonexistent/zmk/README.md')
            request = {'id': 1, 'method': 'POST', 'path': '/api/projects',
                       'folder': str(source), 'body': {'kind': 'local'}}
            result, = self.request(request)
            self.assertEqual(result['status'], 201)
            self.assertEqual(result['body']['skippedLinks'], ['docs/README.md'])
            self.assertTrue((source / 'docs' / 'README.md').is_symlink())
            outside = Path(directory) / 'outside.conf'
            outside.write_text('private')
            (source / 'live.conf').symlink_to(outside)
            result, = self.request(request)
            self.assertEqual(result['status'], 400)
            self.assertIn('live.conf', result['body']['error'])

    def test_opens_keymaps_with_korean_filename_and_spaces(self):
        result, = self.request({'id': 1, 'method': 'POST', 'path': '/api/projects',
                                'body': {'kind': 'standalone', 'name': '새 키맵.keymap', 'source': KEYMAP}})
        self.assertEqual(result['status'], 201)
        self.assertEqual(result['body']['keymaps'], ['새 키맵.keymap'])

    def test_reports_idle_activity_before_quitting(self):
        result, = self.request({'id': 1, 'method': 'GET', 'path': '/api/desktop/activity'})
        self.assertEqual((result['status'], result['body']), (200, {'activity': 'idle'}))

    def test_native_connection_rejects_web_and_absolute_urls(self):
        results = self.request(
            {'id': 1, 'method': 'GET', 'path': '/screens/Main.html'},
            {'id': 2, 'method': 'GET', 'path': 'https://example.org/api/projects'},
        )
        self.assertEqual([result['status'] for result in results], [404, 404])

    def test_unknown_keycode_warning_preserves_the_saved_keymap_over_ipc(self):
        path = f'/api/projects/{"a" * 32}/keymap?file=sample.keymap'
        revision = hashlib.sha256(KEYMAP.encode()).hexdigest()
        warning, saved = self.request(
            {'id': 1, 'method': 'PUT', 'path': path, 'body': {'action': 'binding',
             'layer': 0, 'key': 0, 'binding': '&kp FOO', 'revision': revision}},
            {'id': 2, 'method': 'GET', 'path': path}, seed=True,
        )
        self.assertEqual(warning['status'], 422)
        self.assertIn('base, key 1: Unrecognized keycode FOO.', warning['body']['warnings'])
        self.assertEqual(saved['body']['source'], KEYMAP)
