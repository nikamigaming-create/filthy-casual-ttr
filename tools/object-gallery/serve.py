"""Serve the object gallery on this computer only."""
import argparse, re, sys, webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'outputs/object-gallery'
WEB = Path(__file__).parent / 'web'


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.glb': 'model/gltf-binary'}
    author = False

    def translate_path(self, path):
        clean = super().translate_path(path)
        rel = Path(clean).relative_to(self.directory)
        return str((WEB if (WEB / rel).exists() and rel.parts else DATA) / rel) if rel.parts else str(WEB)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def do_POST(self):
        m = re.fullmatch(r'/thumb/([a-z0-9-]+)', self.path)
        size = int(self.headers.get('Content-Length', 0))
        if self.author and self.path == '/film' and self.headers.get('X-Gallery') and 0 < size < 900_000_000:
            with (DATA / 'montage.h264').open('wb') as f:
                while size:
                    part = self.rfile.read(min(size, 1 << 20)); f.write(part); size -= len(part)
            self.send_response(204); return self.end_headers()
        if not (self.author and m and self.headers.get('X-Gallery') and 0 < size < 4_000_000):
            return self.send_error(403)
        (DATA / 'thumbs').mkdir(exist_ok=True)
        (DATA / 'thumbs' / (m[1] + '.jpg')).write_bytes(self.rfile.read(size))
        self.send_response(204); self.end_headers()

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--port', type=int, default=8137); p.add_argument('--author', action='store_true'); p.add_argument('--open', action='store_true')
    a = p.parse_args(); Handler.author = a.author
    if not (DATA / 'catalog.json').exists():
        sys.exit('Build the gallery first: python tools/object-gallery/build.py')
    url = 'http://127.0.0.1:%d/' % a.port
    try:
        server = ThreadingHTTPServer(('127.0.0.1', a.port), lambda *x: Handler(*x, directory=str(DATA)))
    except OSError:
        server = None
    if a.open:
        webbrowser.open(url)
    if server:
        print('Object gallery:', url, '(close this window to stop)', flush=True); server.serve_forever()
