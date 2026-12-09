"""PERSONAL USE ONLY. Running green hedgehog (Grinch-style smirk + yellow eyes + Santa hat) on a rocky base.
Original geometry. Glue-together kit: organic pieces are split in half along a flat plane and printed flat-side-down (no supports);
quills stand on their flat roots. Assembled frame: z up, runs toward -y, figure floor = base top at z=8."""
import sys, os, functools, numpy as np, trimesh, manifold3d as m3; sys.path.insert(0, "lib")
from printkit import *
from kit import *
E = ellipsoid
GREEN, CREAM, WHITE, RED, BLACK, YELLOW, GREY, DGREY = "#3FAE49", "#F2E3B3", "#FFFFFF", "#D32F2F", "#111111", "#D9D43A", "#6B6F78", "#4A4D55"
BASE_TOP = 8.0
CRAN_C, CRAN_R = np.array([0, -12.0, 122.0]), np.array([23.0, 21.0, 21.0])

def build_pieces():
    P = {}; split = {}; up = {}
    # ---- base (no split): disc + crystal shards behind the feet, leaning back <=20 deg
    disc = frustum(66, 60, 12, -4, 96); shards = []
    for (x, y, h, r, lean) in [(-38, 36, 38, 8, 14), (-16, 54, 52, 9, 16), (14, 54, 46, 9, 18), (38, 36, 34, 8, 14), (0, 46, 30, 7, 12)]:
        d = [0, np.sin(np.radians(lean)), np.cos(np.radians(lean))]
        shards.append(place(m3.Manifold.cylinder(h, r, 1.2, 6), [x, y, BASE_TOP - 3], d))
    P["base"] = Piece("base", [("shards", DGREY, union(*shards)), ("rock", GREY, disc)]); up["base"] = (0, 0, 1)

    # ---- torso (split on x=0)
    torso = hull_of(E(0, 5, 60, 15, 12, 13), E(0, -7, 94, 17, 14, 17))
    P["torso"] = Piece("torso", [("belly", CREAM, torso ^ E(0, -22, 84, 13, 16, 20)), ("fur", GREEN, torso)]); split["torso"] = ((0, 0, 0), (1, 0, 0))

    # ---- head (split on x=0)
    head = hull_of(E(*CRAN_C, *CRAN_R), E(0, -31, 115, 10, 11, 8.5))
    nose = S((0, -41.0, 115.5), 4.4, 32); mouth = []
    for x in np.linspace(-8, 8, 33):
        z = 109.2 + 0.05*x*x + 0.30*x; t = 1 - ((z-115)/8.5)**2 - (x/10)**2
        if t > 0.02: mouth.append(S((x, -31 - 11*np.sqrt(t) + 0.5, z), 1.45, 14))
    eyes_w, irises, pupils, lidless_l = [], [], [], []
    for sx in (-1, 1):
        eb = E(sx*9.8, -26.5, 127.5, 8.2, 6.5, 9.6)
        n = np.array([-sx*0.38, 0, 1.0]); n /= np.linalg.norm(n); off = float(n @ np.array([sx*9.8, -26.5, 129.8]))
        ll = eb.trim_by_plane(n.tolist(), off); eyes_w.append(eb); lidless_l.append(ll)       # sly lid line: eyeball part below it stays white
        irises.append(ll ^ E(sx*8.4, -33, 126.5, 5.2, 8.5, 6.8)); pupils.append(ll ^ E(sx*7.4, -35, 126, 2.5, 7.5, 4.3))
    P["head"] = Piece("head", [("nose_mouth_pupils", BLACK, union(nose, head ^ union(*mouth), *pupils)), ("iris", YELLOW, union(*irises)),
                                ("eye_white", WHITE, union(*lidless_l)), ("muzzle", CREAM, head ^ E(0, -34, 113, 12.5, 13, 10.5)),
                                ("fur", GREEN, union(head, union(*eyes_w)))]); split["head"] = ((0, 0, 0), (1, 0, 0))

    # ---- Santa hat cap (split on x=0), droops back
    rim = E(0, -12, 145, 25.5, 23.5, 9)
    cone = limb(((0, -12, 148), 15.5), ((0, -9, 160), 12), ((0, 5, 167), 9), ((0, 21, 163), 6.5), ((0, 31, 154), 5.0))
    P["hat"] = Piece("hat", [("pompom", WHITE, S((0, 35, 149), 7.8, 40)), ("trim", WHITE, rim), ("cap", RED, cone)]); split["hat"] = ((0, 0, 0), (1, 0, 0))

    # ---- quills: straight-ish cones on flat roots around the back of the head. peg on HEAD, socket in quill root.
    hx = []
    for i, (phi, el, L, r0) in enumerate([(0, 22, 52, 6.4), (26, 8, 45, 5.8), (-26, 8, 45, 5.8), (50, -8, 37, 5.2), (-50, -8, 37, 5.2)]):
        ph, e = np.radians(phi), np.radians(el)
        root = CRAN_C + CRAN_R*np.array([np.cos(e)*np.sin(ph), np.cos(e)*np.cos(ph), np.sin(e)])
        u = np.array([0.40*np.sin(ph), 0.88, 0.42 + 0.5*np.sin(e)]); u /= np.linalg.norm(u)           # swept back and up, slight fan
        b = np.array([0, 0, -1.0]) - u*(u @ np.array([0, 0, -1.0])); b /= np.linalg.norm(b)
        pts = [root + u*L*t + b*0.26*L*t*t for t in (0, 0.35, 0.7, 1.0)]; rad = [r0, r0*0.78, r0*0.5, 1.0]
        chain = limb(*[(tuple(pt), r) for pt, r in zip(pts, rad)]).trim_by_plane(u.tolist(), float(u @ root))   # flat root face
        q = Piece(f"quill_{i+1}", [("fur", GREEN, chain)]); P[q.name] = q; up[q.name] = tuple(u); hx.append((q, root, u))

    # ---- shoes + legs (hips at x=+-10.5, all leg points share the plane x=+-10.5 so halves split cleanly)
    def shoe(ankle, theta):
        loc = hull_of(E(0, -10, -3.5, 10, 13, 8), E(0, 5, -2, 9.5, 10, 10)).trim_by_plane([0, 0, 1], -9)
        band = (inflate(loc, (0, -3, -3), 1.04) ^ m3.Manifold.cube([40, 5, 40], True).translate([0, -5.5, 0])).trim_by_plane([0, 0, 1], -9)
        f = lambda m: m.rotate([theta, 0, 0]).translate(list(ankle)); return f(loc), f(band)
    s1, b1 = shoe((10.5, -18, 17), 0)
    P["leg_front"] = Piece("leg_front", [("strap", WHITE, b1), ("shoe", RED, s1), ("leg", GREEN, limb(((10.5, 6, 56), 9.0), ((10.5, -12, 36), 8), ((10.5, -18, 17), 6.5)))])
    s2, b2 = shoe((-10.5, 40, 44), 105)
    P["leg_back"] = Piece("leg_back", [("strap", WHITE, b2), ("shoe", RED, s2), ("leg", GREEN, limb(((-10.5, 6, 56), 9.0), ((-10.5, 18, 40), 8), ((-10.5, 40, 44), 6.5)))])
    split["leg_front"] = ((10.5, 0, 0), (1, 0, 0)); split["leg_back"] = ((-10.5, 0, 0), (1, 0, 0))

    # ---- arms: split on the plane through shoulder, elbow, wrist
    def fist(c, thumb):
        c = np.array(c, float)
        return union(hull_of(E(*c, 8.4, 9, 8), S(c + [0, 5, -1], 6.4, 32)), limb((tuple(c + thumb), 3.4), (tuple(c + thumb*0.45), 4.2)))
    A = {"arm_front": [(-18, -6, 100), (-28, -14, 88), (-24, -30, 96)], "arm_back": [(18, -6, 100), (28, 8, 93), (24, 22, 86)]}
    P["arm_front"] = Piece("arm_front", [("glove", WHITE, fist((-23, -36, 99), np.array([-5, -3, 7]))), ("arm", GREEN, limb(*[(tuple(p), r) for p, r in zip(A["arm_front"], (7.5, 6.3, 5.3))]))])
    P["arm_back"] = Piece("arm_back", [("glove", WHITE, fist((23, 28, 83), np.array([5, 3, 7]))), ("arm", GREEN, limb(*[(tuple(p), r) for p, r in zip(A["arm_back"], (7.5, 6.3, 5.3))]))])
    plane = {}
    for k, (s_, e_, w_) in A.items():
        nrm = np.cross(np.subtract(e_, s_).astype(float), np.subtract(w_, e_).astype(float)); nrm = nrm / np.linalg.norm(nrm); split[k] = (tuple(s_), tuple(nrm)); plane[k] = nrm

    # ---- joints (d points from the joint INTO the parent)
    j = join
    j(P["head"], P["torso"], (0, -8, 105), (0, 0, -1), r=5, depth=11)
    j(P["leg_front"], P["torso"], (10.5, 6, 56), (0, -0.3, 1), r=3.6, depth=8.4, trim="parent")
    j(P["leg_back"], P["torso"], (-10.5, 6, 56), (0, -0.3, 1), r=3.6, depth=8.4, trim="parent")
    for k, sx in (("arm_front", -1), ("arm_back", 1)):
        d0 = np.array([-sx*18, -1.0, -6.0]); d0 = d0 - (d0 @ plane[k])*plane[k]          # peg axis lies in the split plane
        j(P[k], P["torso"], (A[k][0][0], A[k][0][1], A[k][0][2] - 3.0), tuple(d0), r=3.6, depth=8.0)   # peg low on the shoulder so it stays clear of the head
    j(P["leg_front"], P["base"], (10.5, -26, BASE_TOP), (0, 0, -1), r=4.5, depth=9)
    j(P["hat"], P["head"], (0, 0, 0), (0, 0, 1), r=0)
    for q, root, u in hx:
        j(q, P["head"], tuple(root - u*0.5), tuple(-u), r=3.0, depth=8.0, peg_on="parent")
        j(q, P["hat"], (0, 0, 0), (0, 0, 1), r=0)
    # keep the front sleeve ~0.3 mm clear of the head (they overlapped by 4 mm3 at the fist/shoulder)
    hu = P["head"].raw[0][2]
    for _, _, m_ in P["head"].raw[1:]: hu = hu + m_
    hu = inflate(hu, (0, -12, 122), 1.01)
    P["arm_front"].raw = [(l, c, m_ - hu) for l, c, m_ in P["arm_front"].raw]
    return list(P.values()), split, up

