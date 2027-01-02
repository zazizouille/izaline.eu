import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

SITE_ROOT = Path(__file__).resolve().parent.parent


class TestIzalineSiteBuild(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = json.loads((SITE_ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))
        self.html_files = sorted(
            p for p in SITE_ROOT.rglob("*.html") if "node_modules" not in p.parts
        )

    def test_zero_external_tailwind_or_google_fonts_cdn(self) -> None:
        self.assertGreaterEqual(len(self.html_files), 45)
        for p in self.html_files:
            txt = p.read_text(encoding="utf-8")
            self.assertNotIn("cdn.tailwindcss.com", txt, f"Tailwind CDN still present in {p}")
            self.assertNotIn("fonts.googleapis.com", txt, f"Google Fonts CDN still present in {p}")
            self.assertIn('/css/site.min.css', txt, f"Compiled CSS missing in {p}")
            self.assertIn('Content-Security-Policy', txt, f"CSP meta missing in {p}")
            self.assertIn('rel="icon"', txt, f"Favicon missing in {p}")
            self.assertIn('rel="canonical"', txt, f"Canonical missing in {p}")
            self.assertIn('property="og:title"', txt, f"OG title missing in {p}")
            self.assertIn('skip-link', txt, f"Skip link missing in {p}")
            self.assertIn('© 2027', txt, f"Outdated copyright year in {p}")
            self.assertNotIn("Certified CEFR", txt, f"Forbidden CEFR claim in {p}")

    def test_core_static_assets_and_security_files_exist(self) -> None:
        for rel in [
            "css/site.min.css",
            "favicon.ico",
            "favicon.svg",
            "apple-touch-icon.png",
            "robots.txt",
            "llms.txt",
            "404.html",
            ".well-known/security.txt",
            ".gitignore",
            "images/og-izaline-catalog.jpg",
            "images/cover-vagn-op.webp",
            "images/cover-det-forkerte-hjem.webp",
            "images/cover-a-study-in-scarlet.webp",
            "js/site-nav.js",
            "js/amazon-router.js",
            "js/audio-player.js",
        ]:
            fp = SITE_ROOT / rel
            self.assertTrue(fp.is_file() and fp.stat().st_size > 0, f"Missing or empty: {rel}")

        self.assertTrue((SITE_ROOT / ".nojekyll").is_file(), "Missing .nojekyll (needed for /.well-known/ on GitHub Pages)")
        self.assertFalse((SITE_ROOT / "dist" / "daily_news").exists(), "Staged MP4 reels should not exist in repo")
        self.assertLess((SITE_ROOT / "css" / "site.min.css").stat().st_size, 80_000)

    def test_all_books_have_book_pages_audio_portals_and_cross_sells(self) -> None:
        for book in self.catalog["books"]:
            bp = SITE_ROOT / book["book_page_path"].lstrip("/") / "index.html"
            ap = SITE_ROOT / book["audio_page_path"].lstrip("/") / "index.html"
            self.assertTrue(bp.is_file(), f"Missing book page: {bp}")
            self.assertTrue(ap.is_file(), f"Missing audio portal: {ap}")

            bp_txt = bp.read_text(encoding="utf-8")
            ap_txt = ap.read_text(encoding="utf-8")
            self.assertIn('lang="da"', bp_txt)
            self.assertIn('lang="da"', ap_txt)
            self.assertIn('data-amazon-store-select', bp_txt)
            self.assertIn('data-amazon-review-asin', ap_txt)
            self.assertIn('<footer', ap_txt)
            self.assertNotIn("€2.99", bp_txt)
            self.assertNotIn("€2.99", ap_txt)

    def test_words_data_fixes_and_lean_payload(self) -> None:
        words_html = (SITE_ROOT / "words" / "index.html").read_text(encoding="utf-8")
        self.assertLess(len(words_html.encode("utf-8")), 200_000, "words/index.html should be lean (<200 KB)")
        self.assertIn('lang="da"', words_html)
        self.assertIn("nextQTimeout", words_html)
        self.assertIn("usedLemma", words_html)
        self.assertIn("Click again to confirm reset", words_html)

        data = json.loads((SITE_ROOT / "data" / "words_catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["words"]), 300)
        by_id = {w["id"]: w for w in data["words"]}
        self.assertEqual(by_id["071-drikke-noun"]["display"], "en drik (drikke)")
        self.assertEqual(by_id["063-finde"]["display"], "at finde (finder)")

    def test_news_archive_canonical_categories_webp_and_podcast_rss(self) -> None:
        news_idx = (SITE_ROOT / "news" / "index.html").read_text(encoding="utf-8")
        pills = re.findall(r'data-filter="([^"]+)"', news_idx)
        self.assertLessEqual(len(pills), 7, f"Too many category pills: {pills}")
        self.assertIn("hero.webp", news_idx)
        self.assertNotIn("/audio/vagn-op/", news_idx.split("<main")[0])

        feed_root = ET.fromstring((SITE_ROOT / "news" / "feed.xml").read_text(encoding="utf-8"))
        enclosures = feed_root.findall(".//item/enclosure")
        self.assertGreaterEqual(len(enclosures), 15, "RSS feed should include audio enclosures")

        # Verify zero social CTA copy bleed and zero unsafe quiz innerHTML in news articles
        for art in (SITE_ROOT / "news").glob("*/index.html"):
            txt = art.read_text(encoding="utf-8")
            self.assertNotIn("Skriv JA eller NEJ", txt, f"Social CTA bleed in {art}")
            self.assertNotIn("title.innerHTML =", txt, f"Unsafe innerHTML sink in {art}")
            self.assertTrue((art.parent / "hero.webp").is_file(), f"Missing hero.webp in {art.parent}")

    def test_sitemap_xml_valid_and_complete(self) -> None:
        root = ET.fromstring((SITE_ROOT / "sitemap.xml").read_text(encoding="utf-8"))
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = {el.text for el in root.findall("sm:url/sm:loc", ns)}
        for must_have in [
            "https://izaline.eu/",
            "https://izaline.eu/audio/",
            "https://izaline.eu/audio/vagn-op/",
            "https://izaline.eu/audio/det-forkerte-hjem/",
            "https://izaline.eu/audio/a-study-in-scarlet/",
            "https://izaline.eu/books/vagn-op/",
            "https://izaline.eu/books/det-forkerte-hjem/",
            "https://izaline.eu/books/en-studie-i-roedt/",
            "https://izaline.eu/news/",
            "https://izaline.eu/words/",
            "https://izaline.eu/privacy.html",
        ]:
            self.assertIn(must_have, locs, f"Missing from sitemap.xml: {must_have}")

    def test_privacy_discloses_all_active_processors(self) -> None:
        priv = (SITE_ROOT / "privacy.html").read_text(encoding="utf-8")
        for proc in ["Formspree", "Umami Cloud", "Cloudflare", "GitHub Pages", "localStorage", "TikTok", "YouTube"]:
            self.assertIn(proc, priv, f"privacy.html missing disclosure for {proc}")

    def test_all_inline_scripts_pass_node_syntax_check(self) -> None:
        import subprocess
        import tempfile

        checked = 0
        for p in [
            SITE_ROOT / "index.html",
            SITE_ROOT / "words" / "index.html",
            SITE_ROOT / "news" / "index.html",
            SITE_ROOT / "audio" / "vagn-op" / "index.html",
            SITE_ROOT / "audio" / "a-study-in-scarlet" / "index.html",
            SITE_ROOT / "books" / "en-studie-i-roedt" / "index.html",
            *sorted((SITE_ROOT / "news").glob("2027-*/index.html")),
        ]:
            if not p.is_file():
                continue
            txt = p.read_text(encoding="utf-8")
            for idx, m in enumerate(re.finditer(r"<script(?![^>]*(?:src=|application/(?:ld\+)?json))[^>]*>(.*?)</script>", txt, re.S)):
                body = m.group(1).strip()
                if not body:
                    continue
                with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=True) as tf:
                    tf.write(body)
                    tf.flush()
                    res = subprocess.run(["node", "--check", tf.name], capture_output=True, text=True)
                    self.assertEqual(res.returncode, 0, f"Inline JS syntax error in {p} script #{idx}: {res.stderr}")
                    checked += 1
        self.assertGreaterEqual(checked, 5)


if __name__ == "__main__":
    unittest.main()
