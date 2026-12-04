"""Parameter checks, presets, renders, mass estimate and sweep gallery for the demo AFO shell.

DEMONSTRATION ONLY. Not a medical device. Not for patient use.
Standard library only. Run: py -3 afo.py   (add --sweep for the gallery, --help for all options)
"""
import argparse
import html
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
VIEW_SCAD = HERE / "stl_view.scad"
PRESET_FILE = HERE / "presets" / "afo_presets.json"
SWEEP_FILE = HERE / "presets" / "sweep_presets.json"
OUT_DIR = HERE / "out"

# name: (min, max, integer?)  Lengths in mm, angles in degrees.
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
    "ankle_angle": (-15, 15, False),
    "rim_flare": (0, 10, False),
    "edge_radius": (0, 10, False),
    "vent_rows": (0, 4, True),
    "vent_cols": (0, 4, True),
    "vent_diameter": (4, 12, False),
    "plate_end_wall": (0, 10, False),
    "rim_round": (0, 3, False),
    "strap_slot_offset": (-10, 10, False),
}

# Optional parameters and their defaults. A set may leave them out.
# The defaults give the old shape, so the preset files do not change.
OPTIONAL = {"plate_end_wall": 0, "rim_round": 0, "strap_slot_offset": 0}

# name: allowed text values. The first value is the default.
CHOICES = {
    "side": ("right", "left"),
    "foot_plate": ("full", "three_quarter"),
}

# Three synthetic sizes. Not taken from any person.
PRESETS = {
    "DEMO-S": {
        "foot_length": 170, "forefoot_width": 66, "heel_width": 46,
        "ankle_width": 48, "calf_circumference": 220, "shell_height": 200,
        "wall_thickness": 3.0, "trimline_height": 20,
        "strap_slot_count": 1, "strap_slot_width": 25,
        "ankle_angle": 0, "rim_flare": 3, "edge_radius": 4,
        "vent_rows": 2, "vent_cols": 1, "vent_diameter": 6,
        "side": "left", "foot_plate": "three_quarter",
    },
    "DEMO-M": {
        "foot_length": 240, "forefoot_width": 90, "heel_width": 62,
        "ankle_width": 66, "calf_circumference": 340, "shell_height": 320,
        "wall_thickness": 3.5, "trimline_height": 30,
        "strap_slot_count": 2, "strap_slot_width": 30,
        "ankle_angle": 0, "rim_flare": 4, "edge_radius": 5,
        "vent_rows": 3, "vent_cols": 2, "vent_diameter": 8,
        "side": "right", "foot_plate": "full",
    },
    "DEMO-L": {
        "foot_length": 290, "forefoot_width": 108, "heel_width": 74,
        "ankle_width": 80, "calf_circumference": 410, "shell_height": 390,
        "wall_thickness": 4.5, "trimline_height": 40,
        "strap_slot_count": 3, "strap_slot_width": 38,
        "ankle_angle": 5, "rim_flare": 5, "edge_radius": 6,
        "vent_rows": 4, "vent_cols": 2, "vent_diameter": 10,
        "side": "right", "foot_plate": "full",
    },
}

# Sweep gallery: change one parameter of the base preset at a time.
SWEEP_BASE = "DEMO-M"
SWEEP = (
    ("ankle_angle", (-10, 10)),
    ("rim_flare", (0, 8)),
    ("vent_rows", (0, 4)),
    ("foot_plate", ("three_quarter",)),
    ("side", ("left",)),
)

# Typical handbook densities in g/cm3 for generic polymers.
MATERIALS = {"PP": 0.90, "PA12": 1.01, "PLA": 1.24, "PETG": 1.27}

CALF_RATIO = 0.85
FOREFOOT_SHIFT = 0.08  # medial forefoot shift / forefoot width
FLARE_ZONE = 15        # height of the flared rim zone
SLOT_GAP_MIN = 10      # minimum solid material between two strap slots
SLOT_Y = -11           # strap slot center in Y, just behind the anterior cut
SLOT_GAP = 5           # strap slot size along Y

# Size table: foot lengths and fixed width ratios. Demo round numbers, not anthropometric data.
SIZE_LENGTHS = range(160, 281, 20)
SIZE_RATIOS = {"forefoot_width": 0.375, "heel_width": 0.26, "ankle_width": 0.275}
SIZE_FILE = HERE / "presets" / "size_presets.json"
REPORT_FILE = OUT_DIR / "report.md"

