# Rebuild and render

## Rebuild the CAD and STL files

You need FreeCAD 1.0 with `freecadcmd` on your PATH, and Python 3.

```sh
./build.sh
```

The script does five things:

1. `src/make_joint.py` builds the five leg parts.
2. `src/make_shell.py` builds the tray and bezel for both hands, from `geometry/hotdox_v1.json`.
3. `src/make_tests.py` cuts the small calibration pieces out of the new right-hand shells and checks that the leg hardware fits them.
4. `tools/compare_stl.py` compares the new STL files in `build/print/` with `print/`, and in `build/test-prints/` with `test-prints/`. It compares triangle count, volume and bounding box. The bytes can differ in the last float bits, so it does not compare bytes.
5. `src/verify.py` checks the files in `cad/` (expects `PASS ALL`).

To use new files, copy `build/cad/` over `cad/`, `build/print/` over `print/` and `build/test-prints/` over `test-prints/`.

## Change the board data

All board numbers are in `geometry/hotdox_v1.json`, in mm, rounded to 0.01 mm, for the right hand. The left hand is the X mirror. `z_floor` is only a height datum in the CAD frame. It does not change the printed parts. The plate sits between the tray posts and the bezel lip with no clearance, so keep the 9.5 mm tray height and the 7.5 mm bezel height unchanged. Change the file and run `./build.sh`. Check the new shell against your board before you print.

## Make the images

You need POV-Ray, Python 3, NumPy and Pillow.

```sh
freecadcmd src/render_meshes.py     # exports meshes to build/render/ (expects MESHES READY)
POVRAY=/path/to/povray python3 src/render.py all
```

`python3 src/render.py hero` renders only the keyboard image, and `python3 src/render.py tests` renders the test pieces (run `src/make_tests.py` first). The leg angles for that image are set in `hero()` in `src/render.py`. The images go to `images/`.
