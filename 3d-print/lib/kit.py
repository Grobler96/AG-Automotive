"""Kit toolkit: multi-piece, multi-colour figures built in ONE assembled frame, then split into glue-together pieces.
Each piece: several colour bodies that tile exactly (no overlap). Pieces join by pegs/sockets. Each piece is auto-oriented for printing."""
import numpy as np, trimesh, manifold3d as m3, zipfile, os
from printkit import to_trimesh, ellipsoid, cyl, PLATE, EDGE, SAFE_VOLUME, FIT_CLEARANCE
from audit import overhangs

def S(p, r, seg=40): return m3.Manifold.sphere(r, seg).translate(list(map(float, p)))
def limb(*pr):
    """Chain of (point, radius): hull between consecutive spheres -> smooth tapered limb."""
    out = None
    for (p0, r0), (p1, r1) in zip(pr, pr[1:]):
        h = m3.Manifold.batch_hull([S(p0, r0), S(p1, r1)]); out = h if out is None else out + h
    return out
def place(man, p, d):
    """Put a z-axis-built shape at point p with its +z along direction d."""
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    R = trimesh.geometry.align_vectors([0, 0, 1], d)
    M = R.copy(); M[:3, 3] = np.asarray(p, float); return man.transform(M[:3, :4])
def rod(p, d, r, length, seg=48): return place(m3.Manifold.cylinder(length, r, r, seg), p, d)
def hull_of(*ms): return m3.Manifold.batch_hull(list(ms))
def inflate(man, c, k):  # uniform scale about centre c
    c = np.asarray(c, float); return man.translate((-c).tolist()).scale([k, k, k]).translate(c.tolist())

class Piece:
    def __init__(self, name, bodies):   # bodies: [(label, hexcolor, manifold)] highest priority first
        self.name = name; self.raw = bodies; self.joints = []
    def whole(self):
        u = self.raw[0][2]
        for _, _, m in self.raw[1:]: u = u + m
        return u

def tile(bodies):
    out, taken = [], None
    for lab, col, m in bodies:
        solid = m if taken is None else m - taken
        taken = m if taken is None else taken + m
        out.append((lab, col, solid))
    return out

def join(child, parent, p, d_into_parent, r=4.5, depth=9.0, clearance=FIT_CLEARANCE, peg_on="child", trim="child"):
    """Peg on child going into a socket in parent. d_into_parent points from the joint INTO the parent body."""
    child.joints.append(("child", parent.name, p, d_into_parent, r, depth, clearance, peg_on, trim))
    parent.joints.append(("parent", child.name, p, d_into_parent, r, depth, clearance, peg_on, trim))

def finalize(pieces, sockets_on=True):
    """Trim each child by its parents' raw shapes, then add pegs and cut sockets (peg_on decides which side gets the peg)."""
    byname = {p.name: p for p in pieces}; final = {}
    for p in pieces:
        bodies = tile(p.raw)
        for kind, other, *rest in p.joints:
            trim = rest[-1]
            if (kind == "child" and trim == "child") or (kind == "parent" and trim == "parent"):
                po = byname[other].whole(); bodies = [(l, c, m - po) for l, c, m in bodies]
        pegs, sockets = [], []
        for kind, other, pt, d, r, depth, cl, peg_on, trim in p.joints:
            if r <= 0: continue
            d = np.asarray(d, float); d = d/np.linalg.norm(d); pt = np.asarray(pt, float)
            into_other = d if kind == "child" else -d          # direction from the joint toward the OTHER piece's interior
            mine_is_peg = (kind == peg_on)
            if mine_is_peg:  pegs.append((pt, rod(pt, into_other if kind == "child" else -d, r, depth - 0.6)))
            else:            sockets.append(rod(pt - into_other*0.01, -into_other if kind == "child" else d, r + cl, depth))
        if sockets_on:
            for sk in sockets: bodies = [(l, c, m - sk) for l, c, m in bodies]
        for pt, g in pegs:
            probe = S(pt, 1.2, 16); k = int(np.argmin([(m_ + probe).volume() - m_.volume() for _, _, m_ in bodies]))
            l, c, m_ = bodies[k]; bodies[k] = (l, c, m_ + g)
        final[p.name] = bodies
    return final