# OpenSCAD camera rotations (x, y, z in degrees) for the right side.
# Rotation (90, 0, 0) looks from -Y, which is behind the heel.
VIEWS = {"front": (90, 0, 180), "side": (90, 0, 90), "back": (90, 0, 0), "iso": (55, 0, 25)}
IMAGE_ARGS = ["--render", "--imgsize=800,600", "--autocenter", "--viewall", "--colorscheme=Tomorrow"]


def derived(p):
    """Return the derived values. Keep in step with afo_shell.scad."""
    k = CALF_RATIO
    calf_width = p["calf_circumference"] / (
        math.pi / 2 * (3 * (1 + k) - math.sqrt((3 + k) * (1 + 3 * k))))
    heel_depth = p["heel_width"] * 1.1
    ankle_z = 0.3 * p["foot_length"]
    forefoot_depth = p["forefoot_width"] * 0.6
    calf_z = p["shell_height"] - FLARE_ZONE
    vd = p["vent_diameter"]
    return {
        "ankle_z": ankle_z,
        "heel_depth": heel_depth,
        "ankle_depth": p["ankle_width"] * 0.85,
        "forefoot_depth": forefoot_depth,
        "forefoot_y": p["foot_length"] - heel_depth / 2 - forefoot_depth / 2,
        "forefoot_shift": FOREFOOT_SHIFT * p["forefoot_width"],
        "calf_width": calf_width,
        "calf_depth": calf_width * k,
        "calf_z": calf_z,
        "lean": math.tan(math.radians(p["ankle_angle"])),
        "plate_end": 0.75 * p["foot_length"] - heel_depth / 2,
        "slot_z_top": p["shell_height"] - 15 - p["strap_slot_width"] / 2,
        "slot_z_bottom": ankle_z + 20 + p["strap_slot_width"] / 2,
        "vent_pitch_x": vd + 6,
        "vent_z_lo": ankle_z + 25 + vd / 2,
        "vent_z_hi": calf_z - 20 - vd / 2,
    }


def leg_y(d, z):
    """Y of the leg axis at height z. The leg pivots at the ankle."""
    return d["lean"] * (z - d["ankle_z"]) if z > d["ankle_z"] else 0.0


def leg_width_at(p, d, z):
    """Inner leg width at height z between the ankle and the calf ring."""
    f = (z - d["ankle_z"]) / (d["calf_z"] - d["ankle_z"])
    return p["ankle_width"] + (d["calf_width"] - p["ankle_width"]) * f


def validate(p):
    """Return a list of error strings. An empty list means the set is valid."""
    errors = []
    p = {**OPTIONAL, **p}
    for name in sorted(set(p) - set(RANGES) - set(CHOICES)):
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
    for name, options in CHOICES.items():
        if name not in p:
            errors.append(f"{name}: missing")
        elif p[name] not in options:
            errors.append(f"{name}: must be one of {', '.join(options)} ({p[name]!r})")
    if errors:
        return errors  # cross checks need valid values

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
    if p["edge_radius"] > d["ankle_z"] - p["trimline_height"] - 5:
        errors.append("edge_radius does not fit between the trimline and the ankle")
    three_q = p["foot_plate"] == "three_quarter"
    plate_y = d["plate_end"] if three_q else p["foot_length"] - d["heel_depth"] / 2
    if three_q and d["plate_end"] < d["heel_depth"] / 2 + 10:
        errors.append("three_quarter foot plate is too short to hold the heel")
    if leg_y(d, p["shell_height"]) > plate_y - 10:
        errors.append("ankle_angle leans the leg past the end of the foot plate")
    rows, cols, vd = p["vent_rows"], p["vent_cols"], p["vent_diameter"]
    if rows >= 1 and cols >= 1:
        lo, hi = d["vent_z_lo"], d["vent_z_hi"]
        if hi < lo:
            errors.append("ventilation holes do not fit between the ankle and the rim")
        elif rows >= 2 and (hi - lo) / (rows - 1) < vd + 5:
            errors.append(f"ventilation rows overlap: pitch {(hi - lo) / (rows - 1):.1f} < diameter + 5")
        half_span = (cols - 1) / 2 * d["vent_pitch_x"] + vd / 2
        if half_span > 0.3 * leg_width_at(p, d, lo):
            errors.append("ventilation pattern is too wide for the posterior leaf")
    if p["plate_end_wall"] >= p["trimline_height"]:
        errors.append("plate_end_wall must be lower than trimline_height")
    if p["rim_round"] >= p["wall_thickness"]:
        errors.append("rim_round must be less than wall_thickness")
    if n >= 1:
        # Slot Y span, relative to the leg axis. Keep it in the side flanges of the leaf.
        y_front = SLOT_Y + p["strap_slot_offset"] + SLOT_GAP / 2
        y_back = SLOT_Y + p["strap_slot_offset"] - SLOT_GAP / 2
        z_low = d["slot_z_top"] if n == 1 else d["slot_z_bottom"]
        if y_front > -1:
            errors.append("strap_slot_offset moves the slots into the anterior cut")
        if y_back < -(leg_depth_at(p, d, z_low) / 2 - 2):
            errors.append("strap_slot_offset moves the slots past the back of the leg cavity")
    return errors


