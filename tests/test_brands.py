import tempfile
import unittest
from pathlib import Path
from app import auth, brands, server

class BrandStorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = auth.connect(Path(self.tmp.name) / "state.sqlite")
        self.example = server.load_brand()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_default_and_persistence(self):
        self.assertEqual(brands.current(self.conn, self.example), self.example)
        changed = dict(self.example, company_name="Demo Client")
        self.assertEqual(brands.save(self.conn, changed), [])
        self.assertEqual(brands.current(self.conn, self.example)["company_name"], "Demo Client")
        self.conn.close()
        self.conn = auth.connect(Path(self.tmp.name) / "state.sqlite")
        self.assertEqual(brands.current(self.conn, self.example)["company_name"], "Demo Client")

    def test_invalid_values_do_not_overwrite(self):
        self.assertEqual(brands.save(self.conn, dict(self.example, logo_url="javascript:alert(1)")) != [], True)
        self.assertEqual(brands.current(self.conn, self.example), self.example)

    def test_rollback_to_previous_revision(self):
        self.assertEqual(brands.save(self.conn, dict(self.example, company_name="Brand One")), [])
        previous = brands.recent(self.conn)[0][0]
        self.assertEqual(brands.save(self.conn, dict(self.example, company_name="Brand Two")), [])
        self.assertTrue(brands.rollback(self.conn, previous))
        self.assertEqual(brands.current(self.conn, self.example)["company_name"], "Brand One")

    def test_rejects_unknown_fields(self):
        self.assertEqual(brands.rejected_fields({"api_key":"secret","csrf":"token"}), ["api_key"])
