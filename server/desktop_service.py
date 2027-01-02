"""Serve the desktop process over JSON lines without a listening socket."""
import argparse
import base64
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, unquote, urlsplit

import app
from native_builds import MacBuilds, select_backend
from projects import RequestError


class DesktopRequest(app.Handler):
    def __init__(self, body):
        self.body = body
        self.attachment = None

    def payload(self):
        if not isinstance(self.body, dict):
            raise RequestError('Expected a JSON object.')
        return self.body

    def build_options(self, data):
        return {'backend': select_backend(data.get('backend', 'docker'))}

    def git_environment(self):
        return app.BUILDS.toolchain.env() if app.BUILDS.toolchain.installed() else {}

    def file(self, path, download=False):
        with path.open('rb') as stream:
            content = stream.read(16 * 1024 * 1024 + 1)
        if len(content) > 16 * 1024 * 1024:
            raise RequestError('The download exceeds 16 MiB.')
        self.attachment = {'name': path.name, 'data': base64.b64encode(content).decode('ascii')}


def dispatch(message):
    request = DesktopRequest(message.get('body'))
    url = urlsplit(message.get('path', ''))
    method = message.get('method')
    path = unquote(url.path)
    if url.scheme or url.netloc or method not in ('GET', 'POST', 'PUT', 'DELETE') or not path.startswith('/api/'):
        raise RequestError('Unknown desktop API request.', 404)
    if path == '/api/desktop/activity' and method == 'GET':
        return {'status': 200, 'body': {'activity': app.BUILDS.activity()}}
    if path == '/api/desktop/build-environment':
        backend = select_backend(parse_qs(url.query).get('backend', ['docker'])[0])
        if method == 'GET':
            return {'status': 200, 'body': app.BUILDS.environment(backend)}
        if method == 'POST':
            if backend == 'native':
                return {'status': 200, 'body': app.BUILDS.prepare_native()}
            context = Path(sys._MEIPASS) / 'runner' if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[1]
            return {'status': 200, 'body': app.BUILDS.prepare(context)}
    if 'folder' in message:
        if method != 'POST' or path != '/api/projects' or request.payload().get('kind') != 'local':
            raise RequestError('Choose a project folder to import.')
        return {'status': 201, 'body': request.import_project(request.payload(), chosen_folder=message['folder'])}
    body, status = request.api(method, path, parse_qs(url.query))
    return {'status': status or 200, 'body': body if status else request.attachment}


def serve():
    # The app sends UTF-8; Windows would otherwise decode it with the system code page.
    sys.stdin.reconfigure(encoding='utf-8')
    for line in sys.stdin:
        identifier = None
        try:
            message = json.loads(line)
            if not isinstance(message, dict):
                raise RequestError('Expected a desktop request object.')
            identifier = message.get('id')
            result = dispatch(message)
        except app.InvalidSource as error:
            result = {'status': error.status, 'body': {'error': str(error), 'diagnostics': error.issues}}
        except app.ConfirmKeymap as error:
            result = {'status': error.status, 'body': {'error': str(error), 'warnings': error.warnings}}
        except RequestError as error:
            result = {'status': error.status, 'body': {'error': str(error)}}
        except ValueError as error:
            result = {'status': 400, 'body': {'error': str(error)}}
        except OSError:
            result = {'status': 500, 'body': {'error': 'A local file operation failed.'}}
        print(json.dumps({'id': identifier, **result}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--cache', type=Path)
    args = parser.parse_args()
    app.DATA = args.data.resolve()
    app.SOURCES = app.DATA / 'mounted-sources'
    (app.DATA / 'projects').mkdir(parents=True, exist_ok=True)
    app.BUILDS = MacBuilds(app.DATA, args.cache.resolve() if args.cache else app.DATA / 'cache')
    try:
        serve()
    finally:
        app.BUILDS.stop()


if __name__ == '__main__':
    main()
