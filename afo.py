"""Parameter checks, presets and optional OpenSCAD render for the demo AFO shell.

DEMONSTRATION ONLY. Not a medical device. Not for patient use.
Standard library only. Run: py -3 afo.py
"""
import json
import math
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAD = HERE / "afo_shell.scad"
PRESET_FILE = HERE / "presets" / "afo_presets.json"
OUT_DIR = HERE / "out"

# name: (min, max, integer?)  All lengths in mm.
RANGES = {
    "foot_length": (120, 320, False),
    "forefoot_width": (50, 120, False),
    "heel_width": (40, 90, False),
    "ankle_width": (40, 100, False),
    "calf_circumference": (150, 450, False),
    "shell_height": (120, 450, False),
    "wall_thickness": (2, 6, False),
    "trimline_height": (10, 60, False),
    "strap_slot_count": (0, 4, True),
    "strap_slot_width": (15, 50, False),
}

# Three synthetic sizes. Not taken from any person.
PRESETS = {
    "DEMO-S": {
        "foot_length": 170, "forefoot_width": 66, "heel_width": 46,
        "ankle_width": 48, "calf_circumference": 220, "shell_height": 200,
        "wall_thickness": 3.0, "trimline_height": 20,
        "strap_slot_count": 1, "strap_slot_width": 25,
    },
    "DEMO-M": {
        "foot_length": 240, "forefoot_width": 90, "heel_width": 62,
        "ankle_width": 66, "calf_circumference": 340, "shell_height": 320,
        "wall_thickness": 3.5, "trimline_height": 30,
        "strap_slot_count": 2, "strap_slot_width": 30,
    },
    "DEMO-L": {
        "foot_length": 290, "forefoot_width": 108, "heel_width": 74,
        "ankle_width": 80, "calf_circumference": 410, "shell_height": 390,
        "wall_thickness": 4.5, "trimline_height": 40,
        "strap_slot_count": 3, "strap_slot_width": 38,
    },
}

CALF_RATIO = 0.85
SLOT_GAP_MIN = 10  # minimum solid material between two strap slots


def derived(p):
    """Return the derived values. Keep in step with afo_shell.scad."""
    k = CALF_RATIO
    calf_width = p["calf_circumference"] / (
        math.pi / 2 * (3 * (1 + k) - math.sqrt((3 + k) * (1 + 3 * k))))
    heel_depth = p["heel_width"] * 1.1
    return {
        "ankle_z": 0.3 * p["foot_length"],
        "heel_depth": heel_depth,
        "ankle_depth": p["ankle_width"] * 0.85,
        "calf_width": calf_width,
        "calf_depth": calf_width * k,
        "slot_z_top": p["shell_height"] - 15 - p["strap_slot_width"] / 2,
        "slot_z_bottom": 0.3 * p["foot_length"] + 20 + p["strap_slot_width"] / 2,
    }


def validate(p):
    """Return a list of error strings. An empty list means the set is valid."""
    errors = []
    for name in sorted(set(p) - set(RANGES)):
        errors.append(f"{name}: unknown parameter")
    for name, (lo, hi, is_int) in RANGES.items():
        if name not in p:
            errors.append(f"{name}: missing")
            continue
        v = p[name]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            errors.append(f"{name}: not a number ({v!r})")
        elif is_int and v != int(v):
            errors.append(f"{name}: must be a whole number ({v})")
        elif not lo <= v <= hi:
            errors.append(f"{name}: {v} is outside {lo}..{hi}")
    if errors:
        return errors  # cross checks need valid numbers

    d = derived(p)
    if p["heel_width"] > p["forefoot_width"]:
        errors.append("heel_width must not exceed forefoot_width")
    if d["calf_width"] <= p["ankle_width"] + 10:
        errors.append(f"calf too small: calf width {d['calf_width']:.1f} must exceed ankle_width + 10")
    if p["trimline_height"] >= d["ankle_z"]:
        errors.append(f"trimline_height must be below the ankle height ({d['ankle_z']:.1f})")
    if p["shell_height"] <= d["ankle_z"] + 50:
        errors.append(f"shell_height must exceed ankle height + 50 ({d['ankle_z'] + 50:.1f})")
    if p["wall_thickness"] * 4 > p["heel_width"]:
        errors.append("wall_thickness is too large for the heel_width")
    n = p["strap_slot_count"]
    if n >= 1 and d["slot_z_top"] <= d["slot_z_bottom"]:
        errors.append("strap slots do not fit between the ankle and the shell top")
    if n >= 2:
        pitch = (d["slot_z_top"] - d["slot_z_bottom"]) / (n - 1)
        if pitch < p["strap_slot_width"] + SLOT_GAP_MIN:
            errors.append(f"strap slots overlap: pitch {pitch:.1f} < slot width + {SLOT_GAP_MIN}")
    return errors


def expected_bbox(p):
    """Return ((xmin, ymin, zmin), (xmax, ymax, zmax)) for the shell."""
    d = derived(p)
    w = p["wall_thickness"]
    half_x = max(d["calf_width"], p["ankle_width"], p["heel_width"], p["forefoot_width"]) / 2 + w
    y_min = -max(d["heel_depth"], d["ankle_depth"], d["calf_depth"]) / 2 - w
    y_max = p["foot_length"] - d["heel_depth"] / 2 + w
    return (-half_x, y_min, -w), (half_x, y_max, p["shell_height"])


