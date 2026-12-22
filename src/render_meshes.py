"""Export meshes for the render scripts. Run: freecadcmd src/render_meshes.py  (expects MESHES READY)"""
# SPDX-License-Identifier: MIT
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
G = Geo(); z = G.z; OFFSET = 1.0
joint = {n: load_step(path("cad", "joint", n + ".step")) for n in ("leg", "insert", "key", "pin", "washer")}
def local_parts(left):
    I, K, P, W_, L = (joint[n].copy() for n in ("insert", "key", "pin", "washer", "leg"))
    P.rotate(V(), V(0, 1, 0), -90); P.translate(V(2.8, 0, 5.25)); W_.translate(V(0, 0, 15)); L.translate(V(0, 0, 10))
    I.translate(V(0, 0, 7.8)); K.rotate(V(), V(1, 0, 0), 90); K.translate(V(-2.8, 1.4, 16.8))
    if left: K.rotate(V(), V(0, 0, 1), 180)
    L.rotate(V(), V(0, 0, 1), 0 if left else 180)         # folded position
    return {"insert": I, "pin": P, "washer": W_, "key": K, "leg": L}
def placement(m):
    x, y, a = m; t = math.radians(a); n = V(math.cos(t), math.sin(t), 0)
    return F.Placement(V(x, y, z + 8.5) + n * OFFSET, F.Rotation(V(-n.y, n.x, 0), V(0, 0, 1), n, "ZXY")), n
meta = {}
for hand in ("right", "left"):
    left = hand == "left"
    mounts = [(-x, y, 180 - a) for x, y, a in G.mounts] if left else list(G.mounts)
    tray = load_step(path("cad", hand + "-hand", "tray.step")); bezel = load_step(path("cad", hand + "-hand", "bezel.step"))
    write_stl(out("render", hand, "tray.stl"), tray, .05); write_stl(out("render", hand, "bezel.stl"), bezel, .05)
    # flat placeholder for the switch plate (the real plate has switch cutouts; PCB and switches are not modelled)
    plate = G.prism(G.outer, 9.5, 1.5, -.6)
    write_stl(out("render", hand, "plate.stl"), mirror_x(plate) if left else plate, .05)
    meta[hand] = []
    for i, m in enumerate(mounts):
        pl, n = placement(m)
        for name, part in local_parts(left).items():
            write_stl(out("render", hand, "m%d_%s.stl" % (i, name)), G.place(part, m, OFFSET), .03)
        meta[hand].append({"origin": [pl.Base.x, pl.Base.y, pl.Base.z], "axis": [n.x, n.y, n.z], "sign": -1 if left else 1})
    # test of the sign convention: leg turned 90 degrees in CAD, compared with numpy later
    pl, n = placement(mounts[1]); a = local_parts(left)["leg"]; a.rotate(V(), V(0, 0, 1), -90 if left else 90)
    write_stl(out("render", hand, "check_leg90.stl"), G.place(a, mounts[1], OFFSET), .03)
json.dump(meta, open(out("render", "meta.json"), "w"), indent=1)
# local close-up of the right-hand outer mount (mount 0): Z out of the wall, Y up
m = G.mounts[0]; pl, n = placement(m); inv = pl.inverse()
def to_local(s):
    s = s.copy(); s.Placement = inv.multiply(s.Placement); return s
tray = load_step(path("cad", "right-hand", "tray.step")); bezel = load_step(path("cad", "right-hand", "bezel.step"))
region = box(-20, -12, -16, 40, 24, 28)
secs = {"tray": to_local(tray).common(region), "bezel": to_local(bezel).common(region)}
parts = local_parts(False)
for k, s in list(secs.items()) + list(parts.items()): assert s.isValid(), k
cut_away = box(-100, -100, -100, 100, 200, 200)              # removes x < 0 for the section view
stub = Part.makeCylinder(12.5, 6, V(0, 0, 9.5))               # hub and the start of the arm
for k, s in list(secs.items()) + list(parts.items()):
    write_stl(out("render", "local", k + ".stl"), s, .03)
    t = s.common(stub) if k == "leg" else s
    write_stl(out("render", "local", k + "_section.stl"), t.cut(cut_away), .03)
for angle in (30, 45, 60, 90):
    a = parts["leg"].copy(); a.rotate(V(), V(0, 0, 1), angle); write_stl(out("render", "local", "leg_%d.stl" % angle), a, .03)
print("MESHES READY", flush=True)