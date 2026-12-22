"""Printed tenting joint: leg, toothed insert, wedge key, T-pin, washer. No board data needed.
Run: freecadcmd src/make_joint.py   (expects PASS JOINT)"""
# SPDX-License-Identifier: MIT
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
N = 24                       # teeth: 15 degree steps
pitch = 2 * math.pi / N
def star(g, z, h):
    """24 flat-topped teeth. g > 0 offsets the outline outward (clearance for the socket)."""
    pts = []
    for i in range(N):
        for radius, theta in [(6.65, -.038), (6.65, .038), (5.55, pitch / 2 - .048), (5.55, pitch / 2 + .048)]:
            a = i * pitch + theta; pts.append(V(radius * math.cos(a), radius * math.sin(a), z))
    if g:
        def shift(u, v, t):
            a = (v - u).cross(V(0, 0, 1)); b = (t - v).cross(V(0, 0, 1)); a.normalize(); b.normalize()
            return v + (a + b) * (g / (1 + a.dot(b)))
        pts = [shift(pts[j - 1], v, pts[(j + 1) % len(pts)]) for j, v in enumerate(pts)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, h))
def bore(): return box(-3.1, -3.1, -1, 6.2, 6.2, 12)
def seat(g, z, h):
    return Part.makeCylinder(7.85 + g, h, V(0, 0, z)).common(box(-10, -6.98 - g, z - 1, 20, 13.96 + 2 * g, h + 2))
insert = seat(0, 0, 2.2).fuse(star(0, 2.2, 3.6)).cut(bore()).removeSplitter()
leg = Part.makeCylinder(8.35, 5).fuse(prism_pts([(0, -5.5), (42, -3.55), (42, 3.55), (0, 5.5)], 0, 5)) \
    .fuse(Part.makeCylinder(5, 5, V(42, 0, 0))).removeSplitter()
leg = leg.makeFillet(3.2, [e for e in leg.Edges if e.BoundBox.ZLength > 4.9 and abs(e.CenterOfMass.y) > 2])
leg = leg.makeFillet(.72, [e for e in leg.Edges if e.BoundBox.ZMin > 4.99])
leg = leg.cut(star(.19, -1, 7)).removeSplitter()
leg = leg.cut(rounded(11, -1.55, 4.45, 26, 3.1, 1.5, 1.54))          # shallow grip groove
key = prism_pts([(-9.8, 0), (13.7, 0), (13.7, 2.315), (-6.8, 3.34), (-6.8, 5.2), (-9.8, 5.2)], 0, 2.8)
key = key.makeFillet(.85, [e for e in key.Edges if e.BoundBox.ZLength > 2.79 and (e.CenterOfMass.x < -9 or e.CenterOfMass.y > 5)])
pin = rounded(-2.8, -6.15, 0, 2.8, 12.3, 5.6, 1.15).fuse(box(-.5, -2.8, 0, 17.45, 5.6, 5.6)).removeSplitter()
pin = pin.makeFillet(.55, [e for e in pin.Edges if abs(e.CenterOfMass.x) < .001 and abs(abs(e.CenterOfMass.y) - 2.8) < .001 and e.BoundBox.ZLength > 5])
pin = pin.cut(rounded(10.95, -1.7, -1, 3.6, 3.4, 8, .24)).removeSplitter()   # wedge slot
washer = Part.makeCylinder(8, 1.8).cut(box(-3.15, -3.15, -1, 6.3, 6.3, 4))
parts = {"leg": leg, "insert": insert, "key": key, "pin": pin, "washer": washer}
for name, s in parts.items():
    assert s.isValid() and len(s.Solids) == 1, name
    s.exportStep(out("cad", "joint", name + ".step")); write_stl(out("print", "legs", name + ".stl"), s, .025)
# --- check: re-import, assemble, test all 24 positions and a half step ---------------------------
L, I, K, P, W = (load_step(out("cad", "joint", n + ".step")) for n in ("leg", "insert", "key", "pin", "washer"))
P.rotate(V(), V(0, 1, 0), -90); P.translate(V(2.8, 0, 5.25)); W.translate(V(0, 0, 15)); L.translate(V(0, 0, 10))
I.translate(V(0, 0, 7.8)); K.rotate(V(), V(1, 0, 0), 90); K.translate(V(-2.8, 1.4, 16.8))
fixed = [P, W, I, K]
for i, a in enumerate(fixed):
    for b in fixed[:i]: assert abs(a.common(b).Volume) < 1e-4, ("fixed parts clash", i)
for step in range(N):
    for b in fixed: assert abs(L.common(b).Volume) < 1e-4, ("leg clash", step)
    L.rotate(V(), V(0, 0, 1), 15)
L.rotate(V(), V(0, 0, 1), 7.5)
assert L.common(I).Volume > 1, "half step must interfere"
print("PASS JOINT", flush=True)