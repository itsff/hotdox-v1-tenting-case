"""Tray and bezel for both hands, built from geometry/hotdox_v1.json.
Run: freecadcmd src/make_shell.py   (expects SHELLS BUILT)
Right hand = thumb cluster on the left. The left hand is the X mirror."""
# SPDX-License-Identifier: MIT
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
G = Geo(); z = G.z
OFFSET_TRAY, OFFSET_BEZEL = 1.0, 9.2   # mount block / pin pocket distance from the nominal wall (mm)
# ---- tray: floor 1.5 mm, 9.5 mm high, nine screw posts, cable opening, three printed-joint mounts
tray = G.shell(0, 9.5, 3, 2.1, .45).cut(G.prism(G.outer, 1.5, 12, .5))
tray = tray.cut(G.rear_box())
for x, y in G.centers: tray = tray.fuse(Part.makeCylinder(3.9, 9, V(x, y, z + .5)))
body = rounded(-10.5, -8.5, 1.6, 21, 17, 8.4, 2.6).fuse(box(-10.5, -8.5, -.18, 21, 9.5, 3.5))
body = body.cut(box(-12, 1, -1, 24, 9, 4.75)).removeSplitter()
def seat(g, zz, h): return Part.makeCylinder(7.85 + g, h, V(0, 0, zz)).common(box(-10, -6.98 - g, zz - 1, 20, 13.96 + 2 * g, h + 2))
cuts = (box(-3.12, -6.5, -2, 6.24, 13, 7.25),     # T-pin head pocket
        box(-3.12, -3.55, 5.2, 6.24, 7.1, .78),   # relief under the pin head
        box(-3.1, -3.1, 5, 6.2, 6.2, 8),          # square pin bore
        box(-5.9, -3.3, -1, 11.8, 5, 3.6),        # insertion slot for the head
        seat(.22, 7.8, 4))                        # keyed seat for the toothed insert
for m in G.mounts:
    tray = tray.fuse(G.place(body, m, OFFSET_TRAY)).cut([G.place(c, m, OFFSET_TRAY) for c in cuts]).removeSplitter()
tray = tray.cut([G.cylinder(x, y, 2.3) for x, y in G.centers]).removeSplitter()
# ---- bezel: 7.5 mm high, key opening, pin pockets in the shoulder
bezel = G.shell(9.5, 7.5, 4.35, 1.8, 3.5).cut(G.prism(G.outer, 8.5, 2.5, .5)).cut(G.prism(G.key, 10, 10))
v = [V(u, -10, w) for u, w in [(-5, -6.1), (5, -6.1), (9, -2.1), (9, 0), (-9, 0), (-9, -2.1)]]
pocket = Part.Face(Part.makePolygon(v + [v[0]])).extrude(V(0, 20, 0))
for m in G.mounts: bezel = bezel.cut(G.place(pocket, m, OFFSET_BEZEL))
bezel = bezel.cut([G.cylinder(x, y, 2.3) for x, y in G.centers]).removeSplitter()
for name, s in (("tray", tray), ("bezel", bezel)):
    assert s.isValid() and len(s.Solids) == 1, name
for hand in ("right", "left"):
    t, b = (tray, bezel) if hand == "right" else (mirror_x(tray), mirror_x(bezel))
    folder = hand + "-hand"
    t.exportStep(out("cad", folder, "tray.step")); b.exportStep(out("cad", folder, "bezel.step"))
    write_stl(out("print", folder, "tray.stl"), to_bed(t), .025)             # printed floor down
    flipped = b.copy(); flipped.rotate(V(), V(1, 0, 0), 180)                  # printed top face down
    write_stl(out("print", folder, "bezel.stl"), to_bed(flipped), .035)
    print(hand, t.BoundBox, flush=True)
print("SHELLS BUILT", flush=True)