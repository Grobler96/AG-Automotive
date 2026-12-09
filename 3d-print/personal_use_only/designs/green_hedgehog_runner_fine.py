"""FINE-DETAIL build of the running hedgehog (PERSONAL USE ONLY).
Same kit as green_hedgehog_runner.py, but every furry/knit/rock surface gets granular micro-texture.
Structure checks (overhang, fit, clashes, splits) run on the SMOOTH kit underneath; texture is added on top, kept 2.2 mm away from every joint seam."""
import sys, os, io, contextlib, functools, time, numpy as np, trimesh, manifold3d as m3; sys.path.insert(0, "lib"); sys.path.insert(0, "personal_use_only/designs")
import green_hedgehog_runner as G
from printkit import *; import printkit
from kit import *; import kit

SEAM = 3.6      # > longest tuft (2.8 mm) + tip radius, so fur never reaches a neighbouring piece
# label -> params. Finer than before: ~1.4 mm spacing, tips ~0.4 mm wide.
FUR   = dict(spacing=1.45, length=2.5, base_r=0.62, tip_r=0.21, lift=0.65, seg=7)
FUR_S = dict(spacing=1.30, length=2.0, base_r=0.55, tip_r=0.20, lift=0.55, seg=6)      # arms/legs a touch finer
FLUFF = dict(spacing=1.40, length=2.8, base_r=0.70, tip_r=0.25, lift=0.80, seg=7)      # white hat trim / pompom
KNIT  = dict(spacing=1.25, length=0.9, base_r=0.50, tip_r=0.30, lift=0.35, seg=6)      # red cap
GRAIN = dict(spacing=1.55, length=0.6, base_r=0.55, tip_r=0.35, lift=0.25, seg=6)      # rock, gloves
QSC   = dict(spacing=1.45, length=2.2, base_r=0.58, tip_r=0.22, lift=0.55, seg=6)      # quill scales
CFG = {"head": {"fur": FUR}, "torso": {"fur": FUR, "belly": dict(FUR, sweep=(0, 0.2, -1.0))},
       "leg_front": {"leg": FUR_S}, "leg_back": {"leg": FUR_S}, "arm_front": {"arm": FUR_S, "glove": GRAIN}, "arm_back": {"arm": FUR_S, "glove": GRAIN},
       "hat": {"cap": KNIT, "trim": FLUFF, "pompom": FLUFF}, "base": {"rock": GRAIN}}

def tufts(points, normals, prm, sweep):
    sw = np.asarray(sweep, float); sw /= np.linalg.norm(sw); out = []; sg = prm["seg"]
    for p, nn in zip(points, normals):
        t = sw - nn*(sw @ nn)
        if np.linalg.norm(t) < 0.3: t = np.cross(nn, [1.0, 0, 0])
        t = t/np.linalg.norm(t)
        a = p - nn*prm["base_r"]*0.55; b = p + t*prm["length"] + nn*(prm["lift"] - prm["base_r"]*0.55)
        out.append(m3.Manifold.batch_hull([S(a, prm["base_r"], sg + 2), S(b, prm["tip_r"], sg)]))
    return out

def texture(ps, pt, neigh_meshes, cfg, up_vec):
    """ps: smooth piece (reference), pt: fresh piece to receive texture."""
    whole = to_trimesh(ps.whole()); tiled = tile(ps.raw); bmeshes = {l: to_trimesh(m) for l, c, m in tiled if not m.is_empty()}
    area_n = int(whole.area / (min(p["spacing"] for p in cfg.values())**2 * 0.8))
    pts, fidx = trimesh.sample.sample_surface_even(whole, max(area_n, 50), seed=3); nrm = whole.face_normals[fidx]
    keep = np.ones(len(pts), bool)
    for nm in neigh_meshes:
        _, d, _ = trimesh.proximity.closest_point(nm, pts); keep &= d > SEAM
        keep &= ~nm.contains(pts)        # points buried INSIDE a neighbour must not get fur either
    pts, nrm = pts[keep], nrm[keep]
    labs = list(bmeshes); dist = np.stack([trimesh.proximity.closest_point(bmeshes[l], pts)[1] for l in labs], 1)
    owner = np.array(labs)[dist.argmin(1)]
    newraw = []
    added = 0
    for l, c, m in pt.raw:
        if l in cfg:
            sel = owner == l
            sweep = cfg[l].get("sweep", tuple(up_vec) if up_vec is not None else (0, 1.0, -0.4))
            ts = tufts(pts[sel], nrm[sel], cfg[l], sweep)
            if ts: m = m + m3.Manifold.batch_boolean(ts, m3.OpType.Add); added += len(ts)
        newraw.append((l, c, m))
    pt.raw = newraw; return added

