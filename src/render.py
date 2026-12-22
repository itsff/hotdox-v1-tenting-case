"""Render the release geometry with POV-Ray. Plain python3 + numpy + Pillow (no FreeCAD).
Needs meshes from  freecadcmd src/render_meshes.py  and a povray binary (env POVRAY, default: povray).
Run: python3 src/render.py [hero|exploded|assembled|section|tests|all]"""
# SPDX-License-Identifier: MIT
import os, sys, json, math, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.environ.get("HOTDOX_OUT", os.path.join(ROOT, "build"))
MESH = os.path.join(BUILD, "render")
POVRAY = os.environ.get("POVRAY", "povray")
OUTDIR = os.environ.get("RENDER_OUT", os.path.join(ROOT, "images"))
COLORS = {"tray": "#3b4c5d", "bezel": "#ebe8df", "leg": "#12a594", "insert": "#ffab3d", "pin": "#8a6fd6",
          "washer": "#b5d86a", "key": "#ef6b4d", "plate": "#262d34"}
def hexrgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
def load_stl(p):
    a = np.frombuffer(open(p, "rb").read()[84:], dtype="u1").reshape(-1, 50)[:, 12:48].copy().view("<f4").reshape(-1, 3, 3)
    return a.astype(float)
def cad_to_pov(a): return a[..., [0, 2, 1]]                        # Z-up CAD -> POV (reflection keeps the look)
def local_to_pov(a): return a * np.array([1, 1, -1.0])           # Y-up local frame, Z out of wall
def rodrigues(pts, origin, axis, deg):
    k = np.array(axis, float); k /= np.linalg.norm(k); t = math.radians(deg); p = pts - origin
    return origin + p * math.cos(t) + np.cross(k, p) * math.sin(t) + np.outer(p @ k, k) * (1 - math.cos(t))
def roll_y(pts, pivot_x, pivot_z, deg):
    """Rotate about a line parallel to Y (CAD frame)."""
    t = math.radians(deg); x = pts[..., 0] - pivot_x; z = pts[..., 2] - pivot_z
    q = pts.copy(); q[..., 0] = pivot_x + x * math.cos(t) + z * math.sin(t); q[..., 2] = pivot_z - x * math.sin(t) + z * math.cos(t); return q
class Scene:
    def __init__(self): self.items = []; self.markers = []
    def add(self, tris, color, hatch=None): self.items.append((tris, color, hatch))
    def pov(self, cam, ground_y, markers_only=False, extra=""):
        o = ["#version 3.7;", "global_settings { assumed_gamma 1.0 max_trace_level 4 }"]
        bg = "color srgb <.87,.90,.93>" if not markers_only else "color srgb <0,0,0>"
        o.append("background { %s }" % bg)
        o.append(cam)
        if not markers_only:
            o.append("light_source { <-380,620,-420> color rgb .95 area_light <180,0,0>,<0,0,180>,5,5 adaptive 1 jitter }")
            o.append("light_source { <520,300,-200> color rgb <.35,.42,.52> shadowless }")
            o.append("light_source { <0,500,500> color rgb <.25,.27,.30> shadowless }")
            o.append("plane { y,%f pigment { color srgb <.78,.82,.86> } finish { ambient .36 diffuse .58 reflection .025 } }" % ground_y)
            for tris, color, hatch in self.items:
                v, ix = np.unique(np.round(tris.reshape(-1, 3), 5), axis=0, return_inverse=True); ix = np.asarray(ix).reshape(-1, 3)
                r, g, b = hexrgb(color)
                if hatch:       # engineering hatch on cut faces: 45 degree stripes, self-lit so they read clearly
                    r2, g2, b2 = hexrgb(hatch)
                    tex = "texture { pigment { gradient y color_map { [0 color srgb <%.3f,%.3f,%.3f>] [.5 color srgb <%.3f,%.3f,%.3f>] [.5 color srgb <%.3f,%.3f,%.3f>] [1 color srgb <%.3f,%.3f,%.3f>] } scale 2.2 rotate x*45 } finish { ambient .85 diffuse .2 } }" % (r, g, b, r, g, b, r2, g2, b2, r2, g2, b2)
                else: tex = "texture { pigment { color srgb <%.3f,%.3f,%.3f> } finish { ambient .26 diffuse .72 specular .22 roughness .035 } }" % (r, g, b)
                o.append("mesh2 { vertex_vectors { %d, %s } face_indices { %d, %s } %s }" % (
                    len(v), ",".join("<%.5f,%.5f,%.5f>" % tuple(p) for p in v), len(ix), ",".join("<%d,%d,%d>" % tuple(i) for i in ix), tex))
        else:
            for k, (p, rad) in enumerate(self.markers):
                o.append("sphere { <%.4f,%.4f,%.4f>, %.3f pigment { color srgb <%f,0,0> } finish { ambient 1 diffuse 0 } no_shadow }" % (p[0], p[1], p[2], rad, (k + 1) / 255))
        o.append(extra)
        return "\n".join(o)