def leg_depth_at(p, d, z):
    """Inner leg depth (Y) at height z between the ankle and the calf ring."""
    f = (z - d["ankle_z"]) / (d["calf_z"] - d["ankle_z"])
    return d["ankle_depth"] + (d["calf_depth"] - d["ankle_depth"]) * f


def _ellipse(cx, cy, a, b, n=720):
    return [(cx + a * math.cos(2 * math.pi * i / n), cy + b * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _convex_hull(pts):
    """Monotone chain convex hull, counter-clockwise."""
    pts = sorted(set(pts))

    def half(seq):
        h = []
        for pt in seq:
            while len(h) >= 2 and _cross(h[-2], h[-1], pt) <= 0:
                h.pop()
            h.append(pt)
        return h[:-1]
    return half(pts) + half(list(reversed(pts)))


def _clip_below(poly, y_max):
    """Clip a convex polygon to y <= y_max."""
    out = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        if a[1] <= y_max:
            out.append(a)
        if (a[1] - y_max) * (b[1] - y_max) < 0:
            t = (y_max - a[1]) / (b[1] - a[1])
            out.append((a[0] + t * (b[0] - a[0]), y_max))
    return out


def plate_x_range(p, d):
    """X range of the sole plate (right side), after the three-quarter cut."""
    w = p["wall_thickness"]
    pts = _ellipse(0, 0, p["heel_width"] / 2 + w, d["heel_depth"] / 2 + w) + \
        _ellipse(-d["forefoot_shift"], d["forefoot_y"],
                 p["forefoot_width"] / 2 + w, d["forefoot_depth"] / 2 + w)
    if p["foot_plate"] == "three_quarter":
        pts = _clip_below(_convex_hull(pts), d["plate_end"])
    xs = [x for x, _ in pts]
    return min(xs), max(xs)


def expected_bbox(p):
    """Return ((xmin, ymin, zmin), (xmax, ymax, zmax)) for the shell."""
    p = {**OPTIONAL, **p}
    d = derived(p)
    w, h, flare, rr = p["wall_thickness"], p["shell_height"], p["rim_flare"], p["rim_round"]
    plate_lo, plate_hi = plate_x_range(p, d)
    leg_half = max(d["calf_width"] + 2 * flare, p["ankle_width"], p["heel_width"]) / 2 + w
    x_lo, x_hi = min(-leg_half, plate_lo), max(leg_half, plate_hi)
    if p["side"] == "left":
        x_lo, x_hi = -x_hi, -x_lo
    rings = ((0.0, d["heel_depth"]), (0.0, d["ankle_depth"]),
             (leg_y(d, d["calf_z"]), d["calf_depth"]),
             (leg_y(d, h - rr), d["calf_depth"] + 2 * flare),
             (leg_y(d, h), d["calf_depth"] + 2 * flare - 2 * rr))
    # The toe wall sits inside the plate outline and below the trimline: no change.
    # strap_slot_offset only moves holes inside the shell: no change.
    y_min = min(c - depth / 2 for c, depth in rings) - w
    if p["foot_plate"] == "three_quarter":
        y_plate = d["plate_end"]
    else:
        y_plate = p["foot_length"] - d["heel_depth"] / 2 + w
    y_max = max(y_plate, leg_y(d, h))
    return (x_lo, y_min, -w), (x_hi, y_max, h)


def sweep_sets():
    """Return {name: params} for the sweep gallery. The base set comes first."""
    base = PRESETS[SWEEP_BASE]
    sets = {"SWEEP-base": dict(base)}
    for name, values in SWEEP:
        for v in values:
            label = str(v).replace("-", "m")
            sets[f"SWEEP-{name}-{label}"] = dict(base, **{name: v})
    return sets


def sweep_caption(p):
    """Describe how a sweep set differs from the base preset."""
    base = PRESETS[SWEEP_BASE]
    diff = [f"{k} = {p[k]}" for k in p if p[k] != base[k]]
    return ", ".join(diff) if diff else f"base ({SWEEP_BASE})"


def _scad_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def write_presets(path=PRESET_FILE, presets=None):
    """Validate all sets and write them as an OpenSCAD customizer file."""
    presets = PRESETS if presets is None else presets
    for name, p in presets.items():
        errs = validate(p)
        if errs:
            raise ValueError(f"preset {name} is invalid: {errs}")
    data = {
        "fileFormatVersion": "1",
        "parameterSets": {n: {k: _scad_value(v) for k, v in p.items()} for n, p in presets.items()},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def size_table(lengths=SIZE_LENGTHS, base=None):
    """Return (valid, failed) for the foot-length size table.

    valid: {name: params}. failed: {name: errors}. Other values come from the base set (DEMO-M).
    """
    base = PRESETS[SWEEP_BASE] if base is None else base
    valid, failed = {}, {}
    for length in lengths:
        p = dict(base, foot_length=length)
        p.update({k: round(r * length, 1) for k, r in SIZE_RATIOS.items()})
        errs = validate(p)
        if errs:
            failed[f"SIZE-{length}"] = errs
        else:
            valid[f"SIZE-{length}"] = p
    return valid, failed


def all_sets():
    """Return {name: params} for the presets, the sweep sets and the valid size sets."""
    return {**PRESETS, **sweep_sets(), **size_table()[0]}


def _num(v):
    return f"{v:g}" if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


def diff_lines(name_a, a, name_b, b):
    """Return text lines that list the parameter and derived-value changes from set a to set b."""
    a, b = {**OPTIONAL, **a}, {**OPTIONAL, **b}
    params = [k for k in list(RANGES) + list(CHOICES) if a[k] != b[k]]
    if not params:
        return [f"{name_a} -> {name_b}: no differences"]
    lines = [f"{name_a} -> {name_b}: {len(params)} parameter(s) differ", "Parameters:"]
    lines += [f"  {k}: {_num(a[k])} -> {_num(b[k])}" for k in params]
    da, db = derived(a), derived(b)
    changed = [k for k in da if abs(db[k] - da[k]) > 1e-9]
    lines.append("Derived values:" if changed else "Derived values: no change")
    lines += [f"  {k}: {da[k]:.2f} -> {db[k]:.2f} ({db[k] - da[k]:+.2f})" for k in changed]
    return lines


def report_text(stl_dir=OUT_DIR, material="PP", density=MATERIALS["PP"]):
    """Return a Markdown report of all parameters, derived values, bbox, volume and mass per preset.

    Volume and mass come from stl_dir/<preset>.stl when it exists, else the cell says "not rendered".
    """
    names = list(PRESETS)
    sets = {n: {**OPTIONAL, **PRESETS[n]} for n in names}

    def row(label, cells):
        return f"| {label} | " + " | ".join(cells) + " |"
    head = [row("Parameter", names), "|---|" + "---|" * len(names)]
    lines = [
        "# AFO parameter report", "",
        "Demonstration only. Not a medical device. Not for patient use. All data is synthetic.", "",
        f"Mass material: {material} ({density:.2f} g/cm3). Volume and mass come from the rendered STL "
        "files; without OpenSCAD the cells say \"not rendered\".", "",
        "## Parameters", "", *head]
    lines += [row(k, [_num(sets[n][k]) for n in names]) for k in list(RANGES) + list(CHOICES)]
    lines += ["", "## Derived values (mm; lean is tan of ankle_angle)", "",
              row("Value", names), head[1]]
    ds = {n: derived(sets[n]) for n in names}
    lines += [row(k, [f"{ds[n][k]:.2f}" for n in names]) for k in ds[names[0]]]
    boxes = {n: expected_bbox(sets[n]) for n in names}
    vol, mass = [], []
    for n in names:
        stl = Path(stl_dir) / f"{n}.stl"
        if stl.is_file():
            _, cm3, grams = mass_report(stl, density)
            vol.append(f"{cm3:.1f} cm3")
            mass.append(f"{grams:.0f} g")
        else:
            vol.append("not rendered")
            mass.append("not rendered")
    lines += ["", "## Bounding box, volume and mass", "", row("Item", names), head[1],
              row("bbox min x, y, z (mm)", [", ".join(f"{v:.1f}" for v in boxes[n][0]) for n in names]),
              row("bbox max x, y, z (mm)", [", ".join(f"{v:.1f}" for v in boxes[n][1]) for n in names]),
              row("envelope (mm)", [" x ".join(f"{boxes[n][1][i] - boxes[n][0][i]:.0f}" for i in range(3))
                                    for n in names]),
              row("volume", vol), row(f"mass ({material})", mass)]
    return "\n".join(lines) + "\n"


def write_report(path=REPORT_FILE, stl_dir=OUT_DIR, material="PP", density=MATERIALS["PP"]):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report_text(stl_dir, material, density), encoding="utf-8", newline="\n")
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


def read_triangles(path):
    """Return a list of triangles (three xyz tuples each) from an ASCII or binary STL."""
    data = Path(path).read_bytes()
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if 84 + count * 50 == len(data):  # binary STL
            tris = []
            for i in range(count):
                vals = struct.unpack_from("<12f", data, 84 + i * 50)
                tris.append((vals[3:6], vals[6:9], vals[9:12]))
            return tris
    verts = []
    for line in data.decode("ascii", errors="replace").splitlines():
        parts = line.split()
        if parts[:1] == ["vertex"]:
            verts.append(tuple(float(x) for x in parts[1:4]))
    return [tuple(verts[i:i + 3]) for i in range(0, len(verts) - 2, 3)]


def read_stl(path):
    """Return (triangle_count, (min_xyz, max_xyz)) for an ASCII or binary STL."""
    tris = read_triangles(path)
    return len(tris), _bounds([v for t in tris for v in t])


def _bounds(verts):
    if not verts:
        return None
    return tuple(min(v[i] for v in verts) for i in range(3)), tuple(max(v[i] for v in verts) for i in range(3))


def stl_volume(tris):
    """Volume in mm3 of a closed mesh (sum of signed tetrahedra from the origin)."""
    total = 0.0
    for a, b, c in tris:
        total += (a[0] * (b[1] * c[2] - b[2] * c[1])
                  - a[1] * (b[0] * c[2] - b[2] * c[0])
                  + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return abs(total) / 6.0


def mass_report(path, density):
    """Return (triangles, volume in cm3, mass in g) for an STL and a density in g/cm3."""
    tris = read_triangles(path)
    cm3 = stl_volume(tris) / 1000.0
    return len(tris), cm3, cm3 * density


def mass_with_infill(volume_cm3, density, infill_pct, shell_fraction=0.5):
    """Rough printed mass in g. The shell share is solid; the rest is filled at infill_pct."""
    return density * volume_cm3 * (shell_fraction + (1 - shell_fraction) * infill_pct / 100)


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


def view_rotation(view, side="right"):
    """Camera rotation for a view. The side view always shows the lateral face."""
    rx, ry, rz = VIEWS[view]
    if view == "side" and side == "left":
        rz = 270
    return rx, ry, rz


def stl_command(exe, preset_file, name, stl):
    return [exe, "-p", str(preset_file), "-P", name, "-o", str(stl), str(SCAD)]


def common_camera(bboxes):
    """Camera distance in mm that fits the largest box: 2.2 x the largest diagonal, at least 100."""
    if not bboxes:
        raise ValueError("common_camera needs at least one bounding box")
    diag = max(math.dist(lo, hi) for lo, hi in bboxes)
    return max(100, round(2.2 * diag))


def png_command(exe, stl, png, view=None, side="right", dist=None):
    """Command that renders a PNG of an STL file. view=None keeps the default camera.

    dist: a fixed camera distance in mm (common scale). It replaces --viewall.
    """
    if dist is None:
        cmd = [exe] + IMAGE_ARGS
    else:
        cmd = [exe] + [a for a in IMAGE_ARGS if a != "--viewall"]
    if view is not None or dist is not None:
        rx, ry, rz = view_rotation(view or "iso", side)
        cmd += [f"--camera=0,0,0,{rx},{ry},{rz},{500 if dist is None else dist}",
                "--projection=" + ("p" if view in (None, "iso") else "o")]
    return cmd + ["-D", f'stl_file="{Path(stl).resolve().as_posix()}"', "-o", str(png), str(VIEW_SCAD)]


def _run(cmd, out):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not Path(out).exists():
        print(f"  OpenSCAD failed for {Path(out).name}:\n{r.stderr[-800:]}")
        return False
    return True


def _render_set(exe, preset_file, name, p, out_dir, views, material, density, dist=None):
    """Render one parameter set. Return (problems, mass in g or None)."""
    stl = out_dir / f"{name}.stl"
    _run(stl_command(exe, preset_file, name, stl), stl)
    if not stl.exists():
        print(f"  {name}: no STL")
        return ["no STL"], None
    problems = check_stl(stl, p)
    for view in views:
        png = out_dir / (f"{name}.png" if view is None else f"{name}_{view}.png")
        _run(png_command(exe, stl, png, view, p["side"], dist), png)
        problems += check_png(png) if png.exists() else [f"no {png.name}"]
    tris, cm3, grams = mass_report(stl, density)
    if cm3 <= 0:
        problems.append("STL volume is zero")
    print(f"  {name}: {tris} triangles, " + ("checks OK" if not problems else "; ".join(problems)))
    print(f"    volume {cm3:.1f} cm3, mass {grams:.0f} g ({material}, {density:.2f} g/cm3)")
    return problems, grams


def render_all(exe, material="PP", density=MATERIALS["PP"], dist=None):
    """Render STL and five PNG views for every preset. Return True when all checks pass."""
    OUT_DIR.mkdir(exist_ok=True)
    ok = True
    for name, p in PRESETS.items():
        problems, _ = _render_set(exe, PRESET_FILE, name, p, OUT_DIR,
                                  [None] + list(VIEWS), material, density, dist)
        ok = ok and not problems
    return ok


def write_gallery(entries, path, material, density):
    """Write an HTML gallery. entries: dicts with name, caption, png, mass_g, problems."""
    cards = []
    for e in entries:
        mass = "n/a" if e["mass_g"] is None else f"{e['mass_g']:.0f} g"
        status = "checks OK" if not e["problems"] else "; ".join(e["problems"])
        cards.append(
            f'<figure><img src="{html.escape(e["png"])}" alt="{html.escape(e["name"])}">'
            f'<figcaption><b>{html.escape(e["name"])}</b><br>{html.escape(e["caption"])}<br>'
            f'mass {html.escape(mass)} ({html.escape(material)}, {density:.2f} g/cm3), '
            f'{html.escape(status)}</figcaption></figure>')
    page = (
        "<!doctype html><html><head><meta charset=\"utf-8\"><title>AFO parameter sweep</title>"
        "<style>body{font-family:sans-serif;margin:16px}"
        "main{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}"
        "figure{margin:0;border:1px solid #ccc;padding:6px}img{width:100%}</style></head><body>"
        "<h1>AFO parameter sweep</h1>"
        "<p><b>Demonstration only. Not a medical device. Not for patient use.</b> "
        f"Each image changes one parameter of the synthetic {SWEEP_BASE} preset.</p>"
        "<main>" + "".join(cards) + "</main></body></html>\n")
    path.write_text(page, encoding="utf-8")
    return path


def render_sweep(exe, material="PP", density=MATERIALS["PP"], dist=None):
    """Render the sweep sets (STL and iso PNG) and write gallery.html. Return True when all pass."""
    sweep_dir = OUT_DIR / "sweep"
    sweep_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, p in sweep_sets().items():
        problems, grams = _render_set(exe, SWEEP_FILE, name, p, sweep_dir, ["iso"], material, density, dist)
        entries.append({"name": name, "caption": sweep_caption(p), "png": f"{name}_iso.png",
                        "mass_g": grams, "problems": problems})
    gallery = write_gallery(entries, sweep_dir / "gallery.html", material, density)
    print(f"Wrote {gallery.relative_to(HERE).as_posix()} ({len(entries)} images)")
    return all(not e["problems"] for e in entries)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Demo AFO shell generator (not a medical device).")
    ap.add_argument("--material", choices=sorted(MATERIALS), default="PP",
                    help="material for the mass estimate (default PP)")
    ap.add_argument("--density", type=float, help="density in g/cm3; overrides --material")
    ap.add_argument("--sweep", action="store_true", help="also render the parameter sweep gallery")
    ap.add_argument("--mass", metavar="STL", help="print volume and mass of one STL file, then stop")
    ap.add_argument("--infill", type=float, default=100, metavar="PCT",
                    help="print infill in percent for the --mass estimate, 0 to 100 (default 100)")
    ap.add_argument("--shell-fraction", type=float, default=0.5, metavar="F",
                    help="share of the volume printed solid as walls, 0 to 1 (default 0.5)")
    ap.add_argument("--common-scale", action="store_true",
                    help="render all images with one camera distance, so they share one scale")
    ap.add_argument("--report", action="store_true",
                    help="write out/report.md (parameters, derived values, bbox, volume, mass), then stop")
    ap.add_argument("--diff", nargs=2, metavar=("A", "B"),
                    help="print how parameter set B differs from set A, then stop")
    ap.add_argument("--size-table", action="store_true",
                    help="write presets/size_presets.json (foot length 160 to 280 mm), then stop")
    args = ap.parse_args(argv)
    if not (math.isfinite(args.infill) and 0 <= args.infill <= 100):
        ap.error("--infill must be 0 to 100")
    if not (math.isfinite(args.shell_fraction) and 0 <= args.shell_fraction <= 1):
        ap.error("--shell-fraction must be 0 to 1")
    if args.density is not None:
        if not (math.isfinite(args.density) and args.density > 0):
            ap.error("--density must be a positive number")
        material, density = "custom", args.density
    else:
        material, density = args.material, MATERIALS[args.material]

    print("Demo AFO shell generator. DEMONSTRATION ONLY - not a medical device, not for patient use.")
    if args.mass:
        if not Path(args.mass).is_file():
            print(f"No such file: {args.mass}")
            return 2
        tris, cm3, grams = mass_report(args.mass, density)
        print(f"{args.mass}: {tris} triangles, volume {cm3:.1f} cm3, "
              f"mass {grams:.0f} g ({material}, {density:.2f} g/cm3)")
        if args.infill != 100:
            g = mass_with_infill(cm3, density, args.infill, args.shell_fraction)
            print(f"  with {args.infill:g} % infill and shell fraction {args.shell_fraction:g}: "
                  f"mass {g:.0f} g (rough planning number)")
        return 0
    if args.diff:
        sets = all_sets()
        unknown = [n for n in args.diff if n not in sets]
        if unknown:
            print(f"Unknown parameter set: {', '.join(unknown)}. Known sets: {', '.join(sets)}")
            return 2
        a, b = args.diff
        print("\n".join(diff_lines(a, sets[a], b, sets[b])))
        return 0
    if args.report:
        path = write_report(material=material, density=density)
        print(f"Wrote {path.relative_to(HERE).as_posix()} ({len(PRESETS)} presets, "
              f"{len(RANGES) + len(CHOICES)} parameter rows)")
        return 0
    if args.size_table:
        valid, failed = size_table()
        path = write_presets(SIZE_FILE, valid)
        shown = path.relative_to(HERE) if path.is_relative_to(HERE) else path
        print(f"Wrote {shown.as_posix()} ({len(valid)} size sets, all valid)")
        for name, errs in failed.items():
            print(f"  {name} not written: {'; '.join(errs)}")
        return 0

    print(f"Wrote {write_presets().relative_to(HERE).as_posix()} ({len(PRESETS)} synthetic presets, all valid)")
    for name, p in PRESETS.items():
        d = derived(p)
        lo, hi = expected_bbox(p)
        size = " x ".join(f"{hi[i] - lo[i]:.0f}" for i in range(3))
        print(f"  {name}: calf width {d['calf_width']:.1f} mm, ankle z {d['ankle_z']:.0f} mm, "
              f"expected envelope {size} mm")
    if args.sweep:
        sets = sweep_sets()
        path = write_presets(SWEEP_FILE, sets)
        print(f"Wrote {path.relative_to(HERE).as_posix()} ({len(sets)} sweep sets around {SWEEP_BASE}, all valid)")
    dist = None
    if args.common_scale:
        rendered = list(PRESETS.values()) + (list(sweep_sets().values()) if args.sweep else [])
        dist = common_camera([expected_bbox(p) for p in rendered])
        print(f"Common scale: camera distance {dist} mm for all images")
    exe = find_openscad()
    if exe is None:
        print("OpenSCAD was not found on this computer. No PNG or STL was rendered.")
        print("Install OpenSCAD or set the OPENSCAD variable to its path, then run this again.")
        return 0
    print(f"Rendering with {exe}")
    ok = render_all(exe, material, density, dist)
    if args.sweep:
        ok = render_sweep(exe, material, density, dist) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
