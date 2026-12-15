import argparse
import ipaddress
import json
import mimetypes
import socket
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .core import Deck

WEB = Path(__file__).parent/'web'


def addresses():
    values = []
    for host in (socket.gethostname(), 'localhost'):
        try:
            values.extend(socket.gethostbyname_ex(host)[2])
        except OSError:
            pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(('192.0.2.1', 9))
            values.insert(0,probe.getsockname()[0])
    except OSError:
        pass
    return list(dict.fromkeys(a for a in values if private(a)))


def private(a):
    addr = ipaddress.ip_address(a)
    return any(addr in ipaddress.ip_network(n) for n in ('10.0.0.0/8','192.168.0.0/16','172.16.0.0/12'))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, code, payload, mime='application/json'):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(payload)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.headers.get('Host')!=self.server.host:
            return self.send(403,b'{}')
        name = self.path.split('?')[0]
        if name=='/':
            name='/index.html'
        path = (WEB/name[1:]).resolve()
        if path.is_file() and WEB.resolve() in path.parents:
            return self.send(200,path.read_bytes(),mimetypes.guess_type(str(path))[0] if path.suffix!='.js' else 'text/javascript')
        self.send(404,b'{}')

    def do_POST(self):
        origin = 'http://'+self.server.host
        if (self.path!='/api' or self.headers.get('Host')!=self.server.host
                or self.headers.get('Origin')!=origin or self.headers.get('Content-Type')!='application/json'):
            return self.send(403,b'{}')
        try:
            length = int(self.headers['Content-Length'])
            if not 0<length<=65536:
                raise ValueError
            body = json.loads(self.rfile.read(length))
            result = self.server.deck.request(self.headers.get('X-Deck',''),body,self.server.local)
            if self.server.local:
                result['url'] = self.server.url
            self.send(200,json.dumps(result).encode())
        except PermissionError:
            self.send(403,b'{}')
        except (ValueError,TypeError,LookupError,AttributeError,RecursionError):
            self.send(400,b'{}')
        except OSError:
            self.send(500,b'{}')


def serve(address, deck, local):
    server = ThreadingHTTPServer((address,0),Handler)
    server.host = '%s:%d'%server.server_address
    server.deck, server.local = deck, local
    server.url = ''
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--language',choices=('en','pl'))
    parser.add_argument('--settings',action='store_true')
    parser.add_argument('--ip')
    parser.add_argument('--self-test',action='store_true')
    args = parser.parse_args()
    if args.self_test:
        for name in ['index.html','app.js','style.css','qr.js','icon.svg','fonts/SpaceGrotesk-Regular.ttf']:
            assert (WEB/name).stat().st_size>0
        assert Deck(WEB/'missing.json').config['lang']=='en'
        return
    deck = Deck(Path.home()/'.pocketdeck'/'profiles.json', args.language)
    local = serve('127.0.0.1',deck,True)
    remote = None
    for ip in ([args.ip] if args.ip else addresses()):
        if not private(ip):
            continue
        try:
            remote = serve(ip,deck,False)
            local.url = 'http://'+remote.host
            break
        except OSError:
            continue
    url = 'http://'+local.host+'/#admin='+deck.admin+('&settings=1' if args.settings else '')
    webbrowser.open(url)
    try:
        while not deck.closed:
            threading.Event().wait(.5)
    finally:
        for server in (remote,local):
            if server:
                server.shutdown()
                server.server_close()


if __name__=='__main__':
    main()
