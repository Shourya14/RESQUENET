"""Local demonstration server. C algorithms with Python image analysis. No DLL or live feeds."""
import base64,json,uuid,threading,mimetypes
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
ROOT=Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
    def reply(self,code,data):
        raw=json.dumps(data,allow_nan=False).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        p=self.path.split('?')[0]
        names={'/':'index.html','/demo.js':'demo.js','/roads.js':'roads.js','/workflow.js':'workflow.js','/historical.js':'historical.js','/guidance.js':'guidance.js','/historical-dataset.zip':'historical-dataset.zip','/vendor/leaflet.js':'vendor/leaflet.js','/vendor/leaflet.css':'vendor/leaflet.css','/satellite-sample.zip':'satellite-sample.zip','/satellite-test-images.zip':'satellite-test-images.zip'}
        if p.startswith('/historical/'):
            relative=p.removeprefix('/historical/')
            candidate=(ROOT/'historical-data'/relative).resolve()
            base=(ROOT/'historical-data').resolve()
            if candidate.is_relative_to(base) and candidate.is_file() and candidate.suffix in ('.json','.zip','.png'):
                raw=candidate.read_bytes();self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(candidate.name)[0] or 'application/octet-stream');self.end_headers();self.wfile.write(raw);return
        if p not in names:self.reply(404,{'error':'Not found'});return
        file=ROOT/names[p];self.send_response(200);self.send_header('Content-Type','text/html' if file.suffix=='.html' else 'text/javascript' if file.suffix=='.js' else 'text/css' if file.suffix=='.css' else 'application/zip');self.end_headers();self.wfile.write(file.read_bytes())
    def do_POST(self):
        try:
            if self.path not in ('/analyse','/engine'):self.reply(404,{'error':'Not found'});return
            if self.headers.get('Origin') not in (None,f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'):raise ValueError('Open this app on localhost')
            length=int(self.headers.get('Content-Length',0))
            if not 0<length<=33000000:raise ValueError('Image package too large')
            d=json.loads(self.rfile.read(length))
            if self.path=='/engine':
                from c_engine import run
                self.reply(200,run(d));return
            if d.get('dataset'):
                catalog=json.loads((ROOT/'historical-data/catalog.json').read_text())
                event=next((e for e in catalog['events'] if e['id']==d['dataset']),None)
                if not event:raise ValueError('Unknown historical dataset')
                raw=(ROOT/'historical-data'/event['package']).read_bytes()
            else:raw=(ROOT/'satellite-sample.zip').read_bytes() if d.get('sample') else base64.b64decode(d['package'],validate=True)
            from imagery_model import analyze
            folder=ROOT/'runs'/uuid.uuid4().hex
            result=analyze(raw,folder);(folder/'input.zip').write_bytes(raw)
            result['geojson']=json.loads((folder/'detections.geojson').read_text())
            result['previews']={k:'data:image/png;base64,'+base64.b64encode((folder/(k+'.png')).read_bytes()).decode() for k in ('before','after','overlay')}
            self.reply(200,result)
        except Exception as e:self.reply(400,{'error':str(e)})
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8000)
    args=parser.parse_args()
    from build import build
    build()
    print(f'RESQNET demo: http://127.0.0.1:{args.port} — no token needed',flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
