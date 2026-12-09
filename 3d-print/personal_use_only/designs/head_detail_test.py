"""Prototype: textured head (fur scales) to judge the look + printability before applying to the whole figure."""
import sys, io, contextlib, time; sys.path.insert(0, "lib"); sys.path.insert(0, "personal_use_only/designs")
import numpy as np, trimesh, functools
import green_hedgehog_runner as G
from kit import *; from printkit import to_trimesh
pieces, split, up = G.build_pieces()
head = next(p for p in pieces if p.name == "head")
labs = {l: (c, m) for l, c, m in head.raw}
others = [to_trimesh(labs[k][1]) for k in ("nose_mouth_pupils", "iris", "eye_white", "muzzle")]
t0 = time.time()
fur_c, fur_m = labs["fur"]
sc, n = fur_tufts(fur_m, skip_meshes=others, zmax=141, zmin=104)
print("scales:", n, "time", round(time.time()-t0, 1), "s")
tex = fur_m + sc
smooth = head.whole(); head.collision = inflate(smooth, (0, -12, 122), 1.04)      # hat/quills trim against the smooth, slightly fatter head (clears the fur)
head.raw = [(l, c, (tex if l == "fur" else m)) for l, c, m in head.raw]
t1 = to_trimesh(tex); print("textured fur triangles:", len(t1.faces), "watertight", t1.is_watertight, "vol change mm3", round(tex.volume() - fur_m.volume(), 1))
final = finalize(pieces); ffill = finalize(pieces, sockets_on=False)
bodies = [b for b in ffill["head"] if not b[2].is_empty()]
for key, (bs, nrm) in split_bodies(bodies, *split["head"]).items():
    T = orient_up(bs, nrm); w = to_trimesh(functools.reduce(lambda a, b: a + b, [m for _, _, m in bs])); w.apply_transform(T)
    from kit import _score; st, fl, ct = _score(w)
    print(f"head_{key}: steep overhang {st:.1f} mm2, bed contact {ct:.0f} mm2, watertight {w.is_watertight}, triangles {len(w.faces)}")
# render close-ups (textured head + hat)
sys.path.insert(0, "lib"); from render import render; from PIL import Image
class O: pass
objs = []
for l, c, m in final["head"]:
    if m.is_empty(): continue
    o = O(); o.mesh = to_trimesh(m); o.color = c; objs.append(o)
Image.fromarray(np.hstack([render(objs, az, 8, 700) for az in (0, 30, -30)])).save("personal_use_only/output/preview_head_textured.png"); print("rendered")
