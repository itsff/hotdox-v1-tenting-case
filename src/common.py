"""Shared helpers for the HotDox V1 ez-case generators (FreeCAD 1.0, run with freecadcmd)."""
# SPDX-License-Identifier: MIT
import os, math, json, struct
import FreeCAD as F, Part, Import
V = F.Vector
SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
def path(*p): return os.path.join(ROOT, *p)
OUT = os.environ.get("HOTDOX_OUT", path("build"))
def out(*p):
    """Output path under build/ (or $HOTDOX_OUT). Parent folders are created."""
    f = os.path.join(OUT, *p); os.makedirs(os.path.dirname(f), exist_ok=True); return f
def box(x, y, z, a, b, c): return Part.makeBox(a, b, c, V(x, y, z))
def rounded(x, y, z, a, b, c, r):
    s = box(x, y, z, a, b, c)
    return s.makeFillet(r, [e for e in s.Edges if e.BoundBox.ZLength > c - .001])
def prism_pts(points, z, h):
    pts = [V(x, y, z) for x, y in points]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, h))
def write_stl(file, shape, tol=.025):
    vs, ts = shape.tessellate(tol)
    with open(file, "wb") as f:
        f.write(b"\0" * 80); f.write(struct.pack("<I", len(ts)))
        for i, j, k in ts:
            a, b, c = vs[i], vs[j], vs[k]
            n = (b - a).cross(c - a); n = n / n.Length if n.Length else n
            f.write(struct.pack("<12fH", n.x, n.y, n.z, a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z, 0))
    return len(ts)
def to_bed(shape):
    """Copy of shape moved so its bounding box starts at the origin."""
    s = shape.copy(); bb = s.BoundBox; s.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin)); return s
def load_step(file):
    doc = F.newDocument("s"); Import.insert(file, doc.Name)
    shapes = [o.Shape.copy() for o in doc.Objects if o.TypeId == "Part::Feature"]
    assert len(shapes) == 1, file
    return shapes[0]
def mirror_x(shape): return shape.mirror(V(), V(1, 0, 0))
def _wire(segs):
    es = []
    for s in segs:
        p, q, m = (V(s[k][0], s[k][1], 0) for k in ("p", "q", "m"))
        es.append(Part.LineSegment(p, q).toShape() if s["t"] == "L" else Part.Arc(p, m, q).toShape())
    return Part.Wire(es)
class Geo:
    """Keyboard dimensions. All board-specific numbers come from one JSON file."""
    def __init__(self, name="hotdox_v1.json"):
        d = json.load(open(path("geometry", name)))
        self.data = d; self.z = d["z_floor"]
        self.outer = _wire(d["outline"]); self.key = _wire(d["key_opening"])
        self.centers = [tuple(c) for c in d["screws"]]; self.rear = d["rear_opening"]
        self.mounts = [tuple(m) for m in d["mounts"]]
    def rear_box(self, grow=0):
        r = self.rear
        return box(r["x"], r["y"], self.z + r["z0"], r["w"], r["d"], r["h"])
    def prism(self, w, h, t, delta=0):
        a = w.copy(); a.translate(V(0, 0, self.z + h - a.BoundBox.ZMin))
        if delta: a = Part.Wire(a.makeOffset2D(delta, 2, False, False).Edges)
        return Part.Face(a).extrude(V(0, 0, t))
    def ring(self, s, level):
        return [e for e in s.Edges if abs(e.BoundBox.ZMin - self.z - level) < 1e-5 and e.BoundBox.ZLength < 1e-5]
    def shell(self, h, t, d, lo, hi):
        s = self.prism(self.outer, h, t, d)
        s = s.makeChamfer(lo, self.ring(s, h))
        return s.makeChamfer(hi, self.ring(s, h + t))
    def cylinder(self, x, y, r): return Part.makeCylinder(r, 22, V(x, y, self.z - 2))
    def place(self, shape, m, offset):
        """Move a part from its local mount frame (Z out of the wall) to mount m."""
        x, y, a = m; t = math.radians(a); n = V(math.cos(t), math.sin(t), 0)
        obj = shape.copy()
        obj.Placement = F.Placement(V(x, y, self.z + 8.5) + n * offset,
                                    F.Rotation(V(-n.y, n.x, 0), V(0, 0, 1), n, "ZXY")).multiply(obj.Placement)
        return obj