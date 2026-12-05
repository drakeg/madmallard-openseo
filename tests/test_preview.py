import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "app"))
from server import load_brand, page

class PreviewTests(unittest.TestCase):
    def test_preview_contains_brand_name(self):
        brand = load_brand()
        html = page(brand)
        self.assertIn("Example Client", html)
        self.assertIn("Preview only", html)
        self.assertIn('name="robots" content="noindex,nofollow"', html)
    def test_escapes_customer_text(self):
        brand = load_brand()
        brand["company_name"] = "<script>alert(1)</script>"
        html = page(brand)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)

if __name__=="__main__":
    unittest.main()
