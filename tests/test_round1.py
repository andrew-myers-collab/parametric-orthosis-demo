"""Tests for upgrade round 1: common image scale, infill mass, toe wall, rim rounding."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import afo  # noqa: E402
from test_features import closed_box, write_binary  # noqa: E402

S, M = afo.PRESETS["DEMO-S"], afo.PRESETS["DEMO-M"]
SCAD_TEXT = afo.SCAD.read_text(encoding="utf-8")


class TestCommonScale(unittest.TestCase):
    def test_distance_for_three_presets(self):
        boxes = {n: afo.expected_bbox(p) for n, p in afo.PRESETS.items()}
        self.assertEqual(afo.common_camera([boxes["DEMO-S"]]), 576)
        self.assertEqual(afo.common_camera([boxes["DEMO-M"]]), 967)
        self.assertEqual(afo.common_camera([boxes["DEMO-L"]]), 1144)
        # The largest box (DEMO-L) sets the distance for all three.
        self.assertEqual(afo.common_camera(list(boxes.values())), 1144)

    def test_flag_off_gives_old_arguments(self):
        stl, png = Path("x/DEMO-M.stl"), Path("x/DEMO-M_front.png")
        tail = ["-D", f'stl_file="{stl.resolve().as_posix()}"', "-o", str(png), str(afo.VIEW_SCAD)]
        old = ["openscad", "--render", "--imgsize=800,600", "--autocenter", "--viewall",
               "--colorscheme=Tomorrow"]
        self.assertEqual(afo.png_command("openscad", stl, png, "front"),
                         old + ["--camera=0,0,0,90,0,180,500", "--projection=o"] + tail)
        self.assertEqual(afo.png_command("openscad", stl, png), old + tail)
        # With a distance: no --viewall, and the camera uses that distance.
        cmd = afo.png_command("openscad", stl, png, "front", dist=1144)
        self.assertNotIn("--viewall", cmd)
        self.assertIn("--camera=0,0,0,90,0,180,1144", cmd)
        cmd = afo.png_command("openscad", stl, png, None, dist=1144)
        self.assertIn("--camera=0,0,0,55,0,25,1144", cmd)  # the default (iso) camera

    def test_distance_never_below_100(self):
        self.assertEqual(afo.common_camera([((0, 0, 0), (1, 1, 1))]), 100)
        self.assertEqual(afo.common_camera([((0, 0, 0), (0, 0, 0))]), 100)

    def test_empty_list_raises(self):
        with self.assertRaises(ValueError):
            afo.common_camera([])


class TestInfillMass(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.stl = Path(self.tmp.name) / "c.stl"
        write_binary(self.stl, closed_box((0, 0, 0), (100, 100, 100)))  # 1000 cm3

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = afo.main(["--mass", str(self.stl)] + list(args))
        return rc, out.getvalue()

    def test_full_infill_equals_old_mass(self):
        _, cm3, grams = afo.mass_report(self.stl, 0.9)
        self.assertAlmostEqual(afo.mass_with_infill(cm3, 0.9, 100, 0.5), grams)
        self.assertAlmostEqual(afo.mass_with_infill(cm3, 0.9, 100, 0.2), grams)
        # The default --infill 100 prints the old line and nothing more.
        rc, text = self.run_main("--material", "PP")
        self.assertEqual(rc, 0)
        self.assertIn("volume 1000.0 cm3, mass 900 g (PP, 0.90 g/cm3)", text)
        self.assertNotIn("infill", text)

    def test_zero_infill_is_shell_share(self):
        self.assertAlmostEqual(afo.mass_with_infill(1000, 0.9, 0, 0.5), 450)
        self.assertAlmostEqual(afo.mass_with_infill(1000, 0.9, 0, 0.3), 270)

    def test_bad_infill_exits_2(self):
        for args in (["--infill", "101"], ["--infill", "-1"], ["--infill", "nan"],
                     ["--shell-fraction", "1.5"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                afo.main(["--mass", str(self.stl)] + args)
            self.assertEqual(cm.exception.code, 2, args)

    def test_formula(self):
        # mass = density x volume x (shell + (1 - shell) x infill / 100)
        self.assertAlmostEqual(afo.mass_with_infill(200, 1.01, 40, 0.25), 1.01 * 200 * (0.25 + 0.75 * 0.4))
        rc, text = self.run_main("--density", "1.0", "--infill", "20", "--shell-fraction", "0.4")
        self.assertEqual(rc, 0)
        self.assertIn("with 20 % infill and shell fraction 0.4: mass 520 g (rough planning number)", text)

    def test_petg_case(self):
        self.assertAlmostEqual(afo.mass_with_infill(100, afo.MATERIALS["PETG"], 20), 76.2)
        rc, text = self.run_main("--material", "PETG", "--infill", "20")
        self.assertEqual(rc, 0)
        self.assertIn("mass 1270 g (PETG, 1.27 g/cm3)", text)
        self.assertIn("with 20 % infill and shell fraction 0.5: mass 762 g", text)


class TestToeWall(unittest.TestCase):
    def test_range(self):
        self.assertEqual(afo.RANGES["plate_end_wall"], (0, 10, False))
        self.assertEqual(afo.OPTIONAL["plate_end_wall"], 0)
        self.assertRegex(SCAD_TEXT, r"(?m)^plate_end_wall = 0;\s*// \[0:1:10\]")
        self.assertTrue(any("plate_end_wall" in e for e in afo.validate(dict(S, plate_end_wall=11))))
        self.assertEqual(afo.validate(dict(S, plate_end_wall=8)), [])
        self.assertIn("if (plate_end_wall > 0) toe_wall();", SCAD_TEXT)

    def test_wall_must_be_below_trimline(self):
        p = dict(S, trimline_height=10)
        self.assertEqual(afo.validate(p), [])
        self.assertIn("plate_end_wall must be lower than trimline_height",
                      afo.validate(dict(p, plate_end_wall=10)))

    def test_default_bbox_unchanged(self):
        for p in (S, dict(M, foot_plate="three_quarter")):
            self.assertEqual(afo.expected_bbox(dict(p, plate_end_wall=0)), afo.expected_bbox(p))
            # A wall lower than the trimline does not change the box (Z included).
            self.assertEqual(afo.expected_bbox(dict(p, plate_end_wall=8)), afo.expected_bbox(p))

    def test_preset_files_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            for committed, sets in ((afo.PRESET_FILE, None), (afo.SWEEP_FILE, afo.sweep_sets())):
                new = afo.write_presets(Path(tmp) / committed.name, sets)
                # Normalize line ends: git may check out CRLF on Windows.
                self.assertEqual(new.read_text(encoding="utf-8").replace("\r\n", "\n"),
                                 committed.read_text(encoding="utf-8").replace("\r\n", "\n"))
                data = json.loads(new.read_text(encoding="utf-8"))["parameterSets"]
                for p in data.values():
                    self.assertNotIn("plate_end_wall", p)
                    self.assertNotIn("rim_round", p)


class TestRimRound(unittest.TestCase):
    def test_range(self):
        self.assertEqual(afo.RANGES["rim_round"], (0, 3, False))
        self.assertRegex(SCAD_TEXT, r"(?m)^rim_round = 0;\s*// \[0:0\.5:3\]")
        self.assertTrue(any("rim_round" in e for e in afo.validate(dict(M, rim_round=4))))
        self.assertEqual(afo.validate(dict(M, rim_round=3)), [])
        # The chamfer must leave some of the rim top: less than the wall.
        self.assertIn("rim_round must be less than wall_thickness",
                      afo.validate(dict(M, wall_thickness=2, rim_round=2)))
        self.assertIn("rr = off > 0 ? rim_round : 0;", SCAD_TEXT)

    def test_default_unchanged(self):
        for p in afo.PRESETS.values():
            self.assertEqual(afo.expected_bbox(dict(p, rim_round=0)), afo.expected_bbox(p))
        self.assertEqual(afo.validate(dict(M, rim_round=0)), [])

    def test_bbox_unchanged_with_2(self):
        self.assertEqual(afo.expected_bbox(dict(M, rim_round=2)), afo.expected_bbox(M))
        # The flare-0 sweep set that CI renders with rim_round = 2 is valid and keeps its box.
        flat = afo.sweep_sets()["SWEEP-rim_flare-0"]
        self.assertEqual(afo.validate(dict(flat, rim_round=2)), [])
        self.assertEqual(afo.expected_bbox(dict(flat, rim_round=2)), afo.expected_bbox(flat))
        # With a backward lean the full-size disk sits rr lower, so y min moves by lean x rr only.
        p = dict(M, ankle_angle=-10)
        lo0, hi0 = afo.expected_bbox(p)
        lo2, hi2 = afo.expected_bbox(dict(p, rim_round=2))
        self.assertEqual((lo2[0], lo2[2], hi2), (lo0[0], lo0[2], hi0))
        self.assertAlmostEqual(lo2[1] - lo0[1], 2 * afo.math.tan(afo.math.radians(10)))


if __name__ == "__main__":
    unittest.main()