def run_pov(text, png, w, h, aa=.2):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "s.pov"); open(f, "w").write(text)
        r = subprocess.run([POVRAY, "-D", "+WT2", "+FN"] + (["+A%s" % aa] if aa else []) + ["+R2", "+W%d" % w, "+H%d" % h, "+I" + f, "+O" + png], capture_output=True, text=True,
                           env=dict(os.environ))
        if r.returncode or not os.path.exists(png): raise SystemExit(r.stderr[-1500:])
def persp(loc, look, angle): return "camera { perspective location <%f,%f,%f> look_at <%f,%f,%f> angle %f right x*image_width/image_height }" % (*loc, *look, angle)
def ortho(loc, look, width): return "camera { orthographic location <%f,%f,%f> look_at <%f,%f,%f> right x*%f up y*%f*image_height/image_width }" % (*loc, *look, width, width)
def markers_to_px(scene, cam, png, w, h):
    """Second pass: find where marker spheres land on screen. Returns pixel coordinates."""
    run_pov(scene.pov(cam, 0, markers_only=True), png, w, h, aa=0)
    a = np.array(Image.open(png).convert("RGB"))[..., 0]; out = []
    for k in range(len(scene.markers)):
        ys, xs = np.nonzero(a == k + 1); out.append((xs.mean(), ys.mean()) if len(xs) else None)
    return out
# ----------------------------------------------------------------------------------------------
def load_half(hand):
    d = os.path.join(MESH, hand); meta = json.load(open(os.path.join(MESH, "meta.json")))[hand]
    half = {"tray": load_stl(d + "/tray.stl"), "bezel": load_stl(d + "/bezel.stl"), "plate": load_stl(d + "/plate.stl"), "mounts": []}
    for i, m in enumerate(meta):
        parts = {n: load_stl("%s/m%d_%s.stl" % (d, i, n)) for n in ("insert", "pin", "washer", "key", "leg")}
        half["mounts"].append({"meta": m, "parts": parts})
    # the sign convention must match the CAD turn of 90 degrees
    m = half["mounts"][1]; mm = m["meta"]
    t = rodrigues(m["parts"]["leg"].reshape(-1, 3), np.array(mm["origin"]), mm["axis"], mm["sign"] * 90).reshape(-1, 3, 3)
    ref = load_stl(d + "/check_leg90.stl")
    assert np.abs(t.reshape(-1, 3).min(0) - ref.reshape(-1, 3).min(0)).max() < .05 and np.abs(t.reshape(-1, 3).max(0) - ref.reshape(-1, 3).max(0)).max() < .05, "leg rotation sign mismatch"
    return half
def leg_at(half, i, deg):
    m = half["mounts"][i]; mm = m["meta"]
    return rodrigues(m["parts"]["leg"].reshape(-1, 3), np.array(mm["origin"]), mm["axis"], mm["sign"] * deg).reshape(-1, 3, 3)