def split_bodies(bodies, point, normal):
    """Cut every colour body by a plane. Returns {'A': bodies on the +normal side, 'B': on the -normal side} (empties dropped)."""
    n = np.asarray(normal, float); n /= np.linalg.norm(n); off = float(n @ np.asarray(point, float))
    A = [(l, c, m.trim_by_plane(n.tolist(), off)) for l, c, m in bodies]
    B = [(l, c, m.trim_by_plane((-n).tolist(), -off)) for l, c, m in bodies]
    ne = lambda bs: [b for b in bs if not b[2].is_empty() and b[2].volume() > 0.5]
    return {"A": (ne(A), n), "B": (ne(B), -n)}

def orient_up(bodies, up):
    """Rigid transform that makes direction `up` point +z (so the face opposite `up` lies on the bed), then drops to z=0."""
    T = trimesh.geometry.align_vectors(np.asarray(up, float), [0, 0, 1])
    whole = bodies[0][2]
    for _, _, m in bodies[1:]: whole = whole + m
    mm = to_trimesh(whole); mm.apply_transform(T); T[2, 3] -= mm.bounds[0][2]
    return T

def _score(mesh, max_angle=45.0):
    st, fl, _ = overhangs(mesh, max_angle, 0.3)
    tri = mesh.vertices[mesh.faces]; low = np.all(tri[:, :, 2] < 0.05, axis=1) & (mesh.face_normals[:, 2] < -0.99)
    return st, fl, float(mesh.area_faces[low].sum())

def orient(bodies, top_n=14):
    """Try each large facet of the convex hull as the bed face; choose the orientation with least steep overhang.
    Returns (4x4 transform, steep, flat, contact)."""
    whole = bodies[0][2]
    for _, _, m in bodies[1:]: whole = whole + m
    mesh = to_trimesh(whole); hull = mesh.convex_hull
    cands = sorted(range(len(hull.facets)), key=lambda i: -hull.facets_area[i])[:top_n]
    best = None
    for i in cands:
        n = hull.facets_normal[i]; T = trimesh.geometry.align_vectors(n, [0, 0, -1])
        mm = mesh.copy(); mm.apply_transform(T); T[2, 3] -= mm.bounds[0][2]; mm.apply_translation([0, 0, -mm.bounds[0][2]])
        ext = mm.extents
        if ext[0] > SAFE_VOLUME[0] or ext[1] > SAFE_VOLUME[1] or ext[2] > SAFE_VOLUME[2]: continue
        st, fl, contact = _score(mm)
        if contact < 25: continue
        key = st + 0.15*fl - 0.02*contact
        if best is None or key < best[0]: best = (key, T, st, fl, contact)
    if best is None: raise RuntimeError("no printable orientation")
    return best[1], best[2], best[3], best[4]

# ---------- export ----------
def _mesh_xml(m, oid, name, cidx):
    vs = "".join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in m.vertices)
    ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    return f'<object id="{oid}" name="{name}" type="model" pid="1" pindex="{cidx}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>'

def write_3mf_components(path, placed):
    """placed: [(piece_name, [(label, hex, trimesh)], (tx, ty))]. One parent object per piece with component sub-objects (one per colour)."""
    cols = sorted({c for _, bs, _ in placed for _, c, _ in bs}); cidx = {c: i for i, c in enumerate(cols)}
    objs, build, oid = [], [], 2
    for name, bs, (tx, ty) in placed:
        comp_ids = []
        for lab, col, m in bs:
            objs.append(_mesh_xml(m, oid, f"{name}__{lab}", cidx[col])); comp_ids.append(oid); oid += 1
        comps = "".join(f'<component objectid="{i}"/>' for i in comp_ids)
        objs.append(f'<object id="{oid}" name="{name}" type="model"><components>{comps}</components></object>')
        build.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {tx:.3f} {ty:.3f} 0"/>'); oid += 1
    mats = "".join(f'<base name="{c}" displaycolor="{c}"/>' for c in cols)
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources><basematerials id="1">{mats}</basematerials>{"".join(objs)}</resources><build>{"".join(build)}</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)
