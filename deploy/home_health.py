#!/usr/bin/env python3
"""Minimal public health endpoint; never serves files or client profiles."""
import argparse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import socket


class Handler(BaseHTTPRequestHandler):
    backend_port=18080
    def do_GET(self):
        if self.path not in ['/','/healthz']:
            self.send_error(404)
            return
        try:
            with socket.create_connection(('127.0.0.1',self.backend_port),timeout=1):available=True
        except OSError:available=False
        payload=json.dumps({'service':'Netfree Casa','transport':'VMess-WebSocket-TLS',
                            'transport_port_open':available,
                            'note':'La prueba de navegacion requiere un perfil autenticado.'}).encode()
        self.send_response(200 if available else 503)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers();self.wfile.write(payload)
    def log_message(self,*args):pass


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=18081)
    parser.add_argument('--backend-port',type=int,default=18080)
    args=parser.parse_args();Handler.backend_port=args.backend_port
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()


if __name__=='__main__':main()
