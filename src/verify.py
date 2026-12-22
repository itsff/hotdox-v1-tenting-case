"""Checks the SHIPPED cad/ files for both hands. Run: freecadcmd src/verify.py  (expects PASS ALL)
Checks: valid solids, 17 mm stack, screw holes, cable opening, hardware clashes, all 24 leg positions."""
# SPDX-License-Identifier: MIT
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
G = Geo(); z = G.z
OFFSET = 1.0
def clash(a, b, label):
    v = abs(a.common(b).Volume)
    if v > 1e-4: raise SystemExit("CLASH %s %.4f mm3" % (label, v))
joint = {n: load_step(path("cad", "joint", n + ".step")) for n in ("leg", "insert", "key", "pin", "washer")}
for hand in ("right", "left"):
    left = hand == "left"
    tray = load_step(path("cad", hand + "-hand", "tray.step")); bezel = load_step(path("cad", hand + "-hand", "bezel.step"))
    canon = (lambda s: mirror_x(s)) if left else (lambda s: s)
    mounts = [(-x, y, 180 - a) for x, y, a in G.mounts] if left else list(G.mounts)
    # 1. solids, stack, screw holes, cable opening
    for n, s in (("tray", tray), ("bezel", bezel)):
        assert s.isValid() and len(s.Solids) == 1, (hand, n, "invalid")
    clash(tray, bezel, (hand, "tray/bezel"))
    assert abs(bezel.BoundBox.ZMax - tray.BoundBox.ZMin - 17) < 1e-3, "stack is not 17 mm"
    for x, y in G.centers:
        for s in (tray, bezel): clash(canon(s), G.cylinder(x, y, 2.24), (hand, "screw hole"))
    clash(canon(tray), box(-114, 190.5, z + 1.51, 39.5, 15, 7.98), (hand, "cable opening"))
    # 2. hardware at all three mounts
    I, K, P, W_, L = (joint[n].copy() for n in ("insert", "key", "pin", "washer", "leg"))
    P.rotate(V(), V(0, 1, 0), -90); P.translate(V(2.8, 0, 5.25)); W_.translate(V(0, 0, 15)); L.translate(V(0, 0, 10))
    I.translate(V(0, 0, 7.8)); K.rotate(V(), V(1, 0, 0), 90); K.translate(V(-2.8, 1.4, 16.8))
    if left: K.rotate(V(), V(0, 0, 1), 180)
    key_sweep = box(-11 if left else -39, -1.45, 16.8, 50, 2.9, 5.3)
    hw = [("pin", P), ("insert", I), ("washer", W_), ("key", K), ("key sweep", key_sweep),
          ("pin head sweep", box(-2.81, -6.16, -21, 5.62, 12.32, 26.25)), ("pin shaft sweep", box(-2.81, -2.81, -19, 5.62, 5.62, 41.2))]
    assembly = [tray, bezel]
    for i, m in enumerate(mounts):
        for label, part in hw:
            ob = G.place(part, m, OFFSET); clash(tray, ob, (hand, i, label, "tray"))
            if "pin" not in label or label == "pin":
                if "sweep" not in label or label == "key sweep": clash(bezel, ob, (hand, i, label, "bezel"))
            if label == "pin":
                gap = ob.distToShape(bezel)[0]; assert gap > .3, ("pin to bezel gap", gap)
                pushed = P.copy(); pushed.translate(V(0, 0, -.65))
                assert G.place(pushed, m, OFFSET).common(bezel).Volume > .1, "bezel does not retain the pin"
            if "sweep" not in label: assembly.append(ob)
        blocked = []
        for angle in range(0, 360, 15):      # all 24 tooth positions; 0 = stowed, 90 = straight down, 105-150 = foot toward the typist
            a = L.copy(); a.rotate(V(), V(0, 0, 1), -angle if left else 180 + angle); ob = G.place(a, m, OFFSET)
            if abs(tray.common(ob).Volume) + abs(bezel.common(ob).Volume) > 1e-4: blocked.append(angle)
            if angle == 0: assembly.append(ob)
        # only the rear-wall mount has blocked positions: the leg would point into the shell at 165-195
        assert blocked == ([165, 180, 195] if i == 1 else []), (hand, i, "blocked leg positions", blocked)
        print(hand, "mount", i, "OK", flush=True)
    Part.makeCompound(assembly).exportStep(out("cad", hand + "-hand", "assembly-stowed.step"))
print("PASS ALL", flush=True)