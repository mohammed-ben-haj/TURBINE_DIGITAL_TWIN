#!/usr/bin/env python3
"""Serve the retained 3D body and a read-only H-100 state JSON endpoint."""
import argparse, json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--port',type=int,default=8765)
p.add_argument('--state',default='reports/h100/latest_state.json')
a=p.parse_args()
root=Path(__file__).resolve().parent/'frontend_reference'
state_path=Path(a.state).resolve()
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(root),**kwargs)
    def do_GET(self):
        if self.path.split('?',1)[0]=='/api/h100/state':
            if not state_path.is_file():
                self.send_error(503,'No H-100 state snapshot available; run scripts_run_h100_scada.py first')
                return
            try: payload=json.loads(state_path.read_text(encoding='utf-8'))
            except Exception as exc:
                self.send_error(500,f'Invalid state JSON: {exc}')
                return
            body=json.dumps(payload,ensure_ascii=False).encode('utf-8')
            self.send_response(200); self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        if self.path=='/': self.path='/gas_turbine_3d_reference.html'
        return super().do_GET()

server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
print(f'3D read-only server: http://127.0.0.1:{a.port}/gas_turbine_3d_reference.html')
print(f'H-100 state endpoint: http://127.0.0.1:{a.port}/api/h100/state')
print(f'State file: {state_path}')
print('Bound to localhost only; this bridge is for visualization, not turbine control.')
try: server.serve_forever()
except KeyboardInterrupt: pass
finally: server.server_close()