def half_meshes(half, angles):
    items = [(half["tray"], "tray"), (half["bezel"], "bezel"), (half["plate"], "plate")]
    for i, m in enumerate(half["mounts"]):
        for n in ("insert", "pin", "washer", "key"): items.append((m["parts"][n], n))
        items.append((leg_at(half, i, angles[i]), "leg"))
    return items
def tilt_solution(half, hand, angles):
    """Roll the half about its outer bottom edge until every deployed leg is on or above the desk.
    Leg angles are real 15 degree steps, so usually one leg carries the load and the other floats."""
    outer_x = half["tray"][..., 0].max() if hand == "right" else half["tray"][..., 0].min()
    zfloor = half["tray"][..., 2].min(); sgn = 1 if hand == "right" else -1
    def gaps(th):
        tray_z = roll_y(half["tray"].reshape(-1, 3), outer_x, zfloor, sgn * th)[:, 2].min()
        return tray_z, [roll_y(leg_at(half, i, angles[i]).reshape(-1, 3), outer_x, zfloor, sgn * th)[:, 2].min() - tray_z for i in (1, 2)]
    lo, hi = 0.0, 40.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if min(gaps(mid)[1]) >= 0: hi = mid        # both feet are above the desk: try less roll
        else: lo = mid
    th = hi; tray_z, g = gaps(th)
    return th, (outer_x, zfloor, sgn, tray_z), g
def posed_half(hand, angles):
    half = load_half(hand); th, (ox, zf, sgn, tz), g = tilt_solution(half, hand, angles)
    items = [(roll_y(t.reshape(-1, 3), ox, zf, sgn * th).reshape(-1, 3, 3) - [0, 0, tz], k) for t, k in half_meshes(half, angles)]
    return items, th, g
def hero(w=2400, h=1350, angles=(0, 120, 105)):   # legs swing toward the typist (low Y); 180 - x gives the same foot height as x
    th_info = {}
    sc = Scene(); gap = 70.0; pieces = {}
    for hand in ("right", "left"):
        items, th, g = posed_half(hand, angles); th_info[hand] = (th, g); pieces[hand] = items
    xr = min(t[..., 0].min() for t, k in pieces["right"] if k == "tray"); xl = max(t[..., 0].max() for t, k in pieces["left"] if k == "tray")
    sh = {"right": gap / 2 - xr, "left": -gap / 2 - xl}
    ylo = min(t[..., 1].min() for hnd in pieces.values() for t, k in hnd if k == "tray"); yhi = max(t[..., 1].max() for hnd in pieces.values() for t, k in hnd if k == "tray")
    for hand, items in pieces.items():
        for t, k in items:
            q = t + [sh[hand], -(ylo + yhi) / 2, 0]; sc.add(cad_to_pov(q), COLORS[k])
    print("hero: roll %.2f deg; legs %s; foot clearance (inner, thumb) %.2f, %.2f mm" % (th_info["right"][0], angles, *th_info["right"][1]), flush=True)
    cam = persp((0, 400, -720), (0, 0, 10), 38)
    os.makedirs(OUTDIR, exist_ok=True)
    run_pov(sc.pov(cam, 0), os.path.join(OUTDIR, "keyboard-tented.png"), w, h)
    return th_info
