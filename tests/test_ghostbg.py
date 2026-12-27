"""macOS integration tests. No network, real user settings or personal photos."""
import concurrent.futures
import json
import os
import pty
import shutil
import struct
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
APP = Path("/Applications/Ghostty.app/Contents/MacOS/ghostty")
RENDERER = PROJECT / ".build/signature"
requires_renderer = unittest.skipUnless(RENDERER.is_file(), "Run make for signature tests")
UNSPLASH = "https://unsplash.com/photos/"
COMMONS = "https://commons.wikimedia.org/?curid="


def photo_row(entry, *, chinese=False):
    location = "{place_zh} | {country_zh}" if chinese else "{place} | {country}"
    row = "| " + location + " | [{photographer}]({url}) | `{id}.jpg` |"
    if entry["url"].startswith(COMMONS):
        row += " [{license}]({license_url}) |"
    return row.format(**entry)


def credit_text(entry, *, chinese=False):
    text = ("{place_zh} · {country_zh}\n摄影  {photographer}\n{url}" if chinese else
            "{place} · {country}\nPhoto by {photographer}\n{url}")
    if entry.get("license") and entry.get("license_url"):
        text += "\n{license} · {license_url}"
    return text.format(**entry)


def pixel(value, width=1, height=1):
    """Generate a flat-color PNG test fixture without any image dependencies."""
    def chunk(name, data):
        return (struct.pack(">I", len(data)) + name + data
                + struct.pack(">I", zlib.crc32(name + data)))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    row = b"\0" + bytes([value, 0, 0]) * width
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(row * height)) + chunk(b"IEND", b""))


class WallpaperTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ghostbg-tests-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.gallery = self.home / ".config/ghostty/wallpapers"
        self.root = self.home / ".local/state/ghostty-wallpaper"
        self.state = self.root / "state"
        self.slot = self.root / "next-image"
        self.env = dict(HOME=str(self.home), ZDOTDIR=str(self.home), PATH="/usr/bin:/bin:/usr/sbin:/sbin",
                        CFFIXED_USER_HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / ".config"),
                        LANG="en_US.UTF-8", TERM="xterm-256color", TERM_PROGRAM="ghostty")

    def cli(self, *args, sid=0, ok=True):
        env = dict(self.env, GHOSTTY_SURFACE_ID=f"0x{sid:016x}")
        result = subprocess.run([PROJECT / "ghostbg", *args], env=env, cwd=self.home,
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stderr or result.stdout)
        return (result.stdout if ok else result.stderr).rstrip("\n")

    def populate(self, *names):
        for i, name in enumerate(names, 1):
            path = self.gallery / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(pixel(i % 256))

    def test_empty_then_added_then_removed(self):
        self.cli("list")
        self.assertFalse(self.root.exists())
        self.cli("init")
        blank = self.slot.read_bytes()
        self.assertTrue(blank.startswith(b"\x89PNG"))
        self.populate("Seaside.png")
        self.cli("--startup", sid=1)
        self.assertEqual(self.cli("upcoming"), "Seaside.png")
        self.assertEqual(self.slot.read_bytes(), pixel(1))
        (self.gallery / "Seaside.png").unlink()
        self.assertEqual(self.slot.read_bytes(), pixel(1))
        self.cli("--startup", sid=2)
        self.assertEqual(self.slot.read_bytes(), blank)
        self.assertEqual(self.cli("current", sid=2), "Seaside.png")

    def test_scan_custom_folder_and_ambiguous_names(self):
        self.gallery = self.home / "my pictures [A] São Miguel"
        self.populate("North A/Lake.PNG", "North B/Lake.png", ".hidden.png", ".dir/x.png",
                      "line\nbreak.png", "skip.webp", "$(touch OOPS) [1]*.png")
        (self.gallery / "not-an-image.JPG").write_text("text")
        (self.gallery / "alias.png").symlink_to(self.gallery / "North A/Lake.PNG")
        (self.gallery / "loop").symlink_to(self.gallery)
        self.cli("init", self.gallery)
        self.assertEqual(len(self.cli("list").splitlines()), 3)
        self.assertIn("Ambiguous", self.cli("set", "Lake", ok=False))
        self.cli("set", "../unlisted.png", ok=False)
        self.cli("set", "North B/Lake.png")
        self.assertEqual(self.slot.read_bytes(), pixel(2))
        self.cli("$(touch OOPS) [1]*")
        self.assertEqual(self.cli("upcoming"), "$(touch OOPS) [1]*.png")
        self.assertFalse((self.home / "OOPS").exists())
        self.cli("init")
        self.assertEqual(len(self.cli("list").splitlines()), 3)

    def test_jpeg_extensions_and_single_file_update(self):
        self.populate("test.png")
        jpeg = self.gallery / "Night.JpEg"
        subprocess.run(["/usr/bin/sips", "-s", "format", "jpeg", self.gallery / "test.png",
                        "--out", jpeg], check=True, capture_output=True, env=self.env)
        shutil.copyfile(jpeg, self.gallery / "other.JPG")
        self.cli("init")
        self.assertEqual(len(self.cli("list").splitlines()), 3)
        self.cli("Night")
        self.assertEqual(self.slot.read_bytes(), jpeg.read_bytes())
        self.cli("next")
        self.assertNotEqual(self.cli("upcoming"), jpeg.name)
        jpeg.unlink()
        (self.gallery / "other.JPG").unlink()
        self.cli("refresh")
        (self.gallery / "test.png").write_bytes(pixel(42))
        self.cli("--startup")
        self.assertEqual(self.slot.read_bytes(), pixel(42))

    def test_cache_is_private_and_distinct_from_source(self):
        self.populate("shared.png")
        original = self.gallery / "shared.png"
        original.chmod(0o644)
        self.cli("init")
        self.assertFalse(self.slot.samefile(original))
        self.assertEqual(original.stat().st_mode & 0o777, 0o644)
        for file in [self.slot, self.state, self.root / "lock"]:
            self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o700)

    def test_catalog_and_source_links_agree(self):
        catalog = json.loads((PROJECT / "catalog.json").read_text())
        index = (PROJECT / "PHOTOS.md").read_text()
        for field in ("id", "sha256", "url"):
            self.assertEqual(len({c[field] for c in catalog}), len(catalog))
        rows = [line for line in index.splitlines() if line.startswith("| ") and "](https://" in line]
        self.assertCountEqual(rows, [photo_row(entry) for entry in catalog])
        self.assertTrue(any(e["url"].startswith(UNSPLASH) for e in catalog))
        self.assertTrue(any(e["url"].startswith(COMMONS) for e in catalog))
        for entry in catalog:
            with self.subTest(work=entry["id"]):
                self.assertRegex(entry["sha256"], r"^[a-f0-9]{64}$")
                self.assertRegex(entry["id"], r"^[a-zA-Z0-9_-]{11}$")
                if entry["url"].startswith(COMMONS):
                    self.assertRegex(entry["id"], r"^wm[0-9]{9}$")
                    page = int(entry["id"][2:])
                    self.assertGreater(page, 0)
                    self.assertEqual(entry["url"], COMMONS + str(page))
                    self.assertTrue(entry["license"].strip())
                    self.assertRegex(entry["license_url"], r"^https://[^\s/?#]+(?:/\S*)?$")
                else:
                    self.assertTrue(entry["url"].startswith(UNSPLASH))
                    self.assertTrue(entry["url"].endswith("-" + entry["id"]))

    def test_picker_handles_a_large_gallery_without_rendering_every_image(self):
        catalog = json.loads((PROJECT / "catalog.json").read_text())
        names = [e["id"] + ".png" for e in catalog]
        names.extend(f"Trips/photo-{i}.png" for i in range(300))
        self.populate(*names)
        self.cli("init")
        rows = self.cli("--picker-list").splitlines()
        self.assertCountEqual([row.split("\t", 1)[0] for row in rows], names)
        self.assertLessEqual(len(list((self.root / "signatures").glob("*.png"))), 1)

    @requires_renderer
    def test_credit_ids_are_case_sensitive_and_never_guessed_from_a_place(self):
        catalog = json.loads((PROJECT / "catalog.json").read_text())
        # The default macOS filesystem treats filename case variants as one file.
        unknown = ("venice.png", "other/V7JHNPed5ho.png", "almostv7JHNPed5ho.png")
        self.populate(*unknown)
        self.cli("init")
        for name in unknown:
            self.assertIn("No matching credit", self.cli("credit", name))
        # Reuse one fixture so each CLI invocation scans a fixed-size directory.
        fixture = self.gallery / unknown[0]
        for entry in catalog:
            with self.subTest(work=entry["id"]):
                fixture = fixture.rename(self.gallery / (entry["id"] + ".png"))
                self.assertEqual(self.cli("credit", fixture.name), credit_text(entry))
        self.cli("credit", "../other.png", ok=False)

    @requires_renderer
    def test_jpeg_credit_is_embedded_and_cached(self):
        self.gallery.mkdir(parents=True)
        plain = self.gallery / "plain.png"
        plain.write_bytes(pixel(0, 960, 600))
        image = self.gallery / "matt-benson-v7JHNPed5ho-unsplash.JPG"
        subprocess.run(["/usr/bin/sips", "-s", "format", "jpeg", plain, "--out", image],
                       check=True, capture_output=True, env=self.env)
        original = image.read_bytes()
        self.cli("init")
        self.cli("set", image.name)
        signed = self.slot.read_bytes()
        self.assertIn(b"Matt Benson", signed)
        self.assertIn(b"https://unsplash.com/photos/", signed)
        self.assertIn(b"v7JHNPed5ho", signed)
        self.assertEqual(image.read_bytes(), original)
        cache, = (self.root / "signatures").iterdir()
        self.assertEqual(cache.stat().st_mode & 0o777, 0o600)
        stamp = cache.stat().st_mtime_ns
        self.assertIn("Signed: 1    No credit: 1    Errors: 0", self.cli("sign"))
        self.assertEqual(cache.stat().st_mtime_ns, stamp)
        self.assertEqual(self.slot.read_bytes(), signed)
        self.cli("--startup", sid=73)
        self.assertIn("Photo by Matt Benson", self.cli("credit", sid=73))
        self.assertEqual(self.slot.read_bytes(), plain.read_bytes())

    @requires_renderer
    def test_commons_jpeg_preserves_source_license_and_edit_note(self):
        entry = next(c for c in json.loads((PROJECT / "catalog.json").read_text())
                     if c["url"].startswith(COMMONS))
        self.gallery.mkdir(parents=True)
        original = self.home / "plain.png"
        original.write_bytes(pixel(5, 960, 600))
        image = self.gallery / (entry["id"] + ".jpg")
        subprocess.run(["/usr/bin/sips", "-s", "format", "jpeg", original, "--out", image],
                       check=True, capture_output=True, env=self.env)
        before = image.read_bytes()
        self.cli("init")
        signed = self.slot.read_bytes()
        self.assertIn(entry["url"].encode(), signed)
        self.assertIn(entry["license_url"].encode(), signed)
        self.assertIn(b"color adjustments and caption", signed)
        self.assertEqual(before, image.read_bytes())

    @requires_renderer
    def test_png_lettering_stays_in_the_lower_right(self):
        self.gallery.mkdir(parents=True)
        image = self.gallery / "Coast.png"
        image.write_bytes(pixel(0, 960, 600))
        image.with_suffix(".png.json").write_text(json.dumps({
            "place": "São Miguel", "country": "Azores, Portugal", "photographer": "A. Example"
        }))
        self.cli("init")
        self.assertTrue(self.slot.read_bytes().startswith(b"\x89PNG"))
        # Read the test render as a bitmap. Its unmarked pixels are black.
        bitmap = self.home / "proof.bmp"
        subprocess.run(["/usr/bin/sips", "-s", "format", "bmp", self.slot, "--out", bitmap],
                       check=True, capture_output=True, env=self.env)
        raw = bitmap.read_bytes()
        offset, = struct.unpack_from("<I", raw, 10)
        width, height, _, bits = struct.unpack_from("<iiHH", raw, 18)
        self.assertEqual((width, abs(height)), (960, 600))
        self.assertIn(bits, (24, 32))
        stride = bits // 8
        marks = []
        for row in range(abs(height)):
            start = offset + row * width * stride
            red = raw[start + 2:start + width * stride:stride]
            if max(red) > 160:
                y = row if height > 0 else abs(height) - row - 1
                self.assertLess(y, 0.32 * abs(height))
                self.assertLessEqual(max(red[:int(0.57 * width)]), 160)
                marks.append(y)
        self.assertGreater(len(marks), 32)
        self.assertGreater(min(marks), 10)
        self.assertGreater(max(marks), 90)

    @requires_renderer
    def test_sidecar_override_changes_and_removal(self):
        self.gallery.mkdir(parents=True)
        photo = self.gallery / "v7JHNPed5ho.png"
        sidecar = self.gallery / "v7JHNPed5ho.png.json"
        photo.write_bytes(pixel(0, 800, 500))
        self.cli("init")
        first = self.slot.read_bytes()
        details = dict(place="My Place", country="My Region", photographer="A. Example")
        sidecar.write_text(json.dumps(details))
        self.cli("refresh")
        second = self.slot.read_bytes()
        self.assertNotEqual(first, second)
        self.assertEqual(self.cli("credit", photo.name), "My Place · My Region\nPhoto by A. Example")
        details["photographer"] = "B. Example"
        sidecar.write_text(json.dumps(details))
        self.cli("refresh")
        self.assertNotEqual(second, self.slot.read_bytes())
        sidecar.unlink()
        self.cli("refresh")
        self.assertEqual(first, self.slot.read_bytes())
        photo.write_bytes(pixel(110, 800, 500))
        self.cli("refresh")
        self.assertNotEqual(first, self.slot.read_bytes())
        self.assertEqual(photo.read_bytes(), pixel(110, 800, 500))

    @requires_renderer
    def test_invalid_credits_are_reported_and_never_executed(self):
        self.populate("photo.png")
        sidecar = self.gallery / "photo.png.json"
        details = dict(place="A", country="B", photographer="Example")
        self.cli("init")
        for data in ["{", "{}", json.dumps(dict(details, place=" ")),
                     json.dumps(dict(details, photographer="A\nB")),
                     json.dumps(dict(details, url="file:///etc/hosts")),
                     json.dumps(dict(details, url="https://example.org/\u001b[31m"))]:
            sidecar.write_text(data)
            self.cli("credit", "photo", ok=False)
            self.cli("refresh")
            self.assertEqual(self.slot.read_bytes(), pixel(1))
        outside = self.home / "outside.json"
        outside.write_text(json.dumps(details))
        sidecar.unlink()
        sidecar.symlink_to(outside)
        self.cli("sign", ok=False)
        self.assertEqual(self.slot.read_bytes(), pixel(1))
        self.assertEqual(self.cli("upcoming"), "photo.png")

    def test_rounds_and_stable_old_windows(self):
        names = {f"image {n:02d}.png" for n in range(20)}
        self.populate(*sorted(names))
        self.cli("init")
        sequence = []
        with self.slot.open("rb") as previous:
            original = self.slot.read_bytes()
            for sid in range(1, 61):
                self.cli("--startup", sid=sid)
                sequence.append(self.cli("current", sid=sid))
            self.assertEqual(previous.read(), original)
        for start in range(0, len(sequence), 20):
            self.assertEqual(set(sequence[start:start + 20]), names)
        self.assertTrue(all(a != b for a, b in zip(sequence, sequence[1:])))
        self.assertEqual(self.cli("current", sid=1), sequence[0])

    def test_changes_during_round_and_manual_selection(self):
        self.populate("a.png", "b.png", "c.png")
        self.cli("init")
        self.cli("set", "a.png")
        self.cli("--startup", sid=1)
        other = self.cli("upcoming")
        for key in {"b.png", "c.png"} - {other}:
            (self.gallery / key).unlink()
        self.populate("new.png")
        self.cli("--startup", sid=2)
        self.assertEqual(self.cli("upcoming"), "new.png")
        self.cli("a")
        self.assertEqual(self.cli("current", sid=2), other)
        self.assertEqual(self.cli("upcoming"), "a.png")

    def test_duplicate_startups_and_off(self):
        self.populate("a.png", "b.png", "c.png")
        self.cli("init")
        first = self.cli("upcoming")
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(lambda _: self.cli("--startup", sid=9), range(12)))
        self.assertEqual(self.state.read_text().count("\nwindow "), 1)
        self.assertEqual(self.cli("current", sid=9), first)
        self.cli("off")
        previous = self.state.read_bytes(), self.slot.read_bytes()
        self.cli("--startup", sid=10)
        self.assertEqual((self.state.read_bytes(), self.slot.read_bytes()), previous)
        self.cli("init")
        self.assertIn(self.cli("upcoming"), ["a.png", "b.png", "c.png"])

    def test_interactive_hook_and_exclusions(self):
        self.populate("keep.png", "switch.png")
        source = self.cli("init").splitlines()[-1]
        (self.home / ".zshrc").write_text(source + "\n" + source + "\nexit 0\n")
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        for i, opts in enumerate([dict(SSH_TTY="remote"), dict(TMUX="tmux"),
                                  dict(TERM_PROGRAM="Apple_Terminal"), dict()]):
            env = dict(self.env, GHOSTTY_SURFACE_ID=f"0x{i:016x}")
            env.update(opts)
            subprocess.run(["/bin/zsh", "-di"], cwd=self.home, env=env, stdin=slave,
                           capture_output=True, timeout=5, check=True)
        rows = [x for x in self.state.read_text().splitlines() if x.startswith("window ")]
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0].startswith("window 0x0000000000000003 "))

    @unittest.skipUnless(APP.is_file(), "Ghostty is not installed in /Applications")
    def test_ghostty_config(self):
        self.cli("init")
        second = self.home / "Library/Application Support/com.mitchellh.ghostty"
        second.mkdir(parents=True)
        for folder in [self.gallery.parent, second]:
            (folder / "config").symlink_to(PROJECT / "config")
        for action in ["+validate-config", "+show-config", "+list-keybinds"]:
            r = subprocess.run([APP, action], env=self.env, capture_output=True,
                               text=True, timeout=10, check=True)
            self.assertNotIn("cycle detected", r.stderr)
            if action == "+show-config":
                self.assertIn(f"background-image = {self.slot}", r.stdout)
                self.assertIn("background-image-position = bottom-right", r.stdout)
            elif action == "+list-keybinds":
                self.assertIn("super+n=new_window", r.stdout)


if __name__ == "__main__":
    unittest.main()
