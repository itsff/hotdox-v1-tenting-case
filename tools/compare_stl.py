"""Compare two STL trees by geometry (triangle count, volume, bounding box). Usage: python3 tools/compare_stl.py build/print print
Bytes can differ in the last float bits between FreeCAD runs, so a byte diff is not a useful check."""
# SPDX-License-Identifier: MIT
import sys, os, struct
import numpy as np
def load(f):
    b = open(f, "rb").read(); n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(float)
def facts(t):
    vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    v = t.reshape(-1, 3); return len(t), vol, v.min(0), v.max(0)
a_dir, b_dir = sys.argv[1:3]; bad = 0
for root, _, files in sorted(os.walk(a_dir)):
    for name in sorted(files):
        if not name.endswith(".stl"): continue
        fa = os.path.join(root, name); fb = os.path.join(b_dir, os.path.relpath(fa, a_dir))
        if not os.path.exists(fb): print("MISSING", fb); bad += 1; continue
        (na, va, lo_a, hi_a), (nb, vb, lo_b, hi_b) = facts(load(fa)), facts(load(fb))
        ok = na == nb and abs(va - vb) < .01 and np.allclose(lo_a, lo_b, atol=1e-3) and np.allclose(hi_a, hi_b, atol=1e-3)
        print("%-4s %-28s triangles %6d  volume %10.2f mm3" % ("ok" if ok else "DIFF", os.path.relpath(fa, a_dir), na, va)); bad += not ok
sys.exit(1 if bad else 0)