# ----- close-up scenes of the locking mechanism (local frame: X along the wall, Y up, Z out of the wall)
LOCAL = os.path.join(MESH, "local")
def lm(name): return local_to_pov(load_stl(os.path.join(LOCAL, name + ".stl")))
def shifted(t, d): return t + np.array([d[0], d[1], -d[2]])
def lighten(c, k=.22): r, g, b = hexrgb(c); return "#%02x%02x%02x" % tuple(int(255 * min(1, v + (1 - v) * k)) for v in (r, g, b))
def darken(c, k=.3): r, g, b = hexrgb(c); return "#%02x%02x%02x" % tuple(int(255 * v * (1 - k)) for v in (r, g, b))
def cutcolor(c): r, g, b = hexrgb(c); return darken(c, .22) if (.3 * r + .6 * g + .1 * b) > .6 else lighten(c, .3)
def put_section(sc, t, color):
    cut = np.all(np.abs(t[..., 0]) < 1e-3, axis=1)
    if cut.any(): sc.add(t[cut], lighten(color, .5), darken(color, .25)); sc.add(t[~cut], color)
    else: sc.add(t, color)
def mech_scene(kind):
    sc = Scene(); A = {}; sec = kind == "section"
    off = {"pin": (0, 0, -34), "bezel": (0, 16, 0), "insert": (0, 0, 10), "leg": (0, 0, 26), "washer": (0, 0, 44), "key": (0, 26, 58)} if kind == "exploded" else {}
    def add(name, color, file=None):
        t = shifted(lm(file or name + ("_section" if sec else "")), off.get(name, (0, 0, 0)))
        put_section(sc, t, color) if sec else sc.add(t, color)
        A[name] = t
    for n in ("tray", "bezel", "pin", "insert", "washer", "key"): add(n, COLORS[n])
    add("leg", COLORS["leg"], "leg_section" if sec else ("leg_90" if kind == "exploded" else "leg_45"))
    return sc, A
def auto_camera(sc, direction, w, h, margin=1.14):
    """Orthographic camera that frames everything in the scene along `direction` (camera position relative to the scene)."""
    pts = np.concatenate([t.reshape(-1, 3) for t, _, _ in sc.items]); c = (pts.min(0) + pts.max(0)) / 2
    f = -np.array(direction, float); f /= np.linalg.norm(f); right = np.cross([0, 1, 0], f); right /= np.linalg.norm(right); up = np.cross(f, right)
    u, v = (pts - c) @ right, (pts - c) @ up; cu, cv = (u.max() + u.min()) / 2, (v.max() + v.min()) / 2
    W = max(u.max() - u.min(), (v.max() - v.min()) * w / h / .62) * margin;   # leave room for the label rows c = c + right * cu + up * cv
    return ortho(c - f * 600, c, W)
def layout_labels(anchors_px, w, h, texts, font):
    """Labels in a row along the top and bottom edge, ordered by x so leader lines do not cross."""
    order = sorted(range(len(texts)), key=lambda i: anchors_px[i][0]); pos = {}
    for rank, i in enumerate(order):
        y = h * .07 if rank % 2 == 0 else h * .93; pos[i] = [anchors_px[i][0], y]
    for row_y in (h * .07, h * .93):
        row = sorted([i for i in pos if abs(pos[i][1] - row_y) < 1], key=lambda i: pos[i][0]); last = -1e9
        for i in row:
            half = font.getlength(texts[i]) / 2 + h * .03; pos[i][0] = max(pos[i][0], last + half + h * .012 if last > -1e8 else half + h * .02); last = pos[i][0] + half
            pos[i][0] = min(pos[i][0], w - half)
    return pos
def visible_anchor(verts, direction):
    """A vertex on the side of the part that faces the camera (so the leader dot lands on a visible surface)."""
    d = np.array(direction, float); d /= np.linalg.norm(d); s = verts @ d; slab = verts[s >= s.max() - 1.5]
    return slab[np.argmin(np.linalg.norm(slab - slab.mean(0), axis=1))]
