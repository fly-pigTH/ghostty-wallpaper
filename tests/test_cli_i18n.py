"""Offline CLI behavior in both languages, using only a temporary gallery."""
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .test_ghostbg import COMMONS, PROJECT, pixel, requires_renderer
else:
    from test_ghostbg import COMMONS, PROJECT, pixel, requires_renderer


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ghostbg-cli-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.program = PROJECT / "ghostbg"
        self.gallery = self.home / "旅行 相册"
        self.gallery.mkdir()
        self.root = self.home / ".local/state/ghostty-wallpaper"

    def cli(self, *args, error=False, **language):
        env = dict(HOME=str(self.home), ZDOTDIR=str(self.home), CFFIXED_USER_HOME=str(self.home),
                   GHOSTTY_SURFACE_ID="0x1234", PATH="/usr/bin:/bin:/usr/sbin:/sbin")
        env.update(language)
        result = subprocess.run([self.program, *args], cwd=self.home, env=env,
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, int(error), result.stderr or result.stdout)
        return (result.stderr if error else result.stdout).rstrip("\n")

    def test_language_precedence_and_help(self):
        en = self.cli("--help")
        zh = self.cli("help", LANG="zh_CN.UTF-8")
        self.assertTrue(en.startswith("See the world while you code."))
        self.assertTrue(zh.startswith("写代码的时候，去看看这个世界。"))
        self.assertIn("ghostbg places", zh)
        self.assertEqual(en, self.cli("-h", LANG="de_DE.UTF-8"))
        self.assertEqual(zh, self.cli("-h", LANG="en_US.UTF-8", LC_MESSAGES="zh_CN.UTF-8"))
        self.assertEqual(en, self.cli("-h", LC_ALL="C", LC_MESSAGES="zh_CN.UTF-8"))
        self.assertEqual(zh, self.cli("-h", GHOSTBG_LANG="zh", LC_ALL="C"))
        self.assertEqual(en, self.cli("-h", GHOSTBG_LANG="en", LC_ALL="zh_CN.UTF-8"))
        self.assertIn("用法", self.cli("places", "a", "b", error=True, GHOSTBG_LANG="zh"))
        self.assertFalse(self.root.exists())

    def test_source_line_preserves_unicode_in_c_locale(self):
        project = self.home / "独立验收 São Miguel's $HOME"
        project.mkdir()
        self.program = shutil.copy(PROJECT / "ghostbg", project / "ghostbg")
        (project / "hook.zsh").write_text("print -r -- 'hook loaded'\n")
        source = self.cli("init", self.gallery, LC_ALL="C").splitlines()[-1]
        self.assertTrue(source.startswith("source "))
        self.assertIn("独立验收", source)
        out = subprocess.check_output(["/bin/zsh", "-fc", source], text=True, cwd=self.home,
                                      env=dict(HOME=str(self.home), PATH="/bin:/usr/bin", LC_ALL="C"))
        self.assertEqual(out.strip(), "hook loaded")

    def test_optional_renderer_absent(self):
        self.program = shutil.copy(self.program, self.home / "ghostbg")
        self.assertIn("make", self.cli("places", error=True))
        self.assertIn("作品清单", self.cli("places", error=True, GHOSTBG_LANG="zh"))
        self.assertFalse(self.root.exists())
        (self.gallery / "湖.png").write_bytes(pixel(1))
        self.assertIn("make", self.cli("init", self.gallery, GHOSTBG_LANG="zh"))
        self.assertEqual(self.cli("upcoming"), "湖.png")

    def test_language_changes_keep_paths_and_setup_intact(self):
        name = "漓江 [1].png"
        (self.gallery / name).write_bytes(pixel(42))
        en = self.cli("init", self.gallery, GHOSTBG_LANG="en")
        zh = self.cli("init", GHOSTBG_LANG="zh")
        self.assertIn("图库目录", zh)
        for prefix in ["background-image", "source "]:
            lines = [line for line in en.splitlines() if line.startswith(prefix)]
            self.assertTrue(lines)
            self.assertEqual(lines, [line for line in zh.splitlines() if line.startswith(prefix)])
        self.assertEqual(self.cli("upcoming", GHOSTBG_LANG="zh"), name)
        self.assertEqual(self.cli("--startup", GHOSTBG_LANG="zh"), "")
        self.assertEqual(self.cli("current", GHOSTBG_LANG="en"), name)
        self.assertIn("未找到照片", self.cli("set", "no-such-photo", error=True, GHOSTBG_LANG="zh"))
        self.assertIn("暂停", self.cli("off", GHOSTBG_LANG="zh"))
        self.assertEqual(self.cli("upcoming", GHOSTBG_LANG="zh"), "纯色背景")

    @requires_renderer
    def test_places_search_in_both_languages_without_initialization(self):
        catalog = json.loads((PROJECT / "catalog.json").read_text())
        for lang in ("en", "zh"):
            records = self.cli("places", GHOSTBG_LANG=lang).split("\n\n")
            self.assertEqual(len(records), len(catalog))
            by_url = {record.splitlines()[2].strip(): record for record in records}
            for entry in catalog:
                with self.subTest(language=lang, work=entry["id"]):
                    result = by_url[entry["url"]]
                    for key in ("place", "country", "place_zh", "country_zh", "photographer"):
                        self.assertIn(entry[key], result)
                    self.assertIn(entry["id"] + ".jpg", result)
                    if entry["url"].startswith(COMMONS):
                        self.assertEqual(result.splitlines()[-1].strip(),
                                         "{license} · {license_url}".format(**entry))
                    else:
                        self.assertEqual(result.splitlines()[-1].strip(), entry["url"])
        for query in ["  VENice ", "威尼", "意大利", "matt benson", "v7JHNPed5ho"]:
            result = self.cli("places", query, LANG="zh_CN.UTF-8")
            venice, = [record for record in result.split("\n\n") if "v7JHNPed5ho.jpg" in record]
            self.assertTrue(venice.startswith("威尼斯"))
            self.assertIn("Matt Benson", venice)
            self.assertEqual(venice.count("https://"), 1)
        self.assertIn("Venice · Italy", self.cli("places", "威尼斯", GHOSTBG_LANG="en"))
        commons = next(entry for entry in catalog if entry["url"].startswith(COMMONS))
        result = self.cli("places", commons["id"], GHOSTBG_LANG="en")
        self.assertTrue(result.startswith(commons["place"]))
        self.assertIn(commons["url"], result)
        self.assertIn(commons["license_url"], result)
        self.assertIn("没有匹配", self.cli("places", "zzzzz", error=True, GHOSTBG_LANG="zh"))
        self.assertIn("No match", self.cli("places", "zzzzz", error=True))
        self.assertFalse(self.root.exists())

    def test_switching_galleries_forgets_old_relative_paths(self):
        other = self.home / "other"
        other.mkdir()
        (self.gallery / "lake.png").write_bytes(pixel(1))
        (other / "lake.png").write_bytes(pixel(2))
        self.cli("init", self.gallery)
        self.cli("--startup")
        self.cli("init", self.gallery)
        self.assertEqual(self.cli("current"), "lake.png")
        self.cli("init", other)
        self.assertIn("No photo", self.cli("current"))
        self.assertNotIn("*", self.cli("list"))
        self.assertEqual((self.root / "next-image").read_bytes(), pixel(2))

    @requires_renderer
    def test_current_credit_never_falls_back_to_another_file(self):
        photo = self.gallery / "lake.png"
        photo.write_bytes(pixel(1))
        self.cli("init", self.gallery)
        self.cli("--startup")
        photo.unlink()
        other = self.gallery / "sub/lake.png"
        other.parent.mkdir()
        other.write_bytes(pixel(2))
        other.with_suffix(".png.json").write_text(json.dumps(
            dict(place="Lake", country="Canada", photographer="Another Artist")))
        self.assertIn("no longer", self.cli("credit", error=True))
        self.assertIn("Another Artist", self.cli("credit", "lake.png"))

    def test_finder_lock_is_not_copied_to_queue(self):
        photo = self.gallery / "locked.png"
        photo.write_bytes(pixel(9))
        flags = photo.stat().st_flags
        try:
            os.chflags(photo, flags | stat.UF_IMMUTABLE)
        except OSError as exc:
            self.skipTest(f"Cannot lock files on this filesystem: {exc}")
        try:
            self.cli("init", self.gallery)
            slot = self.root / "next-image"
            self.assertEqual(slot.read_bytes(), pixel(9))
            self.assertFalse(slot.stat().st_flags & stat.UF_IMMUTABLE)
            self.assertTrue(photo.stat().st_flags & stat.UF_IMMUTABLE)
            self.cli("off")
        finally:
            os.chflags(photo, flags)


if __name__ == "__main__":
    unittest.main()
