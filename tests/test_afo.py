import json
import os
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import afo  # noqa: E402


def cube_triangles(lo, hi):
    """Return 12 triangles of an axis-aligned box (winding is not checked)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    c = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    faces = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    tris = []
    for a, b, cc, d in faces:
        tris += [(c[a], c[b], c[cc]), (c[a], c[cc], c[d])]
    return tris


class TestValidation(unittest.TestCase):
    def test_presets_are_valid(self):
        for name, p in afo.PRESETS.items():
            self.assertEqual(afo.validate(p), [], name)

    def test_three_presets(self):
        self.assertEqual(sorted(afo.PRESETS), ["DEMO-L", "DEMO-M", "DEMO-S"])

    def test_out_of_range(self):
        p = dict(afo.PRESETS["DEMO-M"], foot_length=500)
        self.assertTrue(any("foot_length" in e for e in afo.validate(p)))

    def test_missing_unknown_and_type(self):
        p = dict(afo.PRESETS["DEMO-M"])
        del p["heel_width"]
        p["colour"] = 1
        p["wall_thickness"] = "3"
        errs = " ".join(afo.validate(p))
        self.assertIn("heel_width: missing", errs)
        self.assertIn("colour: unknown", errs)
        self.assertIn("wall_thickness: not a number", errs)

    def test_slot_count_must_be_whole(self):
        p = dict(afo.PRESETS["DEMO-M"], strap_slot_count=1.5)
        self.assertTrue(any("whole number" in e for e in afo.validate(p)))

    def test_cross_checks(self):
        m = afo.PRESETS["DEMO-M"]
        self.assertTrue(afo.validate(dict(m, heel_width=90, forefoot_width=80)))
        self.assertTrue(afo.validate(dict(m, calf_circumference=150, ankle_width=60)))
        self.assertTrue(afo.validate(dict(m, trimline_height=60, foot_length=150)))
        # Four wide slots on a short shell must overlap.
        self.assertTrue(any("overlap" in e for e in afo.validate(
            dict(m, shell_height=200, strap_slot_count=4, strap_slot_width=50))))

    def test_calf_width_matches_circumference(self):
        # Ramanujan perimeter of the derived ellipse returns the input circumference.
        p = afo.PRESETS["DEMO-M"]
        d = afo.derived(p)
        a, b = d["calf_width"] / 2, d["calf_depth"] / 2
        per = 3.141592653589793 * (3 * (a + b) - ((3 * a + b) * (a + 3 * b)) ** 0.5)
        self.assertAlmostEqual(per, p["calf_circumference"], places=6)


class TestScadFile(unittest.TestCase):
    def setUp(self):
        self.text = afo.SCAD.read_text(encoding="utf-8")

    def test_parameters_and_ranges_match(self):
        for name, (lo, hi, _) in afo.RANGES.items():
            m = re.search(rf"^{name}\s*=\s*(-?[\d.]+);\s*//\s*\[(-?[\d.]+):([\d.]+):(-?[\d.]+)\]",
                          self.text, re.M)
            self.assertIsNotNone(m, name)
            self.assertEqual(float(m.group(2)), lo, name)
            self.assertEqual(float(m.group(4)), hi, name)
            # The scad defaults are the DEMO-M preset (or the default of an optional parameter).
            self.assertEqual(float(m.group(1)), {**afo.OPTIONAL, **afo.PRESETS["DEMO-M"]}[name], name)

    def test_derived_formulas_in_step(self):
        for snippet in ("ankle_z = 0.3 * foot_length", "heel_depth = heel_width * 1.1",
                        "ankle_depth = ankle_width * 0.85", "calf_ratio = 0.85",
                        "slot_z_top = shell_height - 15 - strap_slot_width / 2",
                        "slot_z_bottom = ankle_z + 20 + strap_slot_width / 2"):
            self.assertIn(snippet, self.text)

    def test_disclaimer(self):
        self.assertIn("Not a medical device", self.text)

    def test_choice_parameters_match(self):
        for name, options in afo.CHOICES.items():
            m = re.search(rf'^{name}\s*=\s*"(\w+)";\s*//\s*\[([\w, ]+)\]', self.text, re.M)
            self.assertIsNotNone(m, name)
            self.assertEqual(m.group(1), afo.PRESETS["DEMO-M"][name], name)
            self.assertEqual(tuple(s.strip() for s in m.group(2).split(",")), options, name)

    def test_new_derived_formulas_in_step(self):
        for snippet in ("forefoot_shift = 0.08 * forefoot_width", "flare_zone = 15",
                        "calf_z = shell_height - flare_zone", "lean = tan(ankle_angle)",
                        "plate_end = 0.75 * foot_length - heel_depth / 2",
                        "vent_pitch_x = vent_diameter + 6",
                        "vent_z_lo = ankle_z + 25 + vent_diameter / 2",
                        "vent_z_hi = calf_z - 20 - vent_diameter / 2",
                        "mirror([1, 0, 0])", "linear_extrude(height = big, center = true)"):
            self.assertIn(snippet, self.text)
        self.assertEqual(afo.FOREFOOT_SHIFT, 0.08)
        self.assertEqual(afo.FLARE_ZONE, 15)

    def test_no_features_after_2021_01(self):
        # Keep the model inside the OpenSCAD 2021.01 language.
        for word in ("roof(", "textmetrics", "fontmetrics", "object(", "is_object", "fill("):
            self.assertNotIn(word, self.text)

    def test_view_file(self):
        text = afo.VIEW_SCAD.read_text(encoding="utf-8")
        self.assertIn("import(stl_file)", text)
        self.assertIn("Not a medical device", text)


class TestFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_write_presets(self):
        path = afo.write_presets(self.dir / "p.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["fileFormatVersion"], "1")
        self.assertEqual(data["parameterSets"]["DEMO-L"]["foot_length"], "290")

    def test_read_ascii_stl(self):
        lines = ["solid t"]
        for tri in cube_triangles((0, 0, 0), (10, 20, 30)):
            lines += ["facet normal 0 0 0", "outer loop"]
            lines += [f"vertex {x} {y} {z}" for x, y, z in tri]
            lines += ["endloop", "endfacet"]
        lines.append("endsolid t")
        f = self.dir / "a.stl"
        f.write_text("\n".join(lines), encoding="ascii")
        self.assertEqual(afo.read_stl(f), (12, ((0, 0, 0), (10, 20, 30))))

    def test_read_binary_stl_and_check(self):
        p = afo.PRESETS["DEMO-M"]
        lo, hi = afo.expected_bbox(p)
        tris = cube_triangles(lo, hi)
        body = b"".join(struct.pack("<12fH", 0, 0, 0, *[c for v in t for c in v], 0) for t in tris)
        f = self.dir / "b.stl"
        f.write_bytes(b"\0" * 80 + struct.pack("<I", len(tris)) + body)
        self.assertEqual(afo.read_stl(f)[0], 12)
        self.assertEqual(afo.check_stl(f, p), [])
        # A box that is 10 mm too short must fail.
        short = afo.PRESETS["DEMO-L"]
        self.assertTrue(afo.check_stl(f, short))

    def test_empty_stl(self):
        f = self.dir / "e.stl"
        f.write_text("solid e\nendsolid e\n", encoding="ascii")
        self.assertEqual(afo.check_stl(f, afo.PRESETS["DEMO-M"]), ["STL has no triangles"])

    def test_check_png(self):
        good = self.dir / "g.png"
        good.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 3000)
        bad = self.dir / "b.png"
        bad.write_bytes(b"GIF89a")
        self.assertEqual(afo.check_png(good), [])
        self.assertEqual(afo.check_png(bad), ["not a PNG file"])

    def test_find_openscad_env(self):
        fake = self.dir / "openscad.exe"
        fake.write_bytes(b"")
        old = os.environ.get("OPENSCAD")
        os.environ["OPENSCAD"] = str(fake)
        try:
            self.assertEqual(afo.find_openscad(), str(fake))
        finally:
            if old is None:
                del os.environ["OPENSCAD"]
            else:
                os.environ["OPENSCAD"] = old


if __name__ == "__main__":
    unittest.main()