def annotate(sc, cam, png, w, h, names):
    labels = list(names)
    sc.markers = [(a, .5) for _, a in labels]
    with tempfile.TemporaryDirectory() as d: px = markers_to_px(sc, cam, os.path.join(d, "m.png"), w, h)
    im = Image.open(png).convert("RGB"); g = ImageDraw.Draw(im, "RGBA")
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(h * .03)); s = max(2, int(h / 520)); pad = int(h * .012)
    ok = [i for i, p in enumerate(px) if p is not None]; texts = [labels[i][0] for i in ok]; pxs = [px[i] for i in ok]
    pos = layout_labels(pxs, w, h, texts, font)
    for j, p in enumerate(pxs):
        g.line([tuple(pos[j]), p], fill=(30, 40, 50, 220), width=s); g.ellipse((p[0] - 3 * s, p[1] - 3 * s, p[0] + 3 * s, p[1] + 3 * s), fill=(30, 40, 50, 255), outline=(255, 255, 255, 255), width=s)
    for j in range(len(pxs)):
        x0, y0, x1, y1 = g.textbbox(tuple(pos[j]), texts[j], font=font, anchor="mm")
        g.rounded_rectangle((x0 - pad, y0 - pad, x1 + pad, y1 + pad), radius=pad, fill=(255, 255, 255, 242), outline=(30, 40, 50, 255), width=s)
        g.text(tuple(pos[j]), texts[j], font=font, fill=(25, 35, 45), anchor="mm")
    im.save(png); return px
NAMES = {"tray": "Tray", "bezel": "Bezel", "pin": "T-pin", "insert": "Toothed insert", "leg": "Leg", "washer": "Washer", "key": "Wedge key"}
VIEWS = {"exploded": (-1.0, .42, -.28), "assembled": (.55, .5, -.75), "section": (-1.0, .22, -.2)}
ANCHOR_DIR = {"leg": {"assembled": (-.8, -.5, -.3)}, "insert": {"assembled": (.2, .9, -.2)}}
def mech(kind, w=2000, h=1250, label=True):
    sc, A = mech_scene(kind); cam = auto_camera(sc, VIEWS[kind], w, h)
    png = os.path.join(OUTDIR, "lock-%s.png" % kind); os.makedirs(OUTDIR, exist_ok=True)
    floor = min(t.reshape(-1, 3)[:, 1].min() for t, _, _ in sc.items) - 4        # ground below the lowest part (leg arm hangs under the tray floor)
    run_pov(sc.pov(cam, floor), png, w, h)
    if label: annotate(sc, cam, png, w, h, [(NAMES[k], visible_anchor(v, ANCHOR_DIR.get(k, {}).get(kind, VIEWS[kind]))) for k, v in A.items()])
    return png
def test_prints(w=2000, h=1150, label=True):
    """All calibration pieces on one bed-like layout, from build/test-prints (run make_tests.py first)."""
    folder = os.path.join(BUILD, "test-prints")
    names = [["joint-test-tray", "joint-test-bezel", "cable-opening-test"], ["screw-post-test-tray", "screw-post-test-bezel"]]
    sc = Scene(); gap = 12.0; y = 0.0; placed = []
    for row in names:
        x = 0.0; depth = 0.0
        for n in row:
            tris = load_stl(os.path.join(folder, n + ".stl")); lo = tris.reshape(-1, 3).min(0); hi = tris.reshape(-1, 3).max(0)
            tris = cad_to_pov(tris - lo + np.array([x, y, 0.0])); x += hi[0] - lo[0] + gap; depth = max(depth, hi[1] - lo[1])
            sc.add(tris, COLORS["bezel"] if "bezel" in n else COLORS["tray"]); placed.append((n, tris))
        y += depth + gap
    direction = (.2, .85, -.5); cam = auto_camera(sc, direction, w, h)
    os.makedirs(OUTDIR, exist_ok=True); png = os.path.join(OUTDIR, "test-prints.png")
    run_pov(sc.pov(cam, 0), png, w, h)
    if label: annotate(sc, cam, png, w, h, [(n, visible_anchor(t, direction)) for n, t in placed])
    return png

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("hero", "all"): hero()
    for k in ("exploded", "assembled", "section"):
        if what in (k, "all"): mech(k)
    if what in ("tests", "all"): test_prints()