class Obj:
    def __init__(self, name, mesh): self.name, self.mesh = name, mesh

def main(outroot="personal_use_only/output/green_hedgehog_runner"):
    import shutil; shutil.rmtree(outroot, ignore_errors=True); os.makedirs(f"{outroot}/stl", exist_ok=True)
    pieces, split, up = build_pieces(); final = finalize(pieces); final_fill = finalize(pieces, sockets_on=False)
    ok = True; items = {}; fill = {}                       # name -> (bodies in assembled frame, up vector)
    for p in pieces:
        for src, dst in ((final, items), (final_fill, fill)):
            bodies = [b for b in src[p.name] if not b[2].is_empty()]
            if p.name in split:
                for key, (bs, nrm) in split_bodies(bodies, *split[p.name]).items(): dst[f"{p.name}_{key}"] = (bs, nrm)
            else: dst[p.name] = (bodies, np.array(up[p.name], float))
    asm = [(n, l, c, m) for n, (bs, _) in items.items() for l, c, m in bs]
    print("PIECE REPORT (steep = true outer surface >45deg; sockets treated as bridged arches, checked separately)"); oriented = {}; objs = []
    uni = lambda bs: functools.reduce(lambda a, b: a + b, [m for _, _, m in bs])
    for n, (bs, upv) in items.items():
        T = orient_up(bs, upv); ms = []
        for l, c, m in bs: tm = to_trimesh(m); tm.apply_transform(T); ms.append((l, c, tm))
        whole = to_trimesh(uni(bs)); whole.apply_transform(T)                         # TRUE union (no internal colour interfaces)
        wf = to_trimesh(uni(fill[n][0])); wf.apply_transform(T)                       # same piece with socket holes filled
        st, fl, ct = __import__('kit')._score(wf); stc, flc, _ = __import__('kit')._score(whole)
        wt = all(m.is_watertight for _, _, m in ms)
        verdict = "OK" if (wt and st < 40 and ct >= 30) else ("MINOR" if wt and st < 100 and ct >= 30 else "FIX")
        ok &= verdict != "FIX"
        print(f"  {n:<14} {whole.extents.round(0)} mm  colours {len(ms)}  steep {st:6.1f} mm2 (with socket arches {stc:6.1f})  bed {ct:6.0f} mm2  watertight={wt}  {verdict}")
        oriented[n] = ms; objs.append(Obj(n, whole))
    # --- global checks in the ASSEMBLED frame
    vs = sum(m.volume() for *_, m in asm); u = functools.reduce(lambda a, b: a + b, [m for *_, m in asm])
    print(f"ASSEMBLED: sum bodies {vs/1000:.1f} cm3 vs union {u.volume()/1000:.1f} cm3 -> internal overlap {abs(vs-u.volume()):.1f} mm3"); ok &= abs(vs - u.volume()) < 25
    # piece-to-piece interference between the ORIGINAL (un-split) pieces
    whole_p = {p.name: functools.reduce(lambda a, b: a + b, [m for _, _, m in final[p.name] if not m.is_empty()]) for p in pieces}
    names = list(whole_p); clashes = [(names[i], names[k], round((whole_p[names[i]] ^ whole_p[names[k]]).volume(), 1)) for i in range(len(names)) for k in range(i+1, len(names)) if (whole_p[names[i]] ^ whole_p[names[k]]).volume() > 5]
    print("  piece-to-piece clashes >5 mm3:", clashes or "none"); ok &= not clashes
    # halves must add back up to the whole piece
    for p in pieces:
        if p.name in split:
            a = sum(m.volume() for k in "AB" for *_, m in items.get(f"{p.name}_{k}", ([], 0))[0] ) if False else sum(m.volume() for k in "AB" if f"{p.name}_{k}" in items for _, _, m in items[f"{p.name}_{k}"][0])
            w = whole_p[p.name].volume(); d = abs(a - w)
            if d > 15: print(f"  !! halves of {p.name} lose/gain {d:.1f} mm3"); ok = False
    # bounds on the plate
    import printkit; printkit.EDGE = 11.0     # usable 228 mm: inside the X2D dual-nozzle X limit (235.5 mm) as well
    plates = pack_plates(objs)
    for n, its in enumerate(plates, 1):
        maxx = max(x + o.mesh.extents[0] for o, x, y in its); maxy = max(y + o.mesh.extents[1] for o, x, y in its)
        ox, oy = (PLATE - maxx)/2, (PLATE - maxy)/2
        placed = [(o.name, oriented[o.name], (ox + x - o.mesh.bounds[0][0], oy + y - o.mesh.bounds[0][1])) for o, x, y in its]
        write_3mf_components(f"{outroot}/green_hedgehog_runner_plate{n}of{len(plates)}.3mf", placed)
        print(f"  plate {n}/{len(plates)}: " + ", ".join(o.name for o, _, _ in its))
    for name, ms in oriented.items():
        for l, c, tm in ms: tm.export(f"{outroot}/stl/{name}__{l}.stl")
    print("ALL CHECKS PASSED" if ok else "CHECKS FAILED - DO NOT PRINT")
    return pieces, items, oriented, asm, ok

if __name__ == "__main__": main()
