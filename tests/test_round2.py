"""Tests for upgrade round 2: report file, two-set diff, size table, strap slot offset."""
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

S, M, L = afo.PRESETS["DEMO-S"], afo.PRESETS["DEMO-M"], afo.PRESETS["DEMO-L"]
SCAD_TEXT = afo.SCAD.read_text(encoding="utf-8")


def run_main(*args):
    """Run the CLI. Return (exit code, stdout text)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = afo.main(list(args))
    return rc, out.getvalue()


def same_text(a, b):
    """Compare two texts with normalized line ends (git may check out CRLF on Windows)."""
    return a.replace("\r\n", "\n") == b.replace("\r\n", "\n")


class TestReport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_written_without_openscad(self):
        path = afo.write_report(self.dir / "r" / "report.md", stl_dir=self.dir)
        text = path.read_text(encoding="utf-8")
        self.assertIn("Not a medical device", text)
        self.assertIn("| volume | not rendered | not rendered | not rendered |", text)
        self.assertIn("| mass (PP) | not rendered | not rendered | not rendered |", text)
        # With an STL in the folder the cells show the volume and mass of that file.
        write_binary(self.dir / "DEMO-M.stl", closed_box((0, 0, 0), (100, 100, 100)))  # 1000 cm3
        text = afo.report_text(self.dir, "PETG", afo.MATERIALS["PETG"])
        self.assertIn("| volume | not rendered | 1000.0 cm3 | not rendered |", text)
        self.assertIn("| mass (PETG) | not rendered | 1270 g | not rendered |", text)

    def test_all_presets_listed(self):
        text = afo.report_text(self.dir)
        self.assertIn("| Parameter | DEMO-S | DEMO-M | DEMO-L |", text)
        self.assertIn("| envelope (mm) | 88 x 140 x 203 | 132 x 267 x 324 | 160 x 299 x 394 |", text)
        self.assertIn("| ankle_z | 51.00 | 72.00 | 87.00 |", text)

    def test_parameter_rows(self):
        text = afo.report_text(self.dir)
        table = text.split("## Parameters")[1].split("##")[0]
        rows = [r for r in table.splitlines() if r.startswith("| ") and not r.startswith("| Parameter")]
        names = [r.split("|")[1].strip() for r in rows]
        # One row per parameter: 16 numbers, 3 optional numbers and 2 choices.
        self.assertEqual(names, list(afo.RANGES) + list(afo.CHOICES))
        self.assertEqual(len(rows), 21)
        self.assertIn("| foot_length | 170 | 240 | 290 |", rows)
        self.assertIn("| strap_slot_offset | 0 | 0 | 0 |", rows)  # optional default filled in

    def test_rerun_identical(self):
        a = afo.write_report(self.dir / "a.md", stl_dir=self.dir).read_bytes()
        b = afo.write_report(self.dir / "b.md", stl_dir=self.dir).read_bytes()
        self.assertEqual(a, b)
        self.assertNotIn(b"\r\n", a)
        # The CLI writes the same text to out/report.md.
        rc, out = run_main("--report")
        self.assertEqual(rc, 0)
        self.assertIn("Wrote out/report.md (3 presets, 21 parameter rows)", out)
        self.assertEqual(afo.REPORT_FILE.read_text(encoding="utf-8"), afo.report_text())


class TestDiff(unittest.TestCase):
    def test_identical_gives_no_differences(self):
        self.assertEqual(afo.diff_lines("DEMO-M", M, "X", dict(M)), ["DEMO-M -> X: no differences"])
        rc, out = run_main("--diff", "DEMO-M", "SWEEP-base")
        self.assertEqual(rc, 0)
        self.assertIn("DEMO-M -> SWEEP-base: no differences", out)
        # A missing optional parameter equals its default.
        self.assertEqual(afo.diff_lines("a", M, "b", dict(M, rim_round=0)), ["a -> b: no differences"])

    def test_one_change_listed(self):
        lines = afo.diff_lines("DEMO-M", M, "B", dict(M, foot_length=250))
        self.assertEqual(lines[:3], ["DEMO-M -> B: 1 parameter(s) differ", "Parameters:",
                                     "  foot_length: 240 -> 250"])
        self.assertIn("  ankle_z: 72.00 -> 75.00 (+3.00)", lines)
        self.assertIn("  plate_end: 145.90 -> 153.40 (+7.50)", lines)
        self.assertFalse(any("calf_width" in s for s in lines))  # not changed
        # A change with no derived effect says so.
        lines = afo.diff_lines("a", M, "b", dict(M, side="left"))
        self.assertEqual(lines[-2:], ["  side: right -> left", "Derived values: no change"])

    def test_unknown_name_exits_2(self):
        rc, out = run_main("--diff", "DEMO-M", "DEMO-XL")
        self.assertEqual(rc, 2)
        self.assertIn("Unknown parameter set: DEMO-XL", out)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            afo.main(["--diff", "DEMO-M"])  # needs two names
        self.assertEqual(cm.exception.code, 2)

    def test_sweep_names_work(self):
        rc, out = run_main("--diff", "SWEEP-base", "SWEEP-ankle_angle-m10")
        self.assertEqual(rc, 0)
        self.assertIn("  ankle_angle: 0 -> -10", out)
        self.assertIn("  lean: 0.00 -> -0.18 (-0.18)", out)
        rc, out = run_main("--diff", "SIZE-160", "SIZE-180")
        self.assertEqual(rc, 0)
        self.assertIn("  foot_length: 160 -> 180", out)


class TestSizeTable(unittest.TestCase):
    def test_seven_sets(self):
        valid, failed = afo.size_table()
        self.assertEqual(list(valid), [f"SIZE-{n}" for n in range(160, 281, 20)])
        self.assertEqual(failed, {})

    def test_ratio_formulas(self):
        valid, _ = afo.size_table()
        for name, p in valid.items():
            n = p["foot_length"]
            self.assertEqual(name, f"SIZE-{n}")
            self.assertAlmostEqual(p["forefoot_width"], 0.375 * n, places=1)
            self.assertAlmostEqual(p["heel_width"], 0.26 * n, places=1)
            self.assertAlmostEqual(p["ankle_width"], 0.275 * n, places=1)
            # All other values come from DEMO-M.
            others = {k: v for k, v in p.items() if k not in afo.SIZE_RATIOS and k != "foot_length"}
            self.assertEqual(others, {k: M[k] for k in others})
        self.assertEqual(valid["SIZE-180"]["heel_width"], 46.8)  # rounded to 0.1 mm, no float noise

    def test_all_valid(self):
        for name, p in afo.size_table()[0].items():
            self.assertEqual(afo.validate(p), [], name)

    def test_json_loads_with_customizer_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            old = afo.SIZE_FILE
            afo.SIZE_FILE = Path(tmp) / "presets" / "size_presets.json"
            try:
                with contextlib.redirect_stdout(out):
                    self.assertEqual(afo.main(["--size-table"]), 0)
                text = afo.SIZE_FILE.read_text(encoding="utf-8")
            finally:
                afo.SIZE_FILE = old
        self.assertIn("(7 size sets, all valid)", out.getvalue())
        data = json.loads(text)
        self.assertEqual(data["fileFormatVersion"], "1")
        keys = set(afo.RANGES) - set(afo.OPTIONAL) | set(afo.CHOICES)
        for name, p in data["parameterSets"].items():
            self.assertEqual(set(p), keys, name)
            self.assertTrue(all(isinstance(v, str) for v in p.values()), name)
        self.assertEqual(data["parameterSets"]["SIZE-200"]["forefoot_width"], "75.0")
        # The committed file is the generated file.
        self.assertTrue(same_text(text, old.read_text(encoding="utf-8")))

    def test_failing_set_is_reported(self):
        # A 50 mm trimline is above the ankle (0.3 x 160 = 48 mm) of a 160 mm foot.
        base = dict(M, trimline_height=50, edge_radius=0)
        valid, failed = afo.size_table([160, 200], base)
        self.assertEqual(list(valid), ["SIZE-200"])
        self.assertEqual(list(failed), ["SIZE-160"])
        self.assertTrue(any("trimline_height must be below" in e for e in failed["SIZE-160"]))
        with tempfile.TemporaryDirectory() as tmp:
            path = afo.write_presets(Path(tmp) / "s.json", valid)
            self.assertNotIn("SIZE-160", json.loads(path.read_text(encoding="utf-8"))["parameterSets"])


class TestStrapSlotOffset(unittest.TestCase):
    def test_range(self):
        self.assertEqual(afo.RANGES["strap_slot_offset"], (-10, 10, False))
        self.assertEqual(afo.OPTIONAL["strap_slot_offset"], 0)
        self.assertRegex(SCAD_TEXT, r"(?m)^strap_slot_offset = 0;\s*// \[-10:1:10\]")
        self.assertIn("translate([0, slot_y + strap_slot_offset + leg_y(z), z])", SCAD_TEXT)
        self.assertIn(f"slot_y = {afo.SLOT_Y};", SCAD_TEXT)
        self.assertIn(f"slot_gap = {afo.SLOT_GAP};", SCAD_TEXT)
        for p in (S, M, L):
            self.assertTrue(any("strap_slot_offset" in e for e in afo.validate(dict(p, strap_slot_offset=11))))
            self.assertTrue(any("strap_slot_offset" in e for e in afo.validate(dict(p, strap_slot_offset=-11))))
            for v in (-10, -5, 5, 7):
                self.assertEqual(afo.validate(dict(p, strap_slot_offset=v)), [], v)
            # The slot front edge must stay 1 mm behind the anterior cut: -11 + 8 + 2.5 > -1.
            self.assertIn("strap_slot_offset moves the slots into the anterior cut",
                          afo.validate(dict(p, strap_slot_offset=8)))
        # With no slots the offset has no effect, so any value in range is valid.
        self.assertEqual(afo.validate(dict(M, strap_slot_count=0, strap_slot_offset=10)), [])
        # A narrow ankle: the back of the low slot leaves the leg cavity.
        thin = dict(S, ankle_width=40, heel_width=40, forefoot_width=50, strap_slot_count=2)
        self.assertEqual(afo.validate(thin), [])
        self.assertIn("strap_slot_offset moves the slots past the back of the leg cavity",
                      afo.validate(dict(thin, strap_slot_offset=-10)))

    def test_default_unchanged(self):
        for p in list(afo.PRESETS.values()) + list(afo.sweep_sets().values()):
            self.assertEqual(afo.validate(dict(p, strap_slot_offset=0)), afo.validate(p))
            self.assertEqual(afo.expected_bbox(dict(p, strap_slot_offset=0)), afo.expected_bbox(p))
        with tempfile.TemporaryDirectory() as tmp:
            new = afo.write_presets(Path(tmp) / "p.json")
            self.assertTrue(same_text(new.read_text(encoding="utf-8"),
                                      afo.PRESET_FILE.read_text(encoding="utf-8")))
            self.assertNotIn("strap_slot_offset", new.read_text(encoding="utf-8"))

    def test_bbox_unchanged(self):
        for p in (S, M, L, dict(M, ankle_angle=-10)):
            box = afo.expected_bbox(p)
            for v in (-10, 7):
                self.assertEqual(afo.expected_bbox(dict(p, strap_slot_offset=v)), box)
        # CI renders this case and checks the box against expected_bbox.
        ci = (afo.HERE / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("-P DEMO-M -D strap_slot_offset=-8 -o out/check-slot-offset.stl", ci)


if __name__ == "__main__":
    unittest.main()
