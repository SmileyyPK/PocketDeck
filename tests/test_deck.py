import io
import json
import tempfile
import unittest
from copy import deepcopy
from http.client import HTTPConnection
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from pocketdeck import actions
from pocketdeck.core import Deck
from pocketdeck.__main__ import Handler, private, serve


class DeckTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.time = 10
        self.actions = []
        self.deck = Deck(Path(temp.name)/'profiles.json',clock=lambda:self.time,run=self.actions.append)

    def admin(self,op,**kw):
        return self.deck.request(self.deck.admin,dict(op=op,**kw),True)

    def pair(self):
        ticket = self.deck.request(self.deck.invite,{'op':'join'})
        self.assertTrue(self.deck.request(ticket['key'],{'op':'state'})['wait'])
        self.admin('approve',code=ticket['code'])
        self.key = ticket['key']

    def tap(self,index,seq,rev=0):
        return self.deck.request(self.key,dict(op='tap',index=index,seq=seq,rev=rev))

    def test_phone_resumes_after_polling_gap_over_http(self):
        def start(local):
            server = serve('127.0.0.1', self.deck, local)
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            return server

        desktop, mobile = start(True), start(False)
        desktop.url = 'http://' + mobile.host

        def post(server, key, op, **fields):
            conn = HTTPConnection(server.host, timeout=5)
            try:
                conn.request('POST', '/api', json.dumps(dict(op=op, **fields)), {
                    'Origin': 'http://' + server.host,
                    'Content-Type': 'application/json',
                    'X-Deck': key,
                })
                response = conn.getresponse()
                self.assertEqual(response.status, 200)
                return json.loads(response.read())
            finally:
                conn.close()

        admin = self.deck.admin
        initial = post(desktop, admin, 'state')
        self.assertEqual(initial['url'], desktop.url)
        ticket = post(mobile, initial['invite'], 'join')
        post(desktop, admin, 'approve', code=ticket['code'])
        key = ticket['key']
        post(mobile, key, 'tap', index=2, seq=1, rev=0)
        self.assertTrue(post(desktop, admin, 'state')['online'])
        self.time += 65
        paused = post(desktop, admin, 'state')
        self.assertTrue(paused['paired'])
        self.assertFalse(paused['online'])
        resumed = post(mobile, key, 'state')
        self.assertTrue(resumed['running'])
        self.assertEqual(resumed['seconds'], 65)
        post(mobile, key, 'select', index=1, seq=2, rev=resumed['rev'])
        updated = post(desktop, admin, 'state')
        self.assertTrue(updated['online'])
        self.assertEqual(updated['config']['selected'], 1)
        self.assertFalse(post(desktop, admin, 'disconnect')['paired'])

    def test_expiry(self):
        invite=self.deck.invite
        self.time+=121
        with self.assertRaises(PermissionError):
            self.deck.request(invite,{'op':'join'})

    def test_disconnect(self):
        self.pair()
        self.admin('disconnect')
        with self.assertRaises(PermissionError):
            self.tap(0,1)

    def test_one_phone(self):
        self.pair()
        with self.assertRaises(PermissionError):
            self.deck.request(self.deck.invite,{'op':'join'})
        with self.assertRaises(PermissionError):
            self.deck.request(self.key,{'op':'save','rev':0})

    def test_duplicate_and_stale(self):
        self.pair()
        self.tap(1,1)
        with self.assertRaises(ValueError):
            self.tap(1,1)
        self.deck.request(self.key,dict(op='select',index=1,seq=2,rev=0))
        with self.assertRaises(ValueError):
            self.tap(0,3)
        self.tap(0,3,1)
        self.assertEqual(self.actions,['next','down'])

    def test_timer(self):
        self.pair()
        self.tap(2,1)
        self.time+=63
        self.assertEqual(self.tap(2,2)['seconds'],63)
        self.time+=10
        self.assertEqual(self.admin('state')['seconds'],63)
        self.assertEqual(self.tap(3,3)['seconds'],0)

    def test_save(self):
        cfg=deepcopy(self.deck.config)
        cfg['lang']='pl'
        cfg['profiles'][0]['tiles'][0]['label']='Łódź'
        self.admin('save',config=cfg,rev=0)
        self.assertEqual(Deck(self.deck.path).config,cfg)
        cfg['profiles'][0]['tiles'][0]['action']='unknown'
        with self.assertRaises(ValueError):
            self.admin('save',config=cfg,rev=1)

    def test_local_only(self):
        with self.assertRaises(PermissionError):
            self.deck.request(self.deck.admin,{'op':'state'})
        self.assertTrue(private('192.168.1.22'))
        self.assertFalse(private('127.0.0.1'))

    def test_platform_dispatch(self):
        for os_name in ['win32','darwin']:
            with patch.object(actions.sys,'platform',os_name), patch.object(actions.subprocess,'run') as run:
                for key in ('prev','next','down','up','play'):
                    actions.execute(key)
                self.assertEqual(run.call_count,5)
                self.assertIn('PowerPoint' if os_name=='win32' else 'Keynote',run.call_args_list[0].args[0][-1])

    def http(self,message):
        data=io.BytesIO()
        connection=SimpleNamespace(makefile=lambda *_:io.BytesIO(message),sendall=data.write)
        server=SimpleNamespace(host='localhost:9000',local=True,deck=self.deck,url='')
        Handler(connection,('127.0.0.1',1),server)
        return data.getvalue()

    def test_http(self):
        head=b'GET / HTTP/1.1\r\nHost: localhost:9000\r\n\r\n'
        self.assertIn(b'PocketDeck',self.http(head))
        self.assertIn(b'404',self.http(head.replace(b'GET / ',b'GET /../core.py ')))
        body=b'{"op":"state"}'
        msg=(f'POST /api HTTP/1.1\r\nHost: localhost:9000\r\nOrigin: http://localhost:9000\r\nContent-Type: application/json\r\nX-Deck: {self.deck.admin}\r\nContent-Length: {len(body)}\r\n\r\n').encode()+body
        self.assertEqual(json.loads(self.http(msg).split(b'\r\n\r\n')[1])['config'],self.deck.config)
        self.assertIn(b'403',self.http(msg.replace(b'http://localhost',b'http://other')))
