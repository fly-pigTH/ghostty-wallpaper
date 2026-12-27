"""Offline checks for world-map coordinates and the rendered location marker."""
import json
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .test_ghostbg import PROJECT, RENDERER, pixel, requires_renderer
else:
    from test_ghostbg import PROJECT, RENDERER, pixel, requires_renderer


CATALOG = PROJECT / "catalog.json"


class LocatorDataTests(unittest.TestCase):
    def test_every_photo_and_illustration_has_a_valid_location(self):
        photos = json.loads(CATALOG.read_text())
        self.assertGreaterEqual(len(photos), 99)
        entries = [(item["id"], item) for item in photos]
        for name in ("fuji", "cappadocia", "guilin", "lofoten"):
            entries.append((name, json.loads((PROJECT / "examples" / (name + ".json")).read_text())))
        for name, entry in entries:
            for field, limit in (("latitude", 90), ("longitude", 180)):
                with self.subTest(work=name, coordinate=field):
                    value = entry.get(field)
                    # Booleans are a subclass of int in Python but invalid JSON coordinates.
                    self.assertIn(type(value), (int, float))
                    self.assertLessEqual(abs(value), limit)

    def test_preview_agrees_with_the_bundled_locations_and_land(self):
        demo = PROJECT / "examples"
        html = (demo / "index.html").read_text()
        self.assertIn('src="world.svg"', html)
        svg = (demo / "world.svg").read_text()
        rings = re.findall(r"^M([0-9 ]+)Z$", svg, re.MULTILINE)
        self.assertGreater(len(rings), 100)
        for ring in rings:
            values = list(map(int, ring.split()))
            self.assertFalse(len(values) % 2)
            self.assertGreaterEqual(len(values), 6)
            self.assertLessEqual(max(values[::2]), 1000)
            self.assertLessEqual(max(values[1::2]), 480)
        for key in ("fuji", "cappadocia", "guilin", "lofoten"):
            entry = json.loads((demo / (key + ".json")).read_text())
            row = next(row for row in html.splitlines() if row.strip().startswith("['" + key + "',"))
            self.assertIn(f", {entry['latitude']}, {entry['longitude']}]", row)


@requires_renderer
class LocatorRenderingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ghostbg-locator-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.cache = self.home / "cache"
        self.cache.mkdir()
        self.image = self.home / "coast.png"
        self.original = pixel(0, 1280, 768)
        self.image.write_bytes(self.original)
        self.env = dict(HOME=str(self.home), CFFIXED_USER_HOME=str(self.home),
                        PATH="/usr/bin:/bin", LANG="en_US.UTF-8", GHOSTBG_LANG="en")

    def renderer(self, fields, action="--credit", *, error=False):
        credit = dict(place="Coast", country="New Zealand", photographer="Test", **fields)
        self.image.with_suffix(".png.json").write_text(json.dumps(credit))
        result = subprocess.run([RENDERER, CATALOG, self.image, action], env=self.env,
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, int(error), result.stderr or result.stdout)
        self.assertEqual(self.image.read_bytes(), self.original)
        if error:
            self.assertTrue(result.stderr.strip())
            self.assertFalse(result.stdout.strip())
        return result.stdout.strip()

    def test_optional_pair_accepts_zero_fractions_and_inclusive_bounds(self):
        previous = self.renderer({})
        self.assertEqual(previous, "Coast · New Zealand\nPhoto by Test")
        for lat, lon in [(0, 0), (-90, -180), (90, 180), (-41.25, 174.75)]:
            with self.subTest(latitude=lat, longitude=lon):
                self.assertEqual(self.renderer(dict(latitude=lat, longitude=lon)), previous)

    def test_rejects_partial_out_of_range_and_non_numeric_coordinates(self):
        invalid = [dict(latitude=0), dict(longitude=0), dict(latitude=None, longitude=None)]
        for field, limit in (("latitude", 90), ("longitude", 180)):
            for value in (-limit - 0.001, limit + 0.001, "1", True, None, [], {}):
                invalid.append({"latitude": 0, "longitude": 0, field: value})
        for fields in invalid:
            with self.subTest(fields=fields):
                self.renderer(fields, error=True)
        self.renderer(dict(latitude=1), self.cache, error=True)
        self.assertEqual(list(self.cache.iterdir()), [])

    def pixels(self, image):
        # Compare decoded pixels so changes to metadata alone cannot pass.
        bitmap = self.home / "proof.bmp"
        subprocess.run(["/usr/bin/sips", "-s", "format", "bmp", image, "--out", bitmap],
                       check=True, capture_output=True, env=self.env, timeout=10)
        raw = bitmap.read_bytes()
        offset, = struct.unpack_from("<I", raw, 10)
        width, height, _, bits = struct.unpack_from("<iiHH", raw, 18)
        self.assertEqual((width, abs(height)), (1280, 768))
        self.assertIn(bits, (24, 32))
        stride = width * (bits // 8)
        rows = [raw[i:i + stride] for i in range(offset, offset + stride * abs(height), stride)]
        return b"".join(rows if height > 0 else reversed(rows))

    def test_map_leaves_command_area_and_bottom_rows_unchanged(self):
        plain = self.pixels(self.cache / self.renderer({}, self.cache))
        marked = self.pixels(self.cache / self.renderer(dict(latitude=40, longitude=-75), self.cache))
        stride = len(plain) // 768
        # Rows are bottom-up. Check the entire left 75%, bottom 8% and top 60%.
        for y in range(768):
            start = y * stride
            end = start + (stride if y < 61 or y >= 308 else stride * 3 // 4)
            self.assertTrue(plain[start:end] == marked[start:end], f"Unexpected map at row {y}")
        self.assertNotEqual(plain, marked)

    def test_moving_either_coordinate_changes_pixels_and_cache_key(self):
        names, rasters = [], set()
        for fields in [{}, dict(latitude=40, longitude=-75), dict(latitude=-40, longitude=-75),
                       dict(latitude=-40, longitude=145)]:
            name = self.renderer(fields, self.cache)
            self.assertTrue(name.startswith("v6-"), name)
            names.append(name)
            rasters.add(self.pixels(self.cache / name))
        self.assertEqual(len(set(names)), 4)
        self.assertEqual(len(rasters), 4)
        self.assertNotIn(self.pixels(self.image), rasters)
        first = self.cache / names[1]
        stamp = first.stat().st_mtime_ns
        self.assertEqual(self.renderer(dict(latitude=40, longitude=-75), self.cache), first.name)
        self.assertEqual(first.stat().st_mtime_ns, stamp)
        self.assertEqual(self.renderer({}, self.cache), names[0])


if __name__ == "__main__":
    unittest.main()
