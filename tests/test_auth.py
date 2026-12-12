import tempfile
import unittest
from pathlib import Path
from app import auth

class OwnerAuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.conn = auth.connect(Path(self.temp.name) / "app.sqlite3")

    def tearDown(self):
        self.conn.close()
        self.temp.cleanup()

    def test_one_owner_only(self):
        self.assertFalse(auth.owner_exists(self.conn))
        auth.create_owner(self.conn, "Owner@Example.com", "very-long-test-password")
        self.assertTrue(auth.owner_exists(self.conn))
        with self.assertRaises(ValueError):
            auth.create_owner(self.conn, "second@example.com", "another-long-password")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0], 1)

    def test_password_authentication(self):
        auth.create_owner(self.conn, "owner@example.com", "very-long-test-password")
        self.assertIsNone(auth.authenticate(self.conn, "owner@example.com", "wrong"))
        self.assertIsNone(auth.authenticate(self.conn, "unknown@example.com", "wrong"))
        self.assertIsNotNone(auth.authenticate(self.conn, "OWNER@example.com", "very-long-test-password"))

    def test_sessions_expire_and_revoke(self):
        auth.create_owner(self.conn, "owner@example.com", "very-long-test-password")
        account_id = auth.authenticate(self.conn, "owner@example.com", "very-long-test-password")
        token, csrf = auth.create_session(self.conn, account_id)
        self.assertEqual(auth.session_for(self.conn, token)[1], csrf)
        self.assertIsNone(auth.session_for(self.conn, token + "x"))
        auth.revoke_session(self.conn, token)
        self.assertIsNone(auth.session_for(self.conn, token))

    def test_rejects_short_password(self):
        with self.assertRaises(ValueError):
            auth.create_owner(self.conn, "owner@example.com", "short")

    def test_persistence(self):
        auth.create_owner(self.conn, "owner@example.com", "very-long-test-password")
        new_conn = auth.connect(Path(self.temp.name) / "app.sqlite3")
        try:
            self.assertTrue(auth.owner_exists(new_conn))
        finally:
            new_conn.close()
