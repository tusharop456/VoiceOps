"""Local-only, serialized speech UI. No browser speech services."""
import base64
import json
import uuid
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from .speech import MAX_INPUT_BYTES


def make_server(pipeline, output, port=8770):
    sessions, jobs = set(), {}
    processing = threading.Lock()
    root = Path(__file__).parent / 'ui'
    output = Path(output)

    class Handler(BaseHTTPRequestHandler):
        timeout = 15  # idle/preconnected sockets must not occupy a worker forever

        def log_message(self, *args):
            pass  # request URLs and bodies are never logged

        def send(self, code, body, content_type='application/json'):
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(body)

        def local(self):
            expected = f'127.0.0.1:{self.server.server_port}'
            return self.headers.get('Host') == expected and self.headers.get('Origin', 'http://' + expected) == 'http://' + expected

        def do_GET(self):
            if not self.local():
                return self.send(403, {'error': 'Local origin required'})
            path = urlparse(self.path).path
            assets = {'/': ('index.html', 'text/html; charset=utf-8'),
                      '/app.js': ('app.js', 'text/javascript'), '/recorder.js': ('recorder.js', 'text/javascript')}
            if path in assets:
                file, mime = assets[path]
                return self.send(200, (root / file).read_bytes(), mime)
            if path.startswith('/audio/'):
                job = jobs.get(path.removeprefix('/audio/'))
                if job and job.get('audio_path'):
                    return self.send(200, Path(job['audio_path']).read_bytes(), 'audio/wav')
            self.send(404, {'error': 'Not found'})

        def do_POST(self):
            if not self.local() or self.headers.get('Content-Type') != 'application/json':
                return self.send(403, {'error': 'Local JSON request required'})
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= MAX_INPUT_BYTES * 2:
                    raise ValueError('Request size invalid')
                data = json.loads(self.rfile.read(size))
                if self.path == '/session':
                    sid = str(uuid.uuid4())
                    sessions.add(sid)
                    return self.send(200, {'session_id': sid})
                sid = data.get('session_id')
                if sid not in sessions:
                    return self.send(403, {'error': 'Unknown session'})
                if self.path not in ('/retry-tts', '/turn'):
                    return self.send(404, {'error': 'Not found'})
                # Serve assets/sessions concurrently, but never run agent/tools in parallel.
                if not processing.acquire(blocking=False):
                    return self.send(503, {'error': 'Another turn is processing. Wait for it to finish.'})
                try:
                    return self.process_turn(data, sid)
                finally:
                    processing.release()
            except (ValueError, KeyError, TypeError):
                self.send(400, {'error': 'Invalid input; check format and size.'})
            except Exception:
                self.send(500, {'error': 'Local processing failed; inspect saved stage before retrying.'})

        def process_turn(self, data, sid):
                if self.path == '/retry-tts':
                    job_id = data.get('job_id')
                    previous = jobs.get(job_id)
                    if not previous or previous['session_id'] != sid:
                        return self.send(403, {'error': 'Unknown session job'})
                    record = pipeline.retry_tts(previous['record_path'])
                elif self.path == '/turn':
                    job_id = str(uuid.uuid4())
                    text = data.get('text')
                    if text is not None and not isinstance(text, str):
                        raise ValueError('Text must be a string')
                    audio = base64.b64decode(data.get('audio', ''), validate=True) if text is None else None
                    record = pipeline.process(audio, output / job_id, session_id=sid,
                        language=data.get('language', 'en-IN'), text=text)
                else:
                    return self.send(404, {'error': 'Not found'})
                jobs[job_id] = record
                self.send(200, {**record, 'job_id': job_id,
                    'audio_url': '/audio/' + job_id if record.get('audio_path') else None})
    return ThreadingHTTPServer(('127.0.0.1', port), Handler)


def serve(pipeline, output, port=8770):
    server = make_server(pipeline, output, port)
    print(f'VoiceOps: http://127.0.0.1:{server.server_port} (local only). Ctrl+C stops.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
