"""Try both bundled illustrations and verify offline previews against the CLI."""
import json
import struct
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

if __package__:
    from .test_ghostbg import PROJECT, requires_renderer
else:
    from test_ghostbg import PROJECT, requires_renderer


class ExampleTests(unittest.TestCase):
    def test_illustrations_are_local_and_agree_with_the_preview(self):
        examples = PROJECT / "examples"
        html = (examples / "index.html").read_text()
        for name in ["fuji", "cappadocia", "guilin", "lofoten"]:
            with self.subTest(name=name):
                art = ET.parse(examples / (name + ".svg"))
                for item in art.iter():
                    self.assertNotIn(item.tag.split("}")[-1], {"script", "image", "foreignObject"})
                    for key, value in item.attrib.items():
                        if key.endswith("href"):
                            self.assertTrue(value.startswith("#"))
                self.assertIn(name + ".svg", html)
                credit = json.loads((examples / (name + ".json")).read_text())
                self.assertNotIn("photographer", credit)
                for field in ("place", "country", "place_zh", "country_zh", "illustrator"):
                    self.assertIn(credit[field], html)

    @requires_renderer
    def test_two_windows_in_both_languages(self):
        gallery = PROJECT / ".build/postcards"
        if not gallery.is_dir():
            self.skipTest("Run make demo for the postcard test")
        for language in ("en", "zh"):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as home:
                def run(*args, sid="0x01"):
                    env = dict(HOME=home, CFFIXED_USER_HOME=home, PATH="/usr/bin:/bin",
                               LANG="en_US.UTF-8", GHOSTBG_LANG=language, GHOSTTY_SURFACE_ID=sid)
                    return subprocess.check_output([PROJECT / "ghostbg", *args], env=env,
                                                   text=True, timeout=15).strip()

                run("init", gallery)
                run("set", "fuji")
                image = Path(home) / ".local/state/ghostty-wallpaper/next-image"
                self.assertEqual(struct.unpack(">II", image.read_bytes()[16:24]), (1920, 1080))
                self.assertNotEqual(image.read_bytes(), (gallery / "fuji.png").read_bytes())
                run("--startup")
                self.assertNotEqual(run("upcoming"), "fuji.png")
                run("set", "cappadocia")
                run("--startup", sid="0x02")
                self.assertEqual(run("current"), "fuji.png")
                line = "插画  Window Seat" if language == "zh" else "Art by Window Seat"
                names = ("富士山", "卡帕多奇亚") if language == "zh" else ("Mount Fuji", "Cappadocia")
                for sid, title in zip(("0x01", "0x02"), names):
                    result = run("credit", sid=sid)
                    self.assertTrue(result.startswith(title))
                    self.assertTrue(result.endswith(line))
                for name in ("guilin", "lofoten"):
                    info = json.loads((gallery / (name + ".png.json")).read_text())
                    title = info["place_zh" if language == "zh" else "place"]
                    self.assertTrue(run("credit", name).startswith(title))
