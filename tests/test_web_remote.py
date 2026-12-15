import json
import unittest
from deployment.web_remote import create_app

class WebRemote(unittest.TestCase):
    def setUp(self):
        self.calls=[]
        def forward(path,method,body,token):
            self.calls.append((path,method,body,token))
            return 200,b'{"status":"ok","device_credential":"not-for-web"}'
        self.app=create_app("adega.home.arpa",forward=forward)
        self.client=self.app.test_client()
        self.base="https://adega.home.arpa:9445"
    def request(self,path,**kwargs):
        return self.client.open(path,base_url=self.base,**kwargs)
    def test_assets_and_csp(self):
        for path in ("/","/app.js","/style.css","/manifest.webmanifest","/arch.svg"):
            with self.request(path) as r:
                self.assertEqual(r.status_code,200)
                self.assertIn("frame-ancestors 'none'",r.headers["Content-Security-Policy"])
                self.assertEqual(r.headers["Cache-Control"],"no-store")
        self.assertEqual(self.request("/../../server.key").status_code,404)
    def test_origin(self):
        self.assertEqual(self.client.get("/",base_url="https://evil.example:9445").status_code,403)
        self.assertEqual(self.request("/api/v2/health",headers={"Origin":"https://evil.example"}).status_code,403)
        self.assertEqual(self.request("/api/v2/auth/login",method="POST",json={}).status_code,403)
        self.assertEqual(self.client.get("/",base_url="http://adega.home.arpa:9445").status_code,403)
        self.assertEqual(self.calls,[])
    def test_login_and_allowlist(self):
        r=self.request("/api/v2/auth/login",method="POST",json={"account":"owner"},headers={"Origin":self.base})
        self.assertEqual(r.status_code,200)
        self.assertNotIn("device_credential",r.json)
        self.assertEqual(self.request("/api/v2/audit").status_code,404)
        self.assertEqual(self.request("/api/v2/status").status_code,401)
        self.assertEqual(self.request("/api/v2/status",headers={"Authorization":"Bearer abc"}).status_code,200)
        self.assertEqual(self.calls[-1][-1],"Bearer abc")
    def test_control(self):
        r=self.request("/api/v2/actions",method="POST",json={"generation":1,"action":"pointer.move","args":{"dx":5,"dy":2}},headers={"Origin":self.base,"Authorization":"Bearer abc"})
        self.assertEqual(r.status_code,200)
        self.assertEqual(json.loads(self.calls[-1][2])["args"],{"dx":5,"dy":2})

if __name__=="__main__":
    unittest.main()
