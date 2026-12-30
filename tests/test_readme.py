import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_links  # noqa: E402

README = (ROOT / "README.md").read_text(encoding="utf-8")


class ReadmeTests(unittest.TestCase):
    def setUp(self):
        self.links = check_links.extract_links(README)
        self.external = check_links.external_links(self.links)

    def test_has_enough_resources(self):
        self.assertGreaterEqual(len(self.external), 100)

    def test_all_external_links_use_https(self):
        insecure = [l for l in self.external if not l.startswith("https://")]
        self.assertEqual(insecure, [])

    def test_no_affiliate_or_tracking_parameters(self):
        flagged = {l: check_links.suspicious(l) for l in self.external if check_links.suspicious(l)}
        self.assertEqual(flagged, {})

    def test_no_duplicate_external_links(self):
        raw = [l for l in self.links if l.startswith("http")]
        dupes = sorted({l for l in raw if raw.count(l) > 1})
        self.assertEqual(dupes, [])

    def test_internal_anchors_exist(self):
        headings = re.findall(r"^#+\s+(.*)$", README, flags=re.M)
        slugs = {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in headings}
        anchors = [l[1:] for l in self.links if l.startswith("#")]
        missing = [a for a in anchors if a not in slugs]
        self.assertEqual(missing, [])

    def test_required_sections(self):
        self.assertIn("## Need a ready-made Excel version?", README)
        self.assertIn("https://savaeyon-coder.github.io/", README)
        self.assertIn("License-MIT", README)

    def test_license_is_mit(self):
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))


class HelperTests(unittest.TestCase):
    def test_extract_and_dedupe(self):
        text = "[a](https://a.example/) [b](https://a.example/) [c](#local) [d](LICENSE)"
        self.assertEqual(check_links.external_links(check_links.extract_links(text)), ["https://a.example/"])

    def test_suspicious(self):
        self.assertTrue(check_links.suspicious("https://x.example/?ref=abc"))
        self.assertFalse(check_links.suspicious("https://x.example/page"))


if __name__ == "__main__":
    unittest.main()
