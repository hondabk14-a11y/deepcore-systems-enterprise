import hashlib
import http.client
import ssl
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from CORE.trusted_device import load_registry, online_enrolled, probe

class Health(BaseHTTPRequestHandler):
    requests = 0
    def do_GET(self):
        Health.requests += 1
        self.send_response(200 if self.path == "/health" else 404)
        self.end_headers()
    def log_message(self, *args): pass

class QuietTestServer(HTTPServer):
    def handle_error(self, request, client_address):
        import sys
        # Pin mismatch closes the connection before sending any HTTP bytes.
        if not isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError)):
            super().handle_error(request, client_address)

class DeviceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = Path(cls.tmp.name)
        def run(*args):
            subprocess.run(["openssl", *args], cwd=cls.p, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        run("req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=TestCA","-keyout","ca.key","-out","ca.pem")
        for name, eku in [("server","serverAuth"), ("client","clientAuth")]:
            run("req","-newkey","rsa:2048","-nodes","-subj","/CN=localhost","-keyout",name+".key","-out",name+".csr")
            (cls.p/"ext").write_text("subjectAltName=DNS:localhost\nextendedKeyUsage="+eku+"\n")
            run("x509","-req","-in",name+".csr","-CA","ca.pem","-CAkey","ca.key","-CAcreateserial","-days","1","-extfile","ext","-out",name+".pem")
        cls.pin=hashlib.sha256(ssl.PEM_cert_to_DER_cert((cls.p/"server.pem").read_text())).hexdigest()
        cls.s=QuietTestServer(("127.0.0.1",0),Health)
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(cls.p/"server.pem",cls.p/"server.key")
        ctx.load_verify_locations(cls.p/"ca.pem")
        ctx.verify_mode=ssl.CERT_REQUIRED
        cls.s.socket=ctx.wrap_socket(cls.s.socket,server_side=True)
        cls.thread=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown();cls.s.server_close();cls.thread.join();cls.tmp.cleanup()
    def reg(self, **updates):
        row={"peer_id":"authorized-peer","host":"localhost","port":self.s.server_port,
             "sha256":self.pin,"active":True,**updates}
        return load_registry({"devices":[row]})
    def status(self, online=True):
        return {"Peer":{"key1":{"ID":"authorized-peer","Online":online,"DNSName":"untrusted.invalid"},
                        "key2":{"ID":"stranger","Online":True}}}
    def call(self,r):
        return probe(r["authorized-peer"], self.p/"ca.pem", self.p/"client.pem", self.p/"client.key")
    def test_scan_cannot_set_endpoint(self):
        rows=online_enrolled(self.status(),self.reg())
        self.assertEqual([x.host for x in rows],["localhost"])
    def test_offline_and_revoked_skipped(self):
        self.assertEqual(online_enrolled(self.status(False),self.reg()),[])
        self.assertEqual(online_enrolled(self.status(),self.reg(active=False)),[])
    def test_mutual_tls_health(self):
        self.assertEqual(self.call(self.reg()),"HEALTH_OK")
    def test_bad_pin_denied_before_http(self):
        n=Health.requests
        self.assertEqual(self.call(self.reg(sha256="0"*64)),"DENIED")
        self.assertEqual(Health.requests,n)
    def test_hostname_mismatch_denied(self):
        self.assertEqual(self.call(self.reg(host="127.0.0.1")),"DENIED")
    def test_revoked_denied(self):
        self.assertEqual(self.call(self.reg(active=False)),"DENIED")
    def test_no_client_certificate_denied(self):
        self.assertEqual(probe(self.reg()["authorized-peer"],self.p/"ca.pem",None,None),"DENIED")
    def test_server_rejects_uncredentialed_client(self):
        n=Health.requests
        ctx=ssl.create_default_context(cafile=str(self.p/"ca.pem"))
        conn=http.client.HTTPSConnection("localhost",self.s.server_port,context=ctx,timeout=2)
        try:
            with self.assertRaises((ssl.SSLError, ConnectionError, http.client.RemoteDisconnected)):
                conn.request("GET","/health")
                conn.getresponse()
        finally:
            conn.close()
        self.assertEqual(Health.requests,n)
    def test_duplicate_enrollment_denied(self):
        row={"peer_id":"a","host":"localhost","port":443,"sha256":self.pin,"active":True}
        with self.assertRaises(ValueError):load_registry({"devices":[row,row]})
    def test_invalid_scope_or_host_rejected(self):
        with self.assertRaises(ValueError):self.reg(path="/wallet")
        with self.assertRaises(ValueError):self.reg(host="https://evil.invalid/")
    def test_malformed_discovery_rejected(self):
        with self.assertRaises(ValueError):online_enrolled({"Peer":[]},self.reg())
    def test_boolean_not_integer(self):
        with self.assertRaises(ValueError):self.reg(port=True)
    def test_duplicate_discovery_rejected(self):
        s=self.status();s["Peer"]["key2"]["ID"]="authorized-peer"
        with self.assertRaises(ValueError):online_enrolled(s,self.reg())

if __name__=="__main__": unittest.main()
