"""PERSONAL USE ONLY - mash-up figure for the owner's kids. Do not sell or post. Original geometry, no official models used.
Green hedgehog with swept-back quills, smirk, Santa hat, red shoes. Single multi-colour figure, ~123 mm tall, no supports intended."""
import sys, numpy as np, manifold3d as m3; sys.path.insert(0, "lib")
from printkit import *
E = ellipsoid
GREEN, CREAM, WHITE, RED, BLACK = "#3FAE49", "#F2E3B3", "#FFFFFF", "#D32F2F", "#111111"

def quill(az, length, rbase, elev, z):
    c = m3.Manifold.cylinder(length, rbase, 0.0, 32)
    c = c.rotate([-(90-elev), 0, 0]).translate([0, 13, z]).rotate([0, 0, az])
    return c

def efrust(cx, cy, z0, h, rx0, ry0, rx1, ry1, seg=64):
    """Elliptical frustum (radius rx0,ry0 at z0 -> rx1,ry1 at z0+h)."""
    return m3.Manifold.cylinder(h, 1.0, 1.0*0 + (1.0 if False else 1.0), seg) if False else \
        m3.Manifold.extrude(m3.CrossSection.circle(1.0, seg), h, 0, 0.0, [rx1/rx0, ry1/ry0]).scale([rx0, ry0, 1]).translate([cx, cy, z0])

def build():
    base = cyl(40, 4, 0, 96)
    # shoes: dome (upper half of ellipsoid) standing on the base -> no overhang
    shoes = [E(sx*10, -15, 4, 9.5, 12.5, 10).trim_by_plane([0, 0, 1], 4) for sx in (-1, 1)]
    # body: column that narrows upward (never widens upward) + dome on top
    body = union(efrust(0, 0, 4, 18, 23, 17, 19, 15), efrust(0, 0, 22, 18, 19, 15, 19, 15), E(0, 0, 40, 19, 15, 19).trim_by_plane([0, 0, 1], 40))
    belly = union(efrust(0, -7, 8, 30, 12, 7.5, 13, 8.5), E(0, -7, 38, 13, 8.5, 12).trim_by_plane([0, 0, 1], 38))
    arms, hands = [], []
    for sx in (-1, 1):                       # arm slopes outward-down (21 deg from vertical) to a capsule hand standing on the base
        p0, p1 = np.array([sx*17, 0, 47.0]), np.array([sx*30, 0, 14.0]); d = p0 - p1; L = float(np.linalg.norm(d))
        th = float(np.degrees(np.arctan2(d[0], d[2])))
        arms.append(m3.Manifold.cylinder(L, 5.6, 5.6, 40).rotate([0, th, 0]).translate(p1.tolist()))
        arms.append(E(*p0, 7.0, 7.0, 7.0, 32))
        hands.append(union(cyl(6.3, 10, 4, 40).translate([sx*30, 0, 0]), E(sx*30, 0, 14, 6.3, 6.3, 6.3, 40)))
    # head: 45-degree 'cheek' skirt widening up from the neck + dome above -> no chin overhang
    head = union(efrust(0, 0, 54, 12, 12, 9.5, 24, 21), E(0, 0, 66, 24, 21, 28).trim_by_plane([0, 0, 1], 66))
    muzzle = union(efrust(0, -17, 55, 9, 4, 1.5, 12, 8), E(0, -17, 64, 12, 8, 8).trim_by_plane([0, 0, 1], 64))
    nose = E(0, -24.2, 68.5, 3.4, 2.6, 2.6)
    eyes = [E(sx*7.8, -17, 77, 6.4, 4.2, 8.2) for sx in (-1, 1)]
    pupils = [E(sx*6.2, -20.5, 77, 2.7, 1.6, 3.4) for sx in (-1, 1)]
    smile = []
    for x in np.linspace(-7, 7, 29):
        z = 62.2 + 0.07*x*x + 0.22*x       # smirk: right side curls higher
        t = 1 - (x/12)**2 - ((z-66)/9)**2
        y = -17 - 8*np.sqrt(max(t, 0.0)) + 0.2
        smile.append(E(x, y, z, 1.0, 1.0, 1.0, 16))
    quills = [quill(a, l, r, 62, z) for a, l, r, z in [(-50, 26, 7, 68), (-25, 31, 8, 72), (0, 34, 8.5, 76), (25, 31, 8, 72), (50, 26, 7, 68)]]
    brim = union(frustum(14, 21.5, 7.5, 86, 64), cyl(21.5, 3, 93.5, 64), frustum(21.5, 18, 3, 96.5, 64))
    hat = frustum(17.5, 5.5, 24, 96.5, 64)
    pom = E(0, 0, 122, 6.5, 6.5, 6.5)

    return tile_priority([
        ("pupils_nose_mouth", BLACK, union(*pupils, nose, *smile)),
        ("white_eyes_gloves_trim_base", WHITE, union(*eyes, *hands, brim, pom, base)),
        ("cream_muzzle_belly", CREAM, union(muzzle, belly)),
        ("red_hat_shoes", RED, union(hat, *shoes)),
        ("green_body_head_quills", GREEN, union(body, *arms, head, *quills)),
    ])

