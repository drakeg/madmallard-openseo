import io
import unittest
from app import upstream

class FakeResponse:
    status = 200
    def __init__(self, content):
        self.source = io.BytesIO(content)
    def read(self, limit):
        return self.source.read(limit)
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass

class UpstreamTests(unittest.TestCase):
    def test_allowlisted_local_upstream_only(self):
        self.assertEqual(upstream.safe_base("http://host.docker.internal:8032"), "http://host.docker.internal:8032")
        for uri in ["https://example.com", "http://example.com:8032",
                    "http://127.0.0.1:8080", "http://localhost:8032/admin",
                    "http://user:secret@localhost:8032", "http://localhost:8032?redirect=1"]:
            with self.subTest(uri=uri), self.assertRaises(ValueError):
                upstream.safe_base(uri)

    def test_success_and_fixed_health_route(self):
        observed = []
        def transport(request, timeout):
            observed.append((request.full_url, request.get_method(), timeout))
            return FakeResponse(b'{"status":"ok","version":"0.1.31"}')
        self.assertEqual(upstream.health(transport=transport),
                         {"connected":True, "version":"0.1.31"})
        self.assertEqual(observed, [("http://host.docker.internal:8032/api/health","GET",3)])

    def test_cannot_reflect_unsafe_version(self):
        def transport(*_args, **_kwargs):
            return FakeResponse(b'{"status":"ok","version":"<script>"}')
        self.assertEqual(upstream.health(transport=transport)["version"], "unavailable")

    def test_errors_are_safe(self):
        def transport(*_args, **_kwargs):
            raise OSError("token=secret-do-not-show")
        self.assertEqual(upstream.health(transport=transport),
                         {"connected":False, "reason":"unreachable"})
        self.assertEqual(upstream.health("http://example.com:8032"),
                         {"connected":False, "reason":"invalid_configuration"})

    def test_nonready_and_bad_json(self):
        self.assertEqual(upstream.health(transport=lambda *a,**k: FakeResponse(b'{"status":"degraded"}')),
                         {"connected":False, "reason":"not_ready"})
        self.assertEqual(upstream.health(transport=lambda *a,**k: FakeResponse(b'<html>')),
                         {"connected":False, "reason":"unreachable"})
