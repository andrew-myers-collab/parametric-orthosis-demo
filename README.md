# Parametric orthosis demo

[![ci](https://github.com/andrew-myers-collab/parametric-orthosis-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/parametric-orthosis-demo/actions/workflows/ci.yml)

> **Demonstration only. This is not a medical device. Do not use it for patient care, fitting or fabrication.**
> The geometry is a teaching simplification built from general public knowledge. It has no clinical validation.

## Problem

Custom ankle-foot orthoses (AFOs) are shaped from a few body measurements. This project shows, in a small
and readable form, how such a shell can be described with parameters: a parametric OpenSCAD model turns
sixteen numbers and two choices into a posterior-leaf style shell, and a standard-library Python script
checks that each set is in range and consistent before anything is rendered. The script also renders four
standard views, estimates the part mass from the STL, and builds a parameter sweep gallery.

## Quick start (30 seconds)

```
py -3 afo.py                              # validate, write presets, render if OpenSCAD is present
py -3 afo.py --sweep                      # same, plus the parameter sweep gallery
py -3 afo.py --mass out/DEMO-M.stl --material PETG   # volume and mass of a rendered STL
py -3 -m unittest discover -s tests -v    # run the tests
```

On Linux and macOS, use `python3` in place of `py -3`.
To render by hand: `openscad -p presets/afo_presets.json -P DEMO-M -o out/DEMO-M.stl afo_shell.scad`.
You can also open `afo_shell.scad` in OpenSCAD and pick a preset in the Customizer panel.
If OpenSCAD is not on the PATH, set `OPENSCAD` to its full path.

## Sample output

**Renders: pending CI.** The model changed in this feature round (ankle angle, mirror, flare, rounded
corners, vents, foot plate option). New images come from the next GitHub Actions run, in the `renders`
artifact. Until they are copied into `docs/`, each cell below is a placeholder.

| Preset | front | side (lateral) | back | iso |
|---|---|---|---|---|
| DEMO-S (left, 3/4 plate) | pending CI | pending CI | pending CI | pending CI |
| DEMO-M (right, full plate) | pending CI | pending CI | pending CI | pending CI |
| DEMO-L (right, 5 deg dorsiflexion) | pending CI | pending CI | pending CI | pending CI |

The images below are real renders of the **previous** model version (before this feature round). They do
not show the new features.

| DEMO-S | DEMO-M | DEMO-L |
|---|---|---|
| ![DEMO-S render, previous version](docs/DEMO-S.png) | ![DEMO-M render, previous version](docs/DEMO-M.png) | ![DEMO-L render, previous version](docs/DEMO-L.png) |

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

With OpenSCAD, the script continues as below. The format is real; the numbers are **pending CI**:

```
Rendering with /usr/bin/openscad
  DEMO-S: <n> triangles, checks OK
    volume <v> cm3, mass <m> g (PP, 0.90 g/cm3)
  ...
  SWEEP-side-left: <n> triangles, checks OK
    volume <v> cm3, mass <m> g (PP, 0.90 g/cm3)
Wrote out/sweep/gallery.html (9 images)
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

Cross checks: heel not wider than forefoot, calf wider than ankle + 10, trimline below the ankle, shell
taller than ankle + 50, wall not more than a quarter of the heel width, strap slots fit and do not overlap,
edge radius fits below the ankle, the leaning leg stays 10 mm behind the plate end, a three-quarter plate
still holds the heel, vent rows fit and do not overlap, and the vent pattern stays in the middle 60 % of
the leaf width.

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
through `stl_view.scad`, so the model is rendered only once per preset.

### Volume and mass estimate
The script sums signed tetrahedra over the STL triangles to get the volume, then multiplies by a density.
`--material` picks PP (0.90), PA12 (1.01), PLA (1.24) or PETG (1.27 g/cm3), typical handbook values;
`--density` sets any other value. `--mass FILE.stl` works on any closed STL. Results: **pending CI**.

### Parameter sweep gallery
`--sweep` writes `presets/sweep_presets.json` (DEMO-M plus eight sets that each change one value:
ankle angle -10/+10, rim flare 0/8, vent rows 0/4, three-quarter plate, left side), renders an iso view of
each, and writes `out/sweep/gallery.html` with the images and masses. Gallery: **pending CI**.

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
- Only the trimline corners and the slot ends are rounded. The rim and the cut edges stay sharp.
- The mass estimate is volume x density only. It ignores print infill, wall settings and tolerances.
- The model is compiled and rendered only in the GitHub Actions workflow, with the OpenSCAD version that
  Ubuntu packages (2021.01). Other OpenSCAD versions are not tested. The new geometry and the camera view
  directions are not yet confirmed by a real render: **pending CI**.

## Data

All data is synthetic. The three presets (DEMO-S, DEMO-M, DEMO-L) and the sweep sets are invented round
numbers, not measurements of any person.

## Files

- `afo_shell.scad` - the parametric model
- `stl_view.scad` - shows one STL file for the PNG views
- `afo.py` - validation, preset writer, OpenSCAD finder, renders, checks, mass estimate, sweep gallery
- `presets/afo_presets.json` - generated Customizer parameter sets
- `presets/sweep_presets.json` - generated sweep parameter sets
- `tests/test_afo.py`, `tests/test_features.py` - unit tests
- `docs/` - render images from the workflow
- `.github/workflows/ci.yml` - tests, renders, mass estimate and gallery on each push

## License

MIT. See `LICENSE`.