def main(outroot="personal_use_only/output/green_hedgehog_runner_fine"):
    import shutil; shutil.rmtree(outroot, ignore_errors=True); os.makedirs(f"{outroot}/stl", exist_ok=True)
    t0 = time.time()
    ps_list, split, up = G.build_pieces(); pt_list, _, _ = G.build_pieces()
    S_ = {p.name: p for p in ps_list}; T_ = {p.name: p for p in pt_list}
    # smooth stand-ins used for collision (head slightly fatter so hat/quills clear the fur)
    smooth_whole = {n: p.whole() for n, p in S_.items()}
    total = 0
    for n, p in T_.items():
        nb = [to_trimesh(smooth_whole[o]) for o in S_ if o != n]          # keep fur clear of EVERY other piece, not just joined ones
        cfg = CFG.get(n) or ({"fur": QSC} if n.startswith("quill") else None)
        if cfg: total += texture(S_[n], p, nb, cfg, up.get(n) if n.startswith("quill") else None)
    for n, p in T_.items():
        p.collision = inflate(smooth_whole[n], (0, -12, 122), 1.03) if n == "head" else smooth_whole[n]
    print(f"textured pieces built: {total} fur/grain tufts in {time.time()-t0:.0f}s")
    fin_s = finalize(ps_list); fin_sf = finalize(ps_list, sockets_on=False); fin_t = finalize(pt_list)
    uni = lambda bs: functools.reduce(lambda a, b: a + b, [m for _, _, m in bs])
    def pieces_items(fin):
        items = {}
        for n, p in S_.items():
            bodies = [b for b in fin[n] if not b[2].is_empty()]
            if n in split:
                for key, (bs, nrm) in split_bodies(bodies, *split[n]).items(): items[f"{n}_{key}"] = (bs, nrm)
            else: items[n] = (bodies, np.array(up[n], float))
        return items
    it_s, it_sf, it_t = pieces_items(fin_s), pieces_items(fin_sf), pieces_items(fin_t)
    ok = True; oriented = {}; objs = []; tri_total = 0
    print("PIECE REPORT (structure checked on smooth kit; texture added on top)")
    for n in it_t:
        T = orient_up(it_s[n][0], it_s[n][1])                      # SAME transform as the smooth kit
        wf = to_trimesh(uni(it_sf[n][0])); wf.apply_transform(T); st, fl, ct = kit._score(wf)
        ms = []
        for l, c, m in it_t[n][0]:
            tm = to_trimesh(m); tm.apply_transform(T); ms.append((l, c, tm))
        whole = to_trimesh(uni(it_t[n][0])); whole.apply_transform(T)
        wt = all(m.is_watertight for _, _, m in ms); tri = sum(len(m.faces) for _, _, m in ms); tri_total += tri
        verdict = "OK" if (wt and st < 40 and ct >= 30) else ("MINOR" if wt and st < 100 and ct >= 30 else "FIX"); ok &= verdict != "FIX"
        print(f"  {n:<14} {whole.extents.round(0)} mm  structure steep {st:6.1f} mm2  bed {ct:6.0f}  triangles {tri:8d}  watertight={wt}  {verdict}")
        oriented[n] = ms; objs.append(G.Obj(n, whole))
    # clashes between neighbouring pieces, checked on the TEXTURED pieces
    whole_t = {n: uni([b for b in fin_t[n] if not b[2].is_empty()]) for n in T_}
    names = list(whole_t); cl = []
    for i in range(len(names)):
        for k in range(i+1, len(names)):
            v = (whole_t[names[i]] ^ whole_t[names[k]]).volume()
            if v > 3: cl.append((names[i], names[k], round(v, 1)))
    print("  textured piece-to-piece clashes >3 mm3:", cl or "none"); ok &= not cl
    for n in S_:
        if n in split:
            a = sum(m.volume() for k in "AB" if f"{n}_{k}" in it_t for _, _, m in it_t[f"{n}_{k}"][0]); w = whole_t[n].volume()
            if abs(a - w) > 25: print(f"  !! halves of {n} differ from whole by {abs(a-w):.1f} mm3"); ok = False
    print(f"  total triangles {tri_total/1e6:.2f} M")
    printkit.EDGE = 11.0; plates = pack_plates(objs)
    for k, its in enumerate(plates, 1):
        maxx = max(x + o.mesh.extents[0] for o, x, y in its); maxy = max(y + o.mesh.extents[1] for o, x, y in its); ox, oy = (PLATE - maxx)/2, (PLATE - maxy)/2
        write_3mf_components(f"{outroot}/green_hedgehog_runner_fine_plate{k}of{len(plates)}.3mf", [(o.name, oriented[o.name], (ox + x - o.mesh.bounds[0][0], oy + y - o.mesh.bounds[0][1])) for o, x, y in its])
        print(f"  plate {k}/{len(plates)}: " + ", ".join(o.name for o, _, _ in its))
    for name, ms in oriented.items():
        for l, c, tm in ms: tm.export(f"{outroot}/stl/{name}__{l}.stl")
    print("ALL CHECKS PASSED" if ok else "CHECKS FAILED - DO NOT PRINT"); print(f"total time {time.time()-t0:.0f}s")
    return ok, it_t

if __name__ == "__main__": main()
