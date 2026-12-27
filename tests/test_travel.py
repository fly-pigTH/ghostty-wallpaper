"""Rotation, style preferences and the picker protocol in temporary homes."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .test_ghostbg import PROJECT, pixel, requires_renderer
else:
    from test_ghostbg import PROJECT, pixel, requires_renderer


class TravelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ghostbg-travel-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.gallery = self.home / "My 旅行"
        self.gallery.mkdir()
        self.root = self.home / ".local/state/ghostty-wallpaper"
        self.state = self.root / "state"
        self.slot = self.root / "next-image"
        self.project = PROJECT

    def cli(self, *args, sid=0, lang="en", error=False, warning=False):
        env = dict(HOME=str(self.home), ZDOTDIR=str(self.home), CFFIXED_USER_HOME=str(self.home),
                   GHOSTTY_SURFACE_ID=f"0x{sid:x}", GHOSTBG_LANG=lang, LANG="en_US.UTF-8",
                   PATH="/usr/bin:/bin:/usr/sbin:/sbin")
        result = subprocess.run([self.project / "ghostbg", *args], env=env, cwd=self.home,
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, int(error), result.stderr or result.stdout)
        if error:
            self.assertFalse(result.stdout)
        return (result.stderr if error or warning else result.stdout).rstrip("\n")

    def populate(self, *names):
        for i, name in enumerate(names, 1):
            image = self.gallery / name
            image.parent.mkdir(exist_ok=True, parents=True)
            image.write_bytes(pixel(i))
        self.cli("init", self.gallery)

    def isolated_project(self):
        self.project = self.home / "Window Seat"
        (self.project / ".build").mkdir(parents=True)
        for name in ["ghostbg", "catalog.json"]:
            shutil.copy(PROJECT / name, self.project / name)

    def flags(self, sid=0):
        rows = {}
        for row in self.cli("--picker-list", sid=sid, lang="zh").splitlines():
            key, absolute, current, queued, pinned = row.split("\t")
            self.assertEqual(absolute, str(self.gallery / key))
            rows[key] = current + queued + pinned
        return rows

    def test_pin_preserves_the_round_and_records_windows(self):
        self.populate("a.png", "b.png", "c.png")
        self.cli("set", "a")
        self.cli("--startup", sid=1)
        self.cli("pin", sid=1)
        for sid in range(2, 7):
            self.cli("--startup", sid=sid)
            self.assertEqual(self.cli("current", sid=sid), "a.png")
        self.cli("refresh")
        self.assertEqual(self.flags(6)["a.png"], "111")
        self.assertEqual(self.state.read_text().count("\nseen "), 1)
        self.cli("unpin")
        remaining = self.cli("upcoming")
        self.cli("--startup", sid=7)
        self.assertEqual({remaining, self.cli("upcoming")}, {"b.png", "c.png"})
        self.assertEqual(self.cli("current", sid=1), "a.png")

    def test_manual_choices_and_missing_pins(self):
        self.populate("a.png", "b.png")
        self.cli("set", "a")
        self.cli("pin")   # No window record. Pin the queued photo.
        self.assertEqual(self.flags()["a.png"], "011")
        self.cli("next")
        self.assertEqual(self.flags()["b.png"], "010")
        self.cli("pin", "a")
        self.cli("set", "b")
        self.assertEqual(self.flags()["b.png"], "010")
        self.cli("pin", "a")
        (self.gallery / "a.png").unlink()
        self.cli("--startup", sid=1)
        self.assertEqual(self.flags(), {"b.png": "010"})
        self.cli("pin", sid=1, error=True)
        self.cli("pin", "b")
        self.cli("off")
        self.cli("init")
        self.assertEqual(self.flags()["b.png"], "010")
        self.cli("pin", "b")
        self.gallery = self.home / "other"
        self.populate("b.png")
        self.assertEqual(self.flags()["b.png"], "010")

    def test_back_skips_repeats_and_missing_files_and_releases_pin(self):
        self.populate("a.png", "b.png", "c.png")
        self.cli("back", error=True)
        for sid, name in enumerate(["a", "b", "c", "c"], 1):
            self.cli("set", name)
            self.cli("--startup", sid=sid)
        self.cli("pin", sid=4)
        self.cli("back", sid=4)
        self.assertEqual(self.flags(4)["b.png"], "010")
        (self.gallery / "b.png").unlink()
        self.cli("back", sid=4)
        self.assertEqual(self.cli("upcoming"), "a.png")
        (self.gallery / "a.png").unlink()
        previous = self.state.read_bytes(), self.slot.read_bytes()
        self.cli("back", sid=4, lang="zh", error=True)
        self.assertEqual((self.state.read_bytes(), self.slot.read_bytes()), previous)

    def test_style_is_persistent_and_rotation_works_without_a_renderer(self):
        self.isolated_project()
        self.assertEqual(self.cli("style"), "comfort")
        self.cli("style", "other", error=True)
        self.assertFalse(self.root.exists())
        self.assertIn("make", self.cli("style", "focus", lang="zh", warning=True))
        self.assertFalse(self.slot.exists())
        self.populate("a.png", "b.png")
        self.assertEqual(self.cli("style"), "focus")
        self.cli("--startup")
        self.assertNotEqual(self.cli("current"), self.cli("upcoming"))
        self.cli("off")
        self.cli("init")
        self.assertEqual(self.cli("style"), "focus")

    @requires_renderer
    def test_style_updates_the_queued_copy_only_for_credited_photos(self):
        image = self.gallery / "lake.png"
        original = pixel(106, 640, 400)
        image.write_bytes(original)
        sidecar = image.with_suffix(".png.json")
        sidecar.write_text('{"place":"Lake","country":"Canada","photographer":"Test"}')
        self.cli("init", self.gallery)
        self.cli("pin", "lake")
        default = self.slot.read_bytes()
        copies = set()
        for style in ["focus", "vivid", "comfort"]:
            self.cli("style", style)
            self.assertEqual(self.cli("style"), style)
            self.assertEqual(self.flags()["lake.png"], "011")
            copies.add(self.slot.read_bytes())
        self.assertEqual(len(copies), 3)
        self.assertEqual(self.slot.read_bytes(), default)
        self.assertEqual(image.read_bytes(), original)
        sidecar.unlink()
        self.cli("style", "focus")
        self.assertEqual(self.slot.read_bytes(), original)

    def test_picker_list_is_read_only_exact_and_requires_a_gallery(self):
        self.assertIn("init", self.cli("--picker-list", error=True))
        self.assertFalse(self.root.exists())
        self.populate()
        self.assertIn("PNG", self.cli("--picker-list", lang="zh", error=True))
        self.populate("-lake.png", "sub/-lake.png", "黄 山 [1].png", "a\tb.png", "bad\nline.png")
        self.cli("set", "-lake.png")
        self.cli("--startup")
        self.cli("pin", "-lake", error=True)
        self.cli("pin", "sub/-lake.png")
        previous = self.state.read_bytes(), self.slot.read_bytes()
        self.assertEqual(self.flags(), {"-lake.png": "100", "sub/-lake.png": "011", "黄 山 [1].png": "000"})
        self.assertEqual((self.state.read_bytes(), self.slot.read_bytes()), previous)
        self.cli("pin", "-lake.png")
        self.assertEqual(self.flags()["-lake.png"], "111")
        self.cli("off")
        self.cli("--picker-list", error=True)

    def test_picker_receives_absolute_paths_and_can_call_back_without_a_lock(self):
        self.isolated_project()
        self.assertIn("make", self.cli("pick", error=True))
        self.populate("a.png", "b.png")
        self.cli("style", "vivid")
        picker = self.project / ".build/picker"
        picker.write_text('''#!/bin/zsh -ef
[[ $# == 2 && $1 == "${0:A:h:h}/ghostbg" && $2 == "${0:A:h:h}/catalog.json" ]] || exit 2
[[ $("$1" style) == vivid && $GHOSTBG_LANG == zh ]] || exit 3
"$1" --picker-list >/dev/null
"$1" pin "a.png"
''')
        picker.chmod(0o700)
        self.cli("pick", lang="zh")
        self.assertEqual(self.flags()["a.png"], "011")


if __name__ == "__main__":
    unittest.main()