def write_presets(path=PRESET_FILE):
    """Validate all presets and write them as an OpenSCAD customizer file."""
    for name, p in PRESETS.items():
        errs = validate(p)
        if errs:
            raise ValueError(f"preset {name} is invalid: {errs}")
    data = {
        "fileFormatVersion": "1",
        "parameterSets": {n: {k: str(v) for k, v in p.items()} for n, p in PRESETS.items()},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def find_openscad():
    """Return the path of an OpenSCAD executable, or None."""
    env = os.environ.get("OPENSCAD")
    if env and Path(env).is_file():
        return env
    for name in ("openscad", "openscad.com", "openscad.exe"):
        found = shutil.which(name)
        if found:
            return found
    for base in (os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""),
                 "/usr/bin", "/usr/local/bin", "/Applications/OpenSCAD.app/Contents/MacOS"):
        for exe in ("OpenSCAD/openscad.com", "OpenSCAD/openscad.exe", "openscad", "OpenSCAD"):
            cand = Path(base) / exe
            if base and cand.is_file():
                return str(cand)
    return None


def read_stl(path):
    """Return (triangle_count, (min_xyz, max_xyz)) for an ASCII or binary STL."""
    data = Path(path).read_bytes()
    verts = []
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if 84 + count * 50 == len(data):  # binary STL
            for i in range(count):
                vals = struct.unpack_from("<12f", data, 84 + i * 50)
                verts.extend((vals[3:6], vals[6:9], vals[9:12]))
            return count, _bounds(verts)
    for line in data.decode("ascii", errors="replace").splitlines():
        parts = line.split()
        if parts[:1] == ["vertex"]:
            verts.append(tuple(float(x) for x in parts[1:4]))
    return len(verts) // 3, _bounds(verts)


def _bounds(verts):
    if not verts:
        return None
    return tuple(min(v[i] for v in verts) for i in range(3)), tuple(max(v[i] for v in verts) for i in range(3))


def check_stl(path, p, tol=1.5):
    """Return a list of problems with a rendered STL. Empty means OK."""
    tris, box = read_stl(path)
    if tris == 0 or box is None:
        return ["STL has no triangles"]
    problems = []
    exp = expected_bbox(p)
    for side in (0, 1):
        for axis in range(3):
            got, want = box[side][axis], exp[side][axis]
            if abs(got - want) > tol:
                problems.append(f"bbox {'min' if side == 0 else 'max'} {'xyz'[axis]}: "
                                f"got {got:.2f}, expected {want:.2f}")
    return problems


def check_png(path):
    data = Path(path).read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ["not a PNG file"]
    if len(data) < 2000:
        return [f"PNG is suspiciously small ({len(data)} bytes)"]
    return []


def render_all(exe):
    """Render STL and PNG for every preset. Return True when all checks pass."""
    OUT_DIR.mkdir(exist_ok=True)
    ok = True
    for name, p in PRESETS.items():
        stl, png = OUT_DIR / f"{name}.stl", OUT_DIR / f"{name}.png"
        base = [exe, "-p", str(PRESET_FILE), "-P", name]
        for out, extra in ((stl, []), (png, ["--render", "--imgsize=800,600", "--autocenter",
                                             "--viewall", "--colorscheme=Tomorrow"])):
            r = subprocess.run(base + extra + ["-o", str(out), str(SCAD)],
                               capture_output=True, text=True)
            if r.returncode != 0 or not out.exists():
                print(f"  {name}: OpenSCAD failed for {out.name}:\n{r.stderr[-800:]}")
                ok = False
        problems = (check_stl(stl, p) if stl.exists() else ["no STL"]) + \
                   (check_png(png) if png.exists() else ["no PNG"])
        if problems:
            ok = False
        tris = read_stl(stl)[0] if stl.exists() else 0
        print(f"  {name}: {tris} triangles, " + ("checks OK" if not problems else "; ".join(problems)))
    return ok


def main():
    print("Demo AFO shell generator. DEMONSTRATION ONLY - not a medical device, not for patient use.")
    print(f"Wrote {write_presets().relative_to(HERE)} ({len(PRESETS)} synthetic presets, all valid)")
    for name, p in PRESETS.items():
        d = derived(p)
        lo, hi = expected_bbox(p)
        size = " x ".join(f"{hi[i] - lo[i]:.0f}" for i in range(3))
        print(f"  {name}: calf width {d['calf_width']:.1f} mm, ankle z {d['ankle_z']:.0f} mm, "
              f"expected envelope {size} mm")
    exe = find_openscad()
    if exe is None:
        print("OpenSCAD was not found on this computer. No PNG or STL was rendered.")
        print("Install OpenSCAD or set the OPENSCAD variable to its path, then run this again.")
        return 0
    print(f"Rendering with {exe}")
    return 0 if render_all(exe) else 1


if __name__ == "__main__":
    sys.exit(main())