def make_parts():
    named = build()
    zmin = min(to_trimesh(m).bounds[0][2] for _, _, m in named)
    return [FigurePart(n, m, c, zmin) for n, c, m in named]

def audit(parts):
    import trimesh; from audit import overhangs
    ok = True
    whole = trimesh.util.concatenate([p.mesh for p in parts]); merged = trimesh.Trimesh(whole.vertices, whole.faces, process=True)
    for p in parts:
        w = p.mesh.is_watertight; v = p.mesh.volume > 0; ok &= bool(w and v)
        print(f"  {p.name:<30} {p.mesh.extents.round(1)}  vol {p.mesh.volume/1000:6.1f} cm3  watertight={w}")
    # no overlap between colours: sum of volumes should equal volume of union
    from manifold3d import Manifold, Mesh
    mans = [Manifold(Mesh(vert_properties=np.asarray(p.mesh.vertices, dtype=np.float32), tri_verts=np.asarray(p.mesh.faces, dtype=np.uint32))) for p in parts]
    u = mans[0]
    for m in mans[1:]: u = u + m
    vs = sum(p.mesh.volume for p in parts); vu = u.volume()
    print(f"  overlap check: sum of parts {vs/1000:.2f} cm3 vs union {vu/1000:.2f} cm3 -> overlap {abs(vs-vu):.1f} mm3"); ok &= abs(vs - vu) < 15
    um = to_trimesh(u)
    st, fl, hs = overhangs(um, 45, 0.3)
    print(f"  WHOLE FIGURE steep overhang {st:.1f} mm2; flat bridges {fl:.1f} mm2 at z={hs}; extents {um.extents.round(1)}")
    ok &= (st < 60) and um.extents[0] <= SAFE_VOLUME[0] and um.extents[1] <= SAFE_VOLUME[1] and um.extents[2] <= SAFE_VOLUME[2]
    return ok, um

if __name__ == "__main__":
    parts = make_parts(); ok, um = audit(parts)
    # where are the steep faces?
    n = um.face_normals; tri = um.vertices[um.faces]; steep = (tri[:,:,2].min(1) > 0.3) & (n[:,2] < -0.7071) & (n[:,2] > -0.999)
    if steep.any():
        c = um.triangles_center[steep]; a = um.area_faces[steep]
        for lo in range(0, 130, 10):
            sel = (c[:,2] >= lo) & (c[:,2] < lo+10)
            if a[sel].sum() > 3: print(f"     steep area z {lo}-{lo+10}: {a[sel].sum():6.1f} mm2  centre xy {np.average(c[sel][:, :2], axis=0, weights=a[sel]).round(0)}")
    export_assembled("green_hedgehog_santa", parts, "personal_use_only/output/green_hedgehog_santa")
    print("ALL CHECKS PASSED" if ok else "CHECKS FAILED - DO NOT PRINT")
