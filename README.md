# Parametric orthosis demo

[![ci](https://github.com/andrew-myers-collab/parametric-orthosis-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/parametric-orthosis-demo/actions/workflows/ci.yml)

> **Demonstration only. This is not a medical device. Do not use it for patient care, fitting or fabrication.**
> The geometry is a teaching simplification built from general public knowledge. It has no clinical validation.

## Problem

Custom ankle-foot orthoses (AFOs) are shaped from a few body measurements. This project shows, in a small
and readable form, how such a shell can be described with parameters: a parametric OpenSCAD model turns ten
numbers into a posterior-leaf style shell, and a standard-library Python script checks that each set of
numbers is in range and consistent before anything is rendered.

## Quick start (30 seconds)

```
py -3 afo.py                              # validate, write presets, render if OpenSCAD is present
py -3 -m unittest discover -s tests -v    # run the tests
```

To render by hand: `openscad -p presets/afo_presets.json -P DEMO-M -o out/DEMO-M.stl afo_shell.scad`.
You can also open `afo_shell.scad` in OpenSCAD and pick a preset in the Customizer panel.
If OpenSCAD is not on the PATH, set `OPENSCAD` to its full path.

## Sample output

Real renders from the GitHub Actions run (OpenSCAD on Linux), one for each synthetic preset:

| DEMO-S | DEMO-M | DEMO-L |
|---|---|---|
| ![DEMO-S render](docs/DEMO-S.png) | ![DEMO-M render](docs/DEMO-M.png) | ![DEMO-L render](docs/DEMO-L.png) |

Real output of `python afo.py` from the same run:

```
Demo AFO shell generator. DEMONSTRATION ONLY - not a medical device, not for patient use.
Wrote presets/afo_presets.json (3 synthetic presets, all valid)
  DEMO-S: calf width 75.6 mm, ankle z 51 mm, expected envelope 82 x 183 x 203 mm
  DEMO-M: calf width 116.8 mm, ankle z 72 mm, expected envelope 124 x 263 x 324 mm
  DEMO-L: calf width 140.9 mm, ankle z 87 mm, expected envelope 150 x 318 x 394 mm
Rendering with /usr/bin/openscad
  DEMO-S: 1502 triangles, checks OK
  DEMO-M: 1550 triangles, checks OK
  DEMO-L: 1642 triangles, checks OK
```

The script writes `out/<preset>.stl` and `out/<preset>.png`, then checks that each STL has triangles and a
bounding box within 1.5 mm of the expected envelope, and that each PNG is a real PNG file. Without OpenSCAD
the script validates the parameters, writes the presets, and says that nothing was rendered.

## Parameters (mm)

| Name | Range | Meaning |
|---|---|---|
| foot_length | 120-320 | heel to toe |
| forefoot_width | 50-120 | width across the forefoot |
| heel_width | 40-90 | width of the heel |
| ankle_width | 40-100 | width at the ankle |
| calf_circumference | 150-450 | girth at the shell top |
| shell_height | 120-450 | floor to shell top |
| wall_thickness | 2-6 | shell wall |
| trimline_height | 10-60 | height of the foot side walls and the anterior cut |
| strap_slot_count | 0-4 | number of strap slot pairs on the leg flanges |
| strap_slot_width | 15-50 | strap width (vertical slot length) |

Cross checks: heel not wider than forefoot, calf wider than ankle + 10, trimline below the ankle, shell
taller than ankle + 50, wall not more than a quarter of the heel width, strap slots fit and do not overlap.

## Design notes

- The leg is two chained hulls of thin elliptical disks: heel, ankle, calf. Chained hulls keep the waist
  at the ankle; one hull would fill it in.
- The calf width comes from the circumference with Ramanujan's ellipse perimeter, at a fixed
  depth/width ratio of 0.85.
- Hidden ratios (ankle height = 0.3 x foot length, heel depth = 1.1 x heel width, and so on) are
  round numbers chosen for the demo, not anthropometric data.
- The shell is outer body minus inner body, then an anterior cut above the trimline. That leaves a
  posterior leaf, a heel cup and a foot plate with low side walls.
- The presets file uses the OpenSCAD Customizer JSON format, so one file serves both the GUI and the CLI.
- The tests keep the Python ranges, defaults and derived formulas in step with the `.scad` file.

## Limits

- Not a medical device. No clinical, mechanical or material validation of any kind.
- Shapes are ellipses, not scanned anatomy. No ankle angle, no flare, no edge rounding, no medial/lateral
  difference.
- The model is compiled and rendered only in the GitHub Actions workflow, with the OpenSCAD version that
  Ubuntu packages. Other OpenSCAD versions are not tested.

## Data

All data is synthetic. The three presets (DEMO-S, DEMO-M, DEMO-L) are invented round numbers, not
measurements of any person.

## Files

- `afo_shell.scad` - the parametric model
- `afo.py` - validation, preset writer, OpenSCAD finder, render and output checks
- `presets/afo_presets.json` - generated Customizer parameter sets
- `tests/test_afo.py` - unit tests
- `docs/` - render images from the workflow
- `.github/workflows/ci.yml` - tests and renders on each push

## License

MIT. See `LICENSE`.
