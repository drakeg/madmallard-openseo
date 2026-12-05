import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "branding"
spec = importlib.util.spec_from_file_location("open_seo_brand_validator", SRC / "validate_brand.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class WhiteLabelContractTests(unittest.TestCase):
    def setUp(self):
        self.brand = json.loads((SRC / "example.json").read_text())

    def test_example_passes(self):
        self.assertEqual(module.validate(self.brand), [])

    def test_rejects_untrusted_image_url(self):
        self.brand["logo_url"] = "http://example.com/logo.svg"
        self.assertTrue(any("logo_url" in s for s in module.validate(self.brand)))

    def test_rejects_low_contrast(self):
        self.brand["text_color"] = self.brand["primary_color"]
        self.assertTrue(any("contrast" in s for s in module.validate(self.brand)))

    def test_rejects_unknown_fields(self):
        self.brand["api_key"] = "must-never-go-here"
        self.assertTrue(any("Unsupported" in s for s in module.validate(self.brand)))

    def test_rejects_non_hostname_domain(self):
        self.brand["domain"] = "https://example.com/path"
        self.assertTrue(any("domain" in s for s in module.validate(self.brand)))

    def test_rejects_incomplete_configuration(self):
        del self.brand["tenant_id"]
        self.assertTrue(any("tenant_id" in s for s in module.validate(self.brand)))


if __name__ == "__main__":
    unittest.main()
