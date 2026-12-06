"""Serve only the public browser demo on this computer; no external packages required."""
import argparse,functools,http.server,webbrowser
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8770);p.add_argument('--no-open',action='store_true');a=p.parse_args()
root=Path(__file__).resolve().parents[1]/'dashboard/dist'
class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cache-Control','no-cache')
        super().end_headers()
with http.server.ThreadingHTTPServer(('127.0.0.1',a.port),functools.partial(Handler,directory=str(root))) as server:
    url=f'http://127.0.0.1:{a.port}/'
    print(f'Northstar demo: {url}\nOnly accessible on this computer. Ctrl+C stops it.',flush=True)
    if not a.no_open:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:print('\nDemo stopped.')
