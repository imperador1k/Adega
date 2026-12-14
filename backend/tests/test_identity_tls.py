import asyncio
import json
from pathlib import Path
import shutil
import ssl
import tempfile
import unittest
from deployment.identity_tls import Gateway, init, tls_context, private_host, SERVER_NAME

@unittest.skipUnless(shutil.which('openssl'), 'OpenSSL unavailable')
class GatewayTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.tmp.name)/'tls'
        init(cls.directory)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    async def asyncSetUp(self):
        async def upstream(r,w):
            try:
                request=await r.readuntil(b'\r\n\r\n')
                if request.startswith(b'GET /health '):
                    w.write(b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK')
                    await w.drain()
            finally:
                w.close(); await w.wait_closed()
        self.upstream=await asyncio.start_server(upstream,'127.0.0.1',0)
        self.gateway=Gateway()
        self.server=await self.gateway.listen('127.0.0.1',0,self.upstream.sockets[0].getsockname()[1],tls_context(self.directory))
        self.port=self.server.sockets[0].getsockname()[1]
        self.ctx=ssl.create_default_context(cafile=str(self.directory/'ca.pem'))
    async def asyncTearDown(self):
        for server in (self.server,self.upstream): server.close(); await server.wait_closed()
    async def test_https_forward(self):
        r,w=await asyncio.open_connection('127.0.0.1',self.port,ssl=self.ctx,server_hostname=SERVER_NAME)
        w.write(b'GET /health HTTP/1.1\r\nHost: 192.168.1.88\r\n\r\n'); await w.drain()
        self.assertTrue((await r.read()).endswith(b'OK'))
        w.close(); await w.wait_closed()
    async def test_unknown_ca(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            await asyncio.open_connection('127.0.0.1',self.port,ssl=ssl.create_default_context(),server_hostname=SERVER_NAME)
    async def test_wrong_ip(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            await asyncio.open_connection('127.0.0.1',self.port,ssl=self.ctx,server_hostname='other.home.arpa')
    async def test_wrong_ip_rejected_even_with_ca(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            await asyncio.open_connection('127.0.0.1',self.port,ssl=self.ctx,server_hostname='192.168.1.88')
    async def test_second_address_same_identity(self):
        # Linux loopback aliases: same certificate, distinct network addresses.
        server=await self.gateway.listen('127.0.0.2',0,self.upstream.sockets[0].getsockname()[1],tls_context(self.directory))
        try:
            r,w=await asyncio.open_connection('127.0.0.2',server.sockets[0].getsockname()[1],ssl=self.ctx,server_hostname=SERVER_NAME)
            w.write(b'GET /health HTTP/1.1\r\nHost: adega.home.arpa\r\n\r\n'); await w.drain()
            self.assertTrue((await r.read()).endswith(b'OK'))
            w.close(); await w.wait_closed()
        finally:
            server.close(); await server.wait_closed()
    async def test_plaintext_rejected(self):
        r,w=await asyncio.open_connection('127.0.0.1',self.port)
        w.write(b'GET /health HTTP/1.1\r\nHost: x\r\n\r\n'); await w.drain()
        try: self.assertEqual(await asyncio.wait_for(r.read(),7),b'')
        except ConnectionResetError: pass
        w.close()
        try: await w.wait_closed()
        except ConnectionResetError: pass
    async def test_wss_real_input(self):
        from websockets.asyncio.client import connect
        from backend.core_v2.identity import IdentityService
        from backend.core_v2.control import ControlManager
        from backend.core_v2.ws_input import running_input
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as t:
            identity=IdentityService(Path(t)/'db.sqlite')
            identity.bootstrap('owner-test-1234','admin-test-1234')
            token=identity.login({'account':'owner','password':'owner-test-1234','device_label':'TLS test'})['access_token']
            generation=ControlManager(identity).acquire(token)['controller']['generation']
            with running_input(identity,None,0) as backend:
                server=await self.gateway.listen('127.0.0.1',0,backend.socket.getsockname()[1],tls_context(self.directory))
                try:
                    port=server.sockets[0].getsockname()[1]
                    async with connect(f'wss://127.0.0.1:{port}/api/v2/input',ssl=self.ctx,server_hostname=SERVER_NAME,additional_headers={'Authorization':'Bearer '+token},proxy=None) as ws:
                        await ws.send(json.dumps({'id':1,'generation':generation,'action':'pointer.move','args':{'dx':2,'dy':3}}))
                        self.assertEqual(json.loads(await ws.recv())['status'],200)
                finally: server.close(); await server.wait_closed()
    def test_refuse_public_address(self):
        for addr in ('0.0.0.0','127.0.0.1','8.8.8.8','100.64.1.2'):
            with self.assertRaises(ValueError): private_host(addr)
    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError): init(self.directory)
    def test_ca_key_not_retained(self):
        self.assertEqual({x.name for x in self.directory.iterdir()},{'ca.pem','server.pem','server.key','host.json'})
