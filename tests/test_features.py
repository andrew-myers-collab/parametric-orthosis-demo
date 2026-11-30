"""Tests for the feature round: angle, mirror, flare/rounding, vents, plate, views, mass, sweep."""
import contextlib
import io
import json
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import afo  # noqa: E402

M = afo.PRESETS["DEMO-M"]


def closed_box(lo, hi):
    """Return 12 outward-wound triangles of an axis-aligned box."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    c = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    tris = []
    for a, b, cc, d in [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]:
        for t in ((c[a], c[b], c[cc]), (c[a], c[cc], c[d])):
            u = [t[1][i] - t[0][i] for i in range(3)]
            v = [t[2][i] - t[0][i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            out = sum(n[i] * (t[0][i] - mid[i]) for i in range(3))
            tris.append(t if out > 0 else (t[0], t[2], t[1]))
    return tris


def write_binary(path, tris):
    body = b"".join(struct.pack("<12fH", 0, 0, 0, *[c for v in t for c in v], 0) for t in tris)
    path.write_bytes(b"\0" * 80 + struct.pack("<I", len(tris)) + body)


class TestAnkleAngle(unittest.TestCase):
    def test_lean_moves_calf_back_or_forward(self):
        y0 = afo.expected_bbox(M)[0][1]
        back = afo.expected_bbox(dict(M, ankle_angle=-10))[0][1]
        fwd = afo.expected_bbox(dict(M, ankle_angle=10))[0][1]
        self.assertLess(back, y0)
        self.assertGreater(fwd, y0)
        d = afo.derived(dict(M, ankle_angle=-10))
        rim_back = afo.leg_y(d, M["shell_height"]) - (d["calf_depth"] / 2 + M["rim_flare"]) - M["wall_thickness"]
        self.assertAlmostEqual(back, rim_back)

    def test_leg_axis_pivots_at_ankle(self):
        d = afo.derived(dict(M, ankle_angle=10))
        self.assertEqual(afo.leg_y(d, d["ankle_z"]), 0.0)
        self.assertEqual(afo.leg_y(d, 0), 0.0)
        self.assertAlmostEqual(afo.leg_y(d, d["ankle_z"] + 100), 100 * math.tan(math.radians(10)))

    def test_range_and_lean_past_plate(self):
        self.assertTrue(any("ankle_angle" in e for e in afo.validate(dict(M, ankle_angle=20))))
        p = dict(M, foot_length=160, shell_height=450, ankle_angle=15, foot_plate="three_quarter")
        self.assertTrue(any("leans the leg" in e for e in afo.validate(p)))


class TestMirror(unittest.TestCase):
    def test_left_is_mirror_of_right(self):
        # A small calf so the medially shifted forefoot sets the X extent.
        right = dict(M, calf_circumference=230)
        self.assertEqual(afo.validate(right), [])
        (rx0, ry0, rz0), (rx1, ry1, rz1) = afo.expected_bbox(right)
        (lx0, ly0, lz0), (lx1, ly1, lz1) = afo.expected_bbox(dict(right, side="left"))
        self.assertNotAlmostEqual(rx0, -rx1)  # the shape is not symmetric
        self.assertAlmostEqual(lx0, -rx1)
        self.assertAlmostEqual(lx1, -rx0)
        self.assertEqual((ly0, lz0, ly1, lz1), (ry0, rz0, ry1, rz1))

    def test_bad_side(self):
        self.assertTrue(any("side: must be one of" in e for e in afo.validate(dict(M, side="middle"))))
        p = dict(M)
        del p["side"]
        self.assertIn("side: missing", afo.validate(p))


class TestFlareAndEdges(unittest.TestCase):
    def test_flare_widens_rim(self):
        lo0, hi0 = afo.expected_bbox(dict(M, rim_flare=0))
        lo8, hi8 = afo.expected_bbox(dict(M, rim_flare=8))
        self.assertAlmostEqual(hi8[0] - hi0[0], 8)
        self.assertAlmostEqual(lo0[1] - lo8[1], 8)

    def test_zero_flare_matches_old_envelope(self):
        # Flare 0, angle 0 and a calf wider than the forefoot give the old formula.
        p = dict(M, rim_flare=0)
        d = afo.derived(p)
        w = p["wall_thickness"]
        lo, hi = afo.expected_bbox(p)
        self.assertAlmostEqual(hi[0], d["calf_width"] / 2 + w)
        self.assertAlmostEqual(lo[1], -max(d["heel_depth"], d["ankle_depth"], d["calf_depth"]) / 2 - w)
        self.assertAlmostEqual(hi[1], p["foot_length"] - d["heel_depth"] / 2 + w)

    def test_edge_radius_must_fit(self):
        self.assertEqual(afo.validate(dict(M, edge_radius=0)), [])
        p = dict(afo.PRESETS["DEMO-S"], trimline_height=40, edge_radius=10)
        self.assertTrue(any("edge_radius" in e for e in afo.validate(p)))


class TestVents(unittest.TestCase):
    def test_vents_off_is_valid(self):
        self.assertEqual(afo.validate(dict(M, vent_rows=0)), [])
        self.assertEqual(afo.validate(dict(M, vent_cols=0, vent_diameter=12)), [])

    def test_pattern_too_wide(self):
        p = dict(afo.PRESETS["DEMO-S"], vent_cols=4, vent_diameter=12)
        self.assertTrue(any("too wide" in e for e in afo.validate(p)))

    def test_rows_overlap(self):
        p = dict(afo.PRESETS["DEMO-S"], shell_height=140, strap_slot_count=0, vent_rows=4,
                 vent_diameter=12, vent_cols=1)
        errs = afo.validate(p)
        self.assertTrue(any("ventilation" in e for e in errs), errs)

    def test_whole_numbers(self):
        self.assertTrue(any("whole number" in e for e in afo.validate(dict(M, vent_rows=1.5))))


class TestFootPlate(unittest.TestCase):
    def test_three_quarter_is_shorter(self):
        p = dict(M, foot_plate="three_quarter")
        d = afo.derived(p)
        self.assertEqual(afo.expected_bbox(p)[1][1], d["plate_end"])
        self.assertLess(d["plate_end"], afo.expected_bbox(M)[1][1])

    def test_clipped_plate_is_narrower(self):
        p = dict(M, foot_plate="three_quarter")
        full = afo.plate_x_range(M, afo.derived(M))
        part = afo.plate_x_range(p, afo.derived(p))
        self.assertGreaterEqual(part[0], full[0])
        self.assertLessEqual(part[1], full[1])
        self.assertGreater(part[0] - full[0], 0.5)  # the widest forefoot part is cut off

    def test_full_plate_matches_ellipses(self):
        d = afo.derived(M)
        w = M["wall_thickness"]
        lo, hi = afo.plate_x_range(M, d)
        self.assertAlmostEqual(lo, -d["forefoot_shift"] - M["forefoot_width"] / 2 - w)
        self.assertAlmostEqual(hi, max(M["heel_width"] / 2 + w,
                                       -d["forefoot_shift"] + M["forefoot_width"] / 2 + w))

    def test_bad_value(self):
        self.assertTrue(afo.validate(dict(M, foot_plate="half")))


class TestViews(unittest.TestCase):
    def test_four_views_and_cameras(self):
        self.assertEqual(list(afo.VIEWS), ["front", "side", "back", "iso"])
        for view in afo.VIEWS:
            cmd = afo.png_command("openscad", Path("x/DEMO-M.stl"), Path(f"x/DEMO-M_{view}.png"), view)
            rx, ry, rz = afo.VIEWS[view]
            self.assertIn(f"--camera=0,0,0,{rx},{ry},{rz},500", cmd)
            self.assertIn("--projection=" + ("p" if view == "iso" else "o"), cmd)
            self.assertEqual(cmd[-1], str(afo.VIEW_SCAD))
            dflag = cmd[cmd.index("-D") + 1]
            self.assertTrue(dflag.startswith('stl_file="') and dflag.endswith('DEMO-M.stl"'))
            self.assertNotIn("\\", dflag)

    def test_side_view_shows_lateral_face(self):
        self.assertEqual(afo.view_rotation("side", "right"), (90, 0, 90))
        self.assertEqual(afo.view_rotation("side", "left"), (90, 0, 270))
        self.assertEqual(afo.view_rotation("front", "left"), afo.VIEWS["front"])

    def test_default_view_has_no_camera(self):
        cmd = afo.png_command("openscad", Path("a.stl"), Path("a.png"))
        self.assertFalse(any(c.startswith("--camera") for c in cmd))

    def test_stl_command(self):
        cmd = afo.stl_command("openscad", afo.PRESET_FILE, "DEMO-L", Path("out/DEMO-L.stl"))
        self.assertEqual(cmd[cmd.index("-P") + 1], "DEMO-L")
        self.assertEqual(cmd[-1], str(afo.SCAD))


class TestMass(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_box_volume_binary_and_ascii(self):
        tris = closed_box((5, -3, 2), (15, 17, 32))  # 10 x 20 x 30 mm, off the origin
        b = self.dir / "b.stl"
        write_binary(b, tris)
        lines = ["solid t"]
        for t in tris:
            lines += ["facet normal 0 0 0", "outer loop"] + [f"vertex {x} {y} {z}" for x, y, z in t]
            lines += ["endloop", "endfacet"]
        a = self.dir / "a.stl"
        a.write_text("\n".join(lines + ["endsolid t"]), encoding="ascii")
        for f in (a, b):
            n, cm3, grams = afo.mass_report(f, 1.27)
            self.assertEqual(n, 12)
            self.assertAlmostEqual(cm3, 6.0, places=4)
            self.assertAlmostEqual(grams, 6.0 * 1.27, places=4)

    def test_hollow_box(self):
        outer = closed_box((0, 0, 0), (10, 10, 10))
        inner = [(t[0], t[2], t[1]) for t in closed_box((2, 2, 2), (8, 8, 8))]  # faces point inward
        self.assertAlmostEqual(afo.stl_volume(outer + inner), 1000 - 216)

    def test_materials(self):
        self.assertEqual(afo.MATERIALS["PP"], 0.90)
        self.assertTrue(all(0.5 < v < 2 for v in afo.MATERIALS.values()))

    def test_mass_cli(self):
        f = self.dir / "c.stl"
        write_binary(f, closed_box((0, 0, 0), (100, 100, 100)))  # 1000 cm3
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = afo.main(["--mass", str(f), "--density", "0.5"])
        self.assertEqual(rc, 0)
        self.assertIn("volume 1000.0 cm3, mass 500 g (custom, 0.50 g/cm3)", out.getvalue())
        self.assertIn("not a medical device", out.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(afo.main(["--mass", str(self.dir / "none.stl")]), 2)

    def test_bad_density(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            afo.main(["--mass", "x.stl", "--density", "-1"])


class TestSweep(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sets_are_valid_and_change_one_value(self):
        sets = afo.sweep_sets()
        self.assertEqual(len(sets), 1 + sum(len(v) for _, v in afo.SWEEP))
        self.assertEqual(next(iter(sets)), "SWEEP-base")
        for name, p in sets.items():
            self.assertEqual(afo.validate(p), [], name)
            changed = [k for k in p if p[k] != M[k]]
            self.assertEqual(len(changed), 0 if name == "SWEEP-base" else 1, name)
        self.assertIn("SWEEP-ankle_angle-m10", sets)
        self.assertEqual(afo.sweep_caption(sets["SWEEP-ankle_angle-m10"]), "ankle_angle = -10")
        self.assertEqual(afo.sweep_caption(sets["SWEEP-base"]), "base (DEMO-M)")

    def test_write_sweep_presets(self):
        path = afo.write_presets(self.dir / "s.json", afo.sweep_sets())
        data = json.loads(path.read_text(encoding="utf-8"))["parameterSets"]
        self.assertEqual(data["SWEEP-side-left"]["side"], "left")
        self.assertEqual(data["SWEEP-foot_plate-three_quarter"]["foot_plate"], "three_quarter")
        self.assertEqual(data["SWEEP-ankle_angle-m10"]["ankle_angle"], "-10")

    def test_write_presets_rejects_invalid(self):
        with self.assertRaises(ValueError):
            afo.write_presets(self.dir / "x.json", {"BAD": dict(M, side="up")})

    def test_gallery_html(self):
        entries = [
            {"name": "SWEEP-base", "caption": "base (DEMO-M)", "png": "SWEEP-base_iso.png",
             "mass_g": 123.4, "problems": []},
            {"name": "SWEEP-x", "caption": "a < b", "png": "SWEEP-x_iso.png",
             "mass_g": None, "problems": ["no STL"]},
        ]
        text = afo.write_gallery(entries, self.dir / "g.html", "PP", 0.9).read_text(encoding="utf-8")
        self.assertIn("Not a medical device", text)
        self.assertIn('src="SWEEP-base_iso.png"', text)
        self.assertIn("mass 123 g (PP, 0.90 g/cm3)", text)
        self.assertIn("a &lt; b", text)
        self.assertIn("no STL", text)

    def test_scad_value(self):
        self.assertEqual(afo._scad_value(True), "true")
        self.assertEqual(afo._scad_value(3.5), "3.5")


if __name__ == "__main__":
    unittest.main()
