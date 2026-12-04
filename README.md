# Parametric orthosis demo

[![ci](https://github.com/andrew-myers-collab/parametric-orthosis-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/parametric-orthosis-demo/actions/workflows/ci.yml)

> **Demonstration only. This is not a medical device. Do not use it for patient care, fitting or fabrication.**
> The geometry is a teaching simplification built from general public knowledge. It has no clinical validation.

## Problem

Custom ankle-foot orthoses (AFOs) are shaped from a few body measurements. This project shows, in a small
and readable form, how such a shell can be described with parameters: a parametric OpenSCAD model turns
sixteen numbers (plus three optional ones) and two choices into a posterior-leaf style shell, and a standard-library Python script
checks that each set is in range and consistent before anything is rendered. The script also renders four
standard views, estimates the part mass from the STL, and builds a parameter sweep gallery.

## Quick start (30 seconds)

```
py -3 afo.py                              # validate, write presets, render if OpenSCAD is present
py -3 afo.py --sweep                      # same, plus the parameter sweep gallery
py -3 afo.py --mass out/DEMO-M.stl --material PETG   # volume and mass of a rendered STL
py -3 afo.py --mass out/DEMO-M.stl --material PETG --infill 20   # plus a rough printed mass
py -3 afo.py --sweep --common-scale       # all images at one camera distance (one scale)
py -3 afo.py --report                     # write out/report.md (parameters, derived values, bbox, mass)
py -3 afo.py --diff DEMO-M SWEEP-ankle_angle-10   # what differs between two parameter sets
py -3 afo.py --size-table                 # write presets/size_presets.json (foot length 160-280 mm)
py -3 -m unittest discover -s tests -v    # run the tests
```

On Linux and macOS, use `python3` in place of `py -3`.
To render by hand: `openscad -p presets/afo_presets.json -P DEMO-M -o out/DEMO-M.stl afo_shell.scad`.
You can also open `afo_shell.scad` in OpenSCAD and pick a preset in the Customizer panel.
If OpenSCAD is not on the PATH, set `OPENSCAD` to its full path.

## Sample output

Real renders from the GitHub Actions run (OpenSCAD 2021.01 on Ubuntu). Each image is zoomed to fit its
own part, so the images do not share one scale. Front looks from the toes (+Y), back from behind the heel,
side from the lateral face, and iso from behind and above.

| Preset | front | side (lateral) | back | iso |
|---|---|---|---|---|
| DEMO-S (left, 3/4 plate) | ![DEMO-S front](docs/DEMO-S_front.png) | ![DEMO-S side](docs/DEMO-S_side.png) | ![DEMO-S back](docs/DEMO-S_back.png) | ![DEMO-S iso](docs/DEMO-S_iso.png) |
| DEMO-M (right, full plate) | ![DEMO-M front](docs/DEMO-M_front.png) | ![DEMO-M side](docs/DEMO-M_side.png) | ![DEMO-M back](docs/DEMO-M_back.png) | ![DEMO-M iso](docs/DEMO-M_iso.png) |
| DEMO-L (right, 5 deg dorsiflexion) | ![DEMO-L front](docs/DEMO-L_front.png) | ![DEMO-L side](docs/DEMO-L_side.png) | ![DEMO-L back](docs/DEMO-L_back.png) | ![DEMO-L iso](docs/DEMO-L_iso.png) |

In the side views the toes point right for the right shells and left for the left shell (DEMO-S), because
the camera always looks at the lateral face. The DEMO-L side view shows the leaf and strap slots leaning
forward by 5 degrees.

Real output of `py -3 afo.py --sweep` on a computer without OpenSCAD:

```
Demo AFO shell generator. DEMONSTRATION ONLY - not a medical device, not for patient use.
Wrote presets/afo_presets.json (3 synthetic presets, all valid)
  DEMO-S: calf width 75.6 mm, ankle z 51 mm, expected envelope 88 x 140 x 203 mm
  DEMO-M: calf width 116.8 mm, ankle z 72 mm, expected envelope 132 x 267 x 324 mm
  DEMO-L: calf width 140.9 mm, ankle z 87 mm, expected envelope 160 x 299 x 394 mm
Wrote presets/sweep_presets.json (9 sweep sets around DEMO-M, all valid)
OpenSCAD was not found on this computer. No PNG or STL was rendered.
Install OpenSCAD or set the OPENSCAD variable to its path, then run this again.
```

With OpenSCAD, the script continues. Real output of `python afo.py --sweep` and
`python afo.py --mass out/DEMO-M.stl --material PETG` from the GitHub Actions run:

```
Rendering with /usr/bin/openscad
  DEMO-S: 1936 triangles, checks OK
    volume 88.5 cm3, mass 80 g (PP, 0.90 g/cm3)
  DEMO-M: 3024 triangles, checks OK
    volume 262.8 cm3, mass 237 g (PP, 0.90 g/cm3)
  DEMO-L: 3568 triangles, checks OK
    volume 503.4 cm3, mass 453 g (PP, 0.90 g/cm3)
  SWEEP-base: 3024 triangles, checks OK
    volume 262.8 cm3, mass 237 g (PP, 0.90 g/cm3)
  SWEEP-ankle_angle-m10: 3088 triangles, checks OK
    volume 262.8 cm3, mass 237 g (PP, 0.90 g/cm3)
  SWEEP-ankle_angle-10: 3120 triangles, checks OK
    volume 262.8 cm3, mass 237 g (PP, 0.90 g/cm3)
  SWEEP-rim_flare-0: 2876 triangles, checks OK
    volume 262.5 cm3, mass 236 g (PP, 0.90 g/cm3)
  SWEEP-rim_flare-8: 3024 triangles, checks OK
    volume 263.2 cm3, mass 237 g (PP, 0.90 g/cm3)
  SWEEP-vent_rows-0: 2208 triangles, checks OK
    volume 263.9 cm3, mass 237 g (PP, 0.90 g/cm3)
  SWEEP-vent_rows-4: 3296 triangles, checks OK
    volume 262.5 cm3, mass 236 g (PP, 0.90 g/cm3)
  SWEEP-foot_plate-three_quarter: 2736 triangles, checks OK
    volume 224.4 cm3, mass 202 g (PP, 0.90 g/cm3)
  SWEEP-side-left: 3024 triangles, checks OK
    volume 262.8 cm3, mass 237 g (PP, 0.90 g/cm3)
Wrote out/sweep/gallery.html (9 images)
Demo AFO shell generator. DEMONSTRATION ONLY - not a medical device, not for patient use.
out/DEMO-M.stl: 3024 triangles, volume 262.8 cm3, mass 334 g (PETG, 1.27 g/cm3)
```

For each preset the script writes `out/<preset>.stl`, `out/<preset>.png` (default camera, as before) and
`out/<preset>_{front,side,back,iso}.png`. It checks that each STL has triangles, a non-zero volume and a
bounding box within 1.5 mm of the expected envelope, and that each PNG is a real PNG file. Without
OpenSCAD the script validates the parameters, writes the presets, and says that nothing was rendered.

## Parameters

| Name | Range | Meaning |
|---|---|---|
| foot_length | 120-320 mm | heel to toe |
| forefoot_width | 50-120 mm | width across the forefoot |
| heel_width | 40-90 mm | width of the heel |
| foot_plate | full, three_quarter | foot plate length |
| ankle_width | 40-100 mm | width at the ankle |
| calf_circumference | 150-450 mm | girth at the calf ring, 15 mm below the shell top |
| shell_height | 120-450 mm | floor to shell top |
| ankle_angle | -15 to 15 deg | leg lean at the ankle; + is dorsiflexion (toward the toes), 0 is neutral |
| side | right, left | which leg; left is a mirror image of right |
| wall_thickness | 2-6 mm | shell wall |
| trimline_height | 10-60 mm | height of the foot side walls and the anterior cut |
| rim_flare | 0-10 mm | outward flare of the calf rim on each side |
| edge_radius | 0-10 mm | fillet radius where the foot wall meets the leaf |
| strap_slot_count | 0-4 | number of strap slot pairs on the leg flanges |
| strap_slot_width | 15-50 mm | strap width (vertical slot length) |
| vent_rows | 0-4 | rows of ventilation holes in the posterior leaf |
| vent_cols | 0-4 | columns of ventilation holes |
| vent_diameter | 4-12 mm | ventilation hole diameter |
| plate_end_wall | 0-10 mm, default 0 | toe wall height at the end of a three_quarter plate; 0 = no wall |
| rim_round | 0-3 mm, default 0 | chamfer of the outer rim top edge; 0 = sharp rim |
| strap_slot_offset | -10 to 10 mm, default 0 | shift of the strap slot centers along Y; + is toward the toes |

`plate_end_wall`, `rim_round` and `strap_slot_offset` are optional. A set that leaves them out gets the
default 0, which gives the old shape, so the DEMO-S/M/L and sweep preset files do not change.

Cross checks: heel not wider than forefoot, calf wider than ankle + 10, trimline below the ankle, shell
taller than ankle + 50, wall not more than a quarter of the heel width, strap slots fit and do not overlap,
edge radius fits below the ankle, the leaning leg stays 10 mm behind the plate end, a three-quarter plate
still holds the heel, vent rows fit and do not overlap, the vent pattern stays in the middle 60 % of
the leaf width, the toe wall is lower than the trimline, the rim chamfer is less than the wall
thickness, and shifted strap slots stay between the anterior cut and the back of the leg cavity.

## Features

### Ankle angle
`ankle_angle` leans the leg about the ankle height. The calf ring and the rim move along Y by
`tan(angle) x (z - ankle height)`. The anterior cut and the strap slots follow the leaning leg axis, so
the leaf stays a half shell. Demo: `SWEEP-ankle_angle-m10` and `SWEEP-ankle_angle-10` in the gallery.

### Left/right mirror
`side = "left"` mirrors the right shell in X. The forefoot is shifted medially by 8 % of its width, so
left and right shells differ. DEMO-S is a left shell. The side view always shows the lateral face.

### Rounded corners and flared calf rim
`rim_flare` widens the leg over the top 15 mm, so the rim turns out from the calf. `edge_radius` puts a
concave fillet where the foot side wall meets the front edge of the leaf. Strap slots now have round ends.
Other edges stay sharp (see Limits).

### Ventilation holes
`vent_rows` x `vent_cols` round holes go through the posterior leaf, between the ankle and the calf ring.
Set either count to 0 to turn them off.

### Foot plate length
`foot_plate = "three_quarter"` ends the plate at 75 % of the foot length from the back of the heel. The
default `full` keeps the old full-length plate.

### Standard views
Each preset gets front, side (lateral), back and isometric PNGs. The images are made from the rendered STL
through `stl_view.scad`, so the model is rendered only once per preset. The iso camera (55, 0, 25) is the
OpenSCAD default view, so `out/<preset>.png` and `out/<preset>_iso.png` are the same image.

### Volume and mass estimate
The script sums signed tetrahedra over the STL triangles to get the volume, then multiplies by a density.
`--material` picks PP (0.90), PA12 (1.01), PLA (1.24) or PETG (1.27 g/cm3), typical handbook values;
`--density` sets any other value. `--mass FILE.stl` works on any closed STL.

Real results from the GitHub Actions run, in PP (0.90 g/cm3): DEMO-S 88.5 cm3 / 80 g, DEMO-M
262.8 cm3 / 237 g, DEMO-L 503.4 cm3 / 453 g. DEMO-M in PETG (1.27 g/cm3): 334 g. The numbers agree with
the geometry. The ankle angle is a shear, so it does not change the volume (262.8 cm3 at -10, 0 and +10).
Removing the six 8 mm vent holes in a 3.5 mm wall adds 1.1 cm3 (263.9 vs 262.8). The three-quarter
plate removes 38.4 cm3.

### Parameter sweep gallery
`--sweep` writes `presets/sweep_presets.json` (DEMO-M plus eight sets that each change one value:
ankle angle -10/+10, rim flare 0/8, vent rows 0/4, three-quarter plate, left side), renders an iso view of
each, and writes `out/sweep/gallery.html` with the images and masses.

Real sweep results from the GitHub Actions run (PP, 0.90 g/cm3). The repository keeps four sweep images.
The others are in the `renders` artifact, or are shown by a preset above.

| Set | Change from DEMO-M | Volume | Mass | Image |
|---|---|---|---|---|
| SWEEP-base | none | 262.8 cm3 | 237 g | same as DEMO-M iso above |
| SWEEP-ankle_angle-m10 | ankle_angle = -10 (calf leans back) | 262.8 cm3 | 237 g | ![ankle -10](docs/SWEEP-ankle_angle-m10_iso.png) |
| SWEEP-ankle_angle-10 | ankle_angle = 10 (calf leans toward the toes) | 262.8 cm3 | 237 g | ![ankle +10](docs/SWEEP-ankle_angle-10_iso.png) |
| SWEEP-rim_flare-0 | rim_flare = 0 | 262.5 cm3 | 236 g | in the artifact |
| SWEEP-rim_flare-8 | rim_flare = 8 | 263.2 cm3 | 237 g | ![flare 8](docs/SWEEP-rim_flare-8_iso.png) |
| SWEEP-vent_rows-0 | vent_rows = 0 (no vents) | 263.9 cm3 | 237 g | ![no vents](docs/SWEEP-vent_rows-0_iso.png) |
| SWEEP-vent_rows-4 | vent_rows = 4 | 262.5 cm3 | 236 g | in the artifact |
| SWEEP-foot_plate-three_quarter | foot_plate = three_quarter | 224.4 cm3 | 202 g | see DEMO-S above |
| SWEEP-side-left | side = left | 262.8 cm3 | 237 g | see DEMO-S above |

### Common image scale
`--common-scale` renders every image with one fixed camera distance in place of `--viewall`, so a
larger shell looks larger. `common_camera()` takes the expected bounding boxes of all sets in the run
(presets, plus the sweep sets with `--sweep`) and returns 2.2 x the largest box diagonal, rounded to a
whole mm and at least 100 mm. For the three presets this is 1144 mm (set by DEMO-L). Without the flag
the image commands are the same as before. The look of the PNGs is verified only in GitHub Actions.

### Infill-aware mass estimate
`--infill PCT` (0 to 100, default 100) and `--shell-fraction F` (0 to 1, default 0.5) add a second mass
line to `--mass`: `mass = density x volume x (F + (1 - F) x PCT / 100)`. `F` is the share of the volume
that the printer lays down solid as walls and skins. This is a rough planning number, not a slicer
result. At the default 100 % the output is the old single line. Example from the published DEMO-M
volume: 262.8 cm3 in PETG at 20 % infill gives 1.27 x 262.8 x 0.6 = 200 g, against 334 g solid.

### Toe wall for the three-quarter plate
`plate_end_wall` adds a wall of this height across the end of a `three_quarter` plate. It is one `cube`
(one wall thickness deep in Y), cut to the plate outline, so it stays inside the old bounding box. It
must be lower than `trimline_height`. It has no effect on a `full` plate. The render is verified only
in GitHub Actions: the workflow renders DEMO-S with `plate_end_wall = 8`, checks the bounding box, and
checks that the volume grows.

### Rounded rim edge (simple chamfer)
`rim_round` chamfers the outer top edge of the calf rim. The rim hull gets one extra thin disk: the
full-size disk sits `rim_round` mm below the top, and the top disk is `rim_round` mm smaller on each
side. The inner surface does not change. The width of the bounding box does not change. With a leg lean,
the back of the box moves by `tan(angle) x rim_round` at most, and `expected_bbox` includes this.

Because the full-size disk sits `rim_round` mm lower, the flare cone below it gets a little steeper.
With `rim_flare > 0` this can add more material than the chamfer removes: in the GitHub Actions run,
DEMO-M with `rim_round = 2` measured 263.2 cm3 against 262.8 cm3 without it. With `rim_flare = 0` the
cone is straight and the chamfer only removes material. The render is verified only in GitHub Actions:
the workflow renders DEMO-M with `rim_round = 2` (checks the bounding box and that the volume changes)
and the `rim_flare = 0` sweep set with `rim_round = 2` (checks the bounding box and that the volume
gets smaller).

### Parameter report file
`--report` writes `out/report.md` and stops. It has three Markdown tables with one column per preset
(DEMO-S, DEMO-M, DEMO-L): all 21 parameters (optional ones with their defaults filled in), the derived
values, and the expected bounding box, envelope, volume and mass. Volume and mass come from
`out/<preset>.stl` when that file exists; without OpenSCAD the cells say "not rendered". Use
`--material` or `--density` to pick the mass material. The text has no date or time, so a rerun on the
same files gives the same file. Part of the real output on a computer without OpenSCAD:

```
| Item | DEMO-S | DEMO-M | DEMO-L |
|---|---|---|---|
| bbox min x, y, z (mm) | -43.8, -38.1, -3.0 | -65.9, -57.1, -3.5 | -79.9, -45.2, -4.5 |
| bbox max x, y, z (mm) | 43.8, 102.2, 200.0 | 65.9, 209.4, 320.0 | 79.9, 253.8, 390.0 |
| envelope (mm) | 88 x 140 x 203 | 132 x 267 x 324 | 160 x 299 x 394 |
| volume | not rendered | not rendered | not rendered |
| mass (PP) | not rendered | not rendered | not rendered |
```

### Two-set diff
`--diff A B` prints the parameters that differ from set A to set B, then each derived value that
changes, with the signed change. A and B can be any preset, sweep set or size set name. Identical sets
print "no differences". An unknown name prints the known names and exits with code 2. Real output:

```
DEMO-M -> SWEEP-ankle_angle-10: 1 parameter(s) differ
Parameters:
  ankle_angle: 0 -> 10
Derived values:
  lean: 0.00 -> 0.18 (+0.18)
```

### Sizing table from foot length
`--size-table` writes `presets/size_presets.json` with seven sets, SIZE-160 to SIZE-280 (foot length in
20 mm steps). Three widths follow the foot length: `forefoot_width = 0.375 x L`, `heel_width = 0.26 x L`
and `ankle_width = 0.275 x L`, rounded to 0.1 mm. All other values come from DEMO-M. These ratios are
demo round numbers, not anthropometric data. Each set must pass `validate`; a set that fails is listed
with its errors and is not written. All seven sets pass. The file uses the Customizer format, so
`openscad -p presets/size_presets.json -P SIZE-200 -o out/SIZE-200.stl afo_shell.scad` renders one.

| Set | foot_length | forefoot_width | heel_width | ankle_width |
|---|---|---|---|---|
| SIZE-160 | 160 | 60.0 | 41.6 | 44.0 |
| SIZE-200 | 200 | 75.0 | 52.0 | 55.0 |
| SIZE-240 | 240 | 90.0 | 62.4 | 66.0 |
| SIZE-280 | 280 | 105.0 | 72.8 | 77.0 |

### Strap slot offset
`strap_slot_offset` moves the strap slot centers along Y (+ toward the toes), from the default -11 mm
behind the leg axis. The `.scad` change is one `translate`. The slots are holes inside the shell, so the
bounding box does not change. Validation keeps the front edge of a slot 1 mm behind the anterior cut
(in practice an offset of 7.5 mm or less) and the back edge 2 mm inside the leg cavity at the lowest
slot. The render is verified only in GitHub Actions: the workflow renders DEMO-M with
`strap_slot_offset = -8`, checks the bounding box, and checks that the volume changes.

## Design notes

- The leg is three chained hulls of thin elliptical disks: heel, ankle, calf, rim. Chained hulls keep the
  waist at the ankle; one hull would fill it in.
- The calf width comes from the circumference with Ramanujan's ellipse perimeter, at a fixed
  depth/width ratio of 0.85.
- Hidden ratios (ankle height = 0.3 x foot length, heel depth = 1.1 x heel width, forefoot shift = 0.08 x
  forefoot width, and so on) are round numbers chosen for the demo, not anthropometric data.
- The shell is outer body minus inner body, then an anterior cut. Below the ankle the cut is a 2D profile
  with the fillet circle, extruded along X; above the ankle it is a sheared half space that follows the leg
  lean. That leaves a posterior leaf, a heel cup and a foot plate with low side walls.
- Edge rounding uses 2D circles and hulls only. A Minkowski sum would round every edge, but it is very slow
  in OpenSCAD 2021.01 on a non-convex shell.
- The expected bounding box is computed in Python for every option (lean, flare, mirror, clipped plate
  outline), and the rendered STL must match it.
- The presets file uses the OpenSCAD Customizer JSON format, so one file serves both the GUI and the CLI.
- The tests keep the Python ranges, choices, defaults and derived formulas in step with the `.scad` file.

## Limits

- Not a medical device. No clinical, mechanical or material validation of any kind.
- Shapes are ellipses, not scanned anatomy. The ankle angle is a simple shear, not a joint model.
- Only the trimline corners and the slot ends are rounded. The rim gets an optional flat chamfer
  (`rim_round`), not a true round. The cut edges stay sharp.
- The mass estimate is volume x density. The infill option is a simple two-part blend (solid shell share
  plus filled core). It ignores slicer settings, top and bottom layers, supports and tolerances.
- The model is compiled and rendered only in the GitHub Actions workflow, with the OpenSCAD version that
  Ubuntu packages (2021.01). Other OpenSCAD versions are not tested.
- Left and right differ only by a medial forefoot shift of 8 % of the forefoot width. The difference is
  clear in the front, back and side views but hard to see in the iso view.
- By default each PNG is zoomed to fit its own part (`--viewall`), so images do not share one scale.
  Use `--common-scale` for one scale. The images in this README use the default.
- The three-quarter plate ends in a straight cut. The optional toe wall (`plate_end_wall`) is a flat
  block with square edges.
- The size table scales only the foot length and three widths. Calf, shell height and all other values
  stay at DEMO-M, so the small sizes have a tall shell. No size set is rendered in CI.
- `--report` reads any `out/<preset>.stl` that exists. It does not check that the STL is current, so
  render again after a parameter change.

## Data

All data is synthetic. The three presets (DEMO-S, DEMO-M, DEMO-L), the sweep sets and the size sets are
invented round numbers, not measurements of any person.

## Files

- `afo_shell.scad` - the parametric model
- `stl_view.scad` - shows one STL file for the PNG views
- `afo.py` - validation, preset writer, OpenSCAD finder, renders, checks, mass estimate, sweep gallery,
  report, diff, size table
- `presets/afo_presets.json` - generated Customizer parameter sets
- `presets/sweep_presets.json` - generated sweep parameter sets
- `presets/size_presets.json` - generated size table (`--size-table`)
- `tests/test_afo.py`, `tests/test_features.py`, `tests/test_round1.py`, `tests/test_round2.py` - unit tests
- `docs/` - render images from the workflow
- `.github/workflows/ci.yml` - tests, renders, mass estimate and gallery on each push

## License

MIT. See `LICENSE`.
