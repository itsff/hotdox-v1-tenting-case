"""Small calibration prints cut from the finished right-hand shells.
Run: freecadcmd src/make_tests.py   (expects TESTS BUILT; run make_joint.py and make_shell.py first)
The left hand is the exact X mirror, so these cover both hands."""
# SPDX-License-Identifier: MIT
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
G = Geo(); z = G.z
OFFSET = 1.0
tray = load_step(out("cad", "right-hand", "tray.step")); bezel = load_step(out("cad", "right-hand", "bezel.step"))
joint = {n: load_step(out("cad", "joint", n + ".step")) for n in ("leg", "insert", "key", "pin", "washer")}
def bed_tray(s): return to_bed(s)                                    # printed floor down, as the full tray
def bed_bezel(s): f = s.copy(); f.rotate(V(), V(1, 0, 0), 180); return to_bed(f)   # printed top face down, as the full bezel
def spin(s, m):
    """Turn a cut-out so that the wall of mount m runs along X (outside toward +Y). Easier to place on a bed."""
    s = s.copy(); s.rotate(V(m[0], m[1], 0), V(0, 0, 1), 90 - m[2]); return s
def one_piece(s, name):
    assert s.isValid() and len(s.Solids) == 1, (name, "not one valid solid", len(s.Solids))
    return s
tests = {}
# 1. Leg mount: 36 mm of straight wall around mount 0, from 8 mm inside the wall to 14 mm outside it. Print with one set of print/legs/.
m = G.mounts[0]
region = G.place(box(-18, -9, -8, 36, 18, 22), m, 0)
jt, jb = (one_piece(spin(s.common(region), m), n) for s, n in ((tray, "joint tray"), (bezel, "joint bezel")))
tests["joint-test-tray"] = bed_tray(jt); tests["joint-test-bezel"] = bed_bezel(jb)
# 2. Cable opening, cut through the rear wall
rb = G.rear
cable = tray.common(box(rb["x"] - 8, rb["y"] - 18, z - 1, rb["w"] + 16, 30, 12))
tests_raw = {"cable": one_piece(cable, "cable opening")}
tests["cable-opening-test"] = bed_tray(tests_raw["cable"])
# 3. One screw post in the tray and its hole in the bezel
sx, sy = G.centers[0]
sbox = box(sx - 12, sy - 12, z - 1, 24, 24, 20)
tests_raw["screw tray"] = one_piece(tray.common(sbox), "screw tray"); tests_raw["screw bezel"] = one_piece(bezel.common(sbox), "screw bezel")
tests["screw-post-test-tray"] = bed_tray(tests_raw["screw tray"])
tests["screw-post-test-bezel"] = bed_bezel(tests_raw["screw bezel"])
# ---- checks: the leg hardware must sit in the cut-outs the way it sits in the full shells
I, K, P, W_, L = (joint[n].copy() for n in ("insert", "key", "pin", "washer", "leg"))
P.rotate(V(), V(0, 1, 0), -90); P.translate(V(2.8, 0, 5.25)); W_.translate(V(0, 0, 15)); L.translate(V(0, 0, 10))
I.translate(V(0, 0, 7.8)); K.rotate(V(), V(1, 0, 0), 90); K.translate(V(-2.8, 1.4, 16.8))
ts, bs = tray.common(region), bezel.common(region)
for label, part in (("pin", P), ("insert", I), ("washer", W_), ("key", K), ("leg", L)):
    ob = G.place(part, m, OFFSET)
    for sec, nm in ((ts, "tray"), (bs, "bezel")):
        v = abs(sec.common(ob).Volume); assert v < 1e-4, ("CLASH", label, nm, v)
gap = G.place(P, m, OFFSET).distToShape(bs)[0]; assert gap > .3, ("pin to bezel gap", gap)
pushed = P.copy(); pushed.translate(V(0, 0, -.65))
assert G.place(pushed, m, OFFSET).common(bs).Volume > .1, "bezel section does not retain the pin"
print("joint section: pin to bezel gap %.3f mm, pin retained, no clashes" % gap, flush=True)
# the openings are really open, and the walls and the screw post are really there
def cut_by(s, c): return abs(s.common(c).Volume)
assert cut_by(tests_raw["cable"], box(-114, 190.5, z + 1.51, 39.5, 15, 7.98)) < 1e-4 and tests_raw["cable"].Volume > 2000, "cable section"   # same opening box as verify.py
for nm in ("screw tray", "screw bezel"): assert cut_by(tests_raw[nm], G.cylinder(sx, sy, 2.24)) < 1e-4, (nm, "screw hole is blocked")
assert cut_by(tests_raw["screw tray"], G.cylinder(sx, sy, 3.5)) > 100, "screw post is missing"
print("cable opening is open, screw hole is clear, screw post is present", flush=True)
for name, s in tests.items():
    bb = s.BoundBox; assert abs(bb.ZMin) < 1e-6, name
    n = write_stl(out("test-prints", name + ".stl"), s, .025)
    print("%-24s %6.1f x %5.1f x %4.1f mm  %6d triangles  volume %8.1f mm3" % (name, bb.XLength, bb.YLength, bb.ZLength, n, s.Volume), flush=True)
print("TESTS BUILT", flush=True)
