"""Check the Chinese photo index, sidecars and rendered captions offline."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .test_ghostbg import PROJECT, RENDERER, credit_text, photo_row, pixel, requires_renderer
else:
    from test_ghostbg import PROJECT, RENDERER, credit_text, photo_row, pixel, requires_renderer


CATALOG = PROJECT / "catalog.json"


class CatalogTests(unittest.TestCase):
    def test_chinese_photo_index(self):
        entries = json.loads(CATALOG.read_text())
        index = (PROJECT / "PHOTOS.zh-CN.md").read_text()
        rows = [line for line in index.splitlines() if line.startswith("| ") and "](https://" in line]
        self.assertCountEqual(rows, [photo_row(entry, chinese=True) for entry in entries])
        for entry in entries:
            for key in ("place_zh", "country_zh"):
                self.assertRegex(entry[key], r"[\u4e00-\u9fff]")


@requires_renderer
class CaptionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ghostbg-captions-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.original = pixel(0, 960, 600)
        self.image = self.home / "coast.png"
        self.image.write_bytes(self.original)
        self.sidecar = self.image.with_suffix(".png.json")

    def renderer(self, action, lang="zh", ok=True):
        env = dict(HOME=str(self.home), CFFIXED_USER_HOME=str(self.home),
                   PATH="/usr/bin:/bin", LANG="en_US.UTF-8", GHOSTBG_LANG=lang)
        result = subprocess.run([RENDERER, CATALOG, self.image, action], env=env,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stderr or result.stdout)
        return (result.stdout if ok else result.stderr).rstrip("\n")

    def test_translated_catalog_preserves_public_byline_and_source(self):
        for entry in json.loads(CATALOG.read_text()):
            with self.subTest(work=entry["id"]):
                self.image = self.image.rename(self.home / (entry["id"] + ".png"))
                self.assertEqual(self.renderer("--credit"), credit_text(entry, chinese=True))

    def test_bilingual_sidecar_renders_distinct_reusable_copies(self):
        details = dict(place="Coast", country="New Zealand", photographer="林",
                       place_zh="海岸", country_zh="新西兰")
        self.sidecar.write_text(json.dumps(details))
        self.assertEqual(self.renderer("--credit", "en"), "Coast · New Zealand\nPhoto by 林")
        self.assertEqual(self.renderer("--credit"), "海岸 · 新西兰\n摄影  林")
        english = self.home / self.renderer(self.home, "en")
        chinese = self.home / self.renderer(self.home)
        self.assertNotEqual(english, chinese)
        self.assertNotEqual(english.read_bytes(), chinese.read_bytes())
        self.assertEqual(self.renderer(self.home, "en"), english.name)
        details["place_zh"] = "西海岸"
        self.sidecar.write_text(json.dumps(details))
        updated = self.home / self.renderer(self.home)
        self.assertNotEqual(updated.read_bytes(), chinese.read_bytes())
        self.assertEqual(self.image.read_bytes(), self.original)

    def test_optional_translations_and_invalid_input(self):
        self.assertIn("未找到署名", self.renderer("--credit"))
        details = dict(place="Coast", country="New Zealand", photographer="A")
        self.sidecar.write_text(json.dumps(details))
        self.assertEqual(self.renderer("--credit"), "Coast · New Zealand\n摄影  A")
        self.sidecar.write_text(json.dumps(dict(details, country_zh="新西兰")))
        self.assertEqual(self.renderer("--credit"), "Coast · 新西兰\n摄影  A")
        for invalid in (dict(country_zh=" "), dict(place_zh="海岸\n山峰"), dict(place_zh="X" * 101)):
            self.sidecar.write_text(json.dumps(dict(details, **invalid)))
            self.assertIn("单行", self.renderer("--credit", ok=False))

    def test_license_fields_are_paired_single_line_and_https(self):
        details = dict(place="Lake", country="Canada", photographer="A")
        terms = dict(license="CC BY 4.0", license_url="https://creativecommons.org/licenses/by/4.0/")
        self.sidecar.write_text(json.dumps(dict(details, **terms)))
        self.assertTrue(self.renderer("--credit").endswith("{license} · {license_url}".format(**terms)))
        for fields in (dict(license="CC BY"), dict(license_url=terms["license_url"]),
                       dict(terms, license="one\ntwo"), dict(terms, license_url="file:///tmp/license")):
            self.sidecar.write_text(json.dumps(dict(details, **fields)))
            self.renderer("--credit", ok=False)

    def test_joiners_in_names_preserve_spelling_but_controls_are_rejected(self):
        name = "حاجی\u200cپور"
        details = dict(place="Isfahan", country="Iran", photographer=name)
        self.sidecar.write_text(json.dumps(details))
        self.assertIn(name, self.renderer("--credit"))
        for unsafe in ("A\x1b[2J", "B\u202eC", "D\nE"):
            self.sidecar.write_text(json.dumps(dict(details, photographer=unsafe)))
            self.renderer("--credit", ok=False)
