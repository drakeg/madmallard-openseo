import http.client
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlencode
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from app import auth, server

class BrowserAuthWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.db_patch = patch.object(auth, "DB_PATH", Path(cls.temp.name) / "state.sqlite")
        cls.db_patch.start()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.httpd.preview = server.page(server.load_brand())
        cls.httpd.brand = server.load_brand()
        cls.httpd.failures = {}
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join()
        cls.db_patch.stop()
        cls.temp.cleanup()

    def request(self, method, path, data=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.httpd.server_port)
        payload = urlencode(data) if isinstance(data, dict) else data
        h = dict(headers or {})
        if data is not None:
            h["Content-Type"] = "application/x-www-form-urlencoded"
        connection.request(method, path, body=payload, headers=h)
        response = connection.getresponse()
        body = response.read().decode()
        result = (response.status, response.getheaders(), body)
        connection.close()
        return result

    def test_owner_login_and_logout(self):
        code, _, content = self.request("GET", "/login")
        self.assertEqual(code, 200)
        self.assertIn("Owner setup required", content)
        self.assertEqual(self.request("GET", "/dashboard")[0], 303)
        self.assertEqual(self.request("GET", "/integrations/open-seo")[0], 303)
        with auth.connect() as conn:
            auth.create_owner(conn, "owner@example.com", "long-testing-password")
        self.assertEqual(self.request("POST", "/login", {"email":"owner@example.com","password":"invalid"})[0], 401)
        status, headers, _ = self.request("POST", "/login", {"email":"owner@example.com","password":"long-testing-password"})
        self.assertEqual(status, 303)
        cookie = next(value for k, value in headers if k.lower() == "set-cookie")
        self.assertIn("HttpOnly", cookie)
        token = cookie.split(";", 1)[0]
        status, _, dashboard = self.request("GET", "/dashboard", headers={"Cookie":token})
        self.assertEqual(status, 200)
        self.assertIn("Owner dashboard", dashboard)
        from unittest.mock import patch
        with patch("app.upstream.health", return_value={"connected":True,"version":"0.1.31"}) as probe:
            check_code, _, check_body = self.request("GET", "/integrations/open-seo", headers={"Cookie":token})
            self.assertEqual(check_code, 200)
            self.assertIn("0.1.31", check_body)
            probe.assert_called_once()
        with auth.connect() as conn:
            csrf = auth.session_for(conn, token.split("=",1)[1])[1]
        settings_path = "/settings/branding"
        self.assertEqual(self.request("GET", settings_path)[0], 303)
        settings_status, _, settings_content = self.request("GET", settings_path, headers={"Cookie":token})
        self.assertEqual(settings_status, 200)
        self.assertIn("Brand settings", settings_content)
        from app.server import load_brand
        data = dict(load_brand(), company_name="Customer Branded SEO")
        self.assertEqual(self.request("POST", settings_path, dict(data, csrf="bad"), {"Cookie":token})[0], 403)
        self.assertEqual(self.request("POST", settings_path, dict(data, csrf=csrf), {"Cookie":token})[0], 303)
        self.assertIn("Customer Branded SEO", self.request("GET", "/")[2])
        from app import brands
        with auth.connect() as conn:
            version = brands.recent(conn)[0][0]
        alternate = dict(data, company_name="Other Client")
        self.assertEqual(self.request("POST", settings_path, dict(alternate, csrf=csrf), {"Cookie":token})[0], 303)
        self.assertIn("Other Client", self.request("GET", "/")[2])
        rollback_path = "/settings/branding/rollback"
        self.assertEqual(self.request("POST", rollback_path, {"csrf":"bad", "revision_id":str(version)}, {"Cookie":token})[0], 403)
        self.assertEqual(self.request("POST", rollback_path, {"csrf":csrf, "revision_id":str(version)}, {"Cookie":token})[0], 303)
        self.assertIn("Customer Branded SEO", self.request("GET", "/")[2])
        self.assertIn("Restore revision", self.request("GET", settings_path, headers={"Cookie":token})[2])
        self.assertEqual(self.request("POST", settings_path, dict(data, logo_url="javascript:alert(1)", csrf=csrf), {"Cookie":token})[0], 400)
        self.assertIn("Customer Branded SEO", self.request("GET", "/")[2])
        self.assertEqual(self.request("POST", "/logout", {"csrf":"wrong"}, {"Cookie":token})[0], 403)
        self.assertEqual(self.request("POST", "/logout", {"csrf":csrf}, {"Cookie":token})[0], 303)
        self.assertEqual(self.request("GET", "/dashboard", headers={"Cookie":token})[0], 303)

if __name__ == "__main__":
    unittest.main()
