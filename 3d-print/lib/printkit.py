"""Small toolkit: build solids (manifold3d), validate for printing, export STL + coloured 3MF."""
import zipfile, numpy as np, trimesh, manifold3d as m3

# Plate 250x250. Usable XY = plate minus edge keep-out; Z kept <=245 (both printers ~256+).
# NB: X2D dual-nozzle prints are limited to 235.5 mm in X, so parts wider than that need single-nozzle.
PLATE = 250.0           # bed is 250 x 250 mm
EDGE = 6.0              # keep-out from bed edge (skirt/purge)
SAFE_VOLUME = (PLATE-2*EDGE, PLATE-2*EDGE, 245.0)
NOZZLE = 0.4
MIN_WALL = 0.8          # 2 perimeters @0.4
MIN_FEATURE = 1.0
FIT_CLEARANCE = 0.2     # per side, peg/socket, for FDM

SEG = 96
def cyl(r, h, z0=0, seg=SEG): return m3.Manifold.cylinder(h, r, r, seg).translate([0, 0, z0])
def frustum(r0, r1, h, z0=0, seg=SEG): return m3.Manifold.cylinder(h, r0, r1, seg).translate([0, 0, z0])
def box(x, y, z, center=True):
    return m3.Manifold.cube([x, y, z], center).translate([0, 0, z/2 if center else 0])
def sphere(r, seg=SEG): return m3.Manifold.sphere(r, seg)
def union(*ms):
    out = ms[0]
    for m in ms[1:]: out = out + m
    return out

def to_trimesh(man):
    mesh = man.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)   # process=True silently drops zero-area triangles and can open tiny holes

class Part:
    def __init__(self, name, man, color, rotate_for_print=None):
        self.name, self.color = name, color
        m = to_trimesh(man)
        if rotate_for_print is not None:
            m.apply_transform(rotate_for_print)
        m.apply_translation([0, 0, -m.bounds[0][2]])   # sit on bed, z=0
        self.mesh = m

def validate(parts, volume=SAFE_VOLUME):
    ok = True; rep = []
    for p in parts:
        m = p.mesh; ext = m.extents
        checks = {
            "watertight": m.is_watertight,
            "consistent_winding": m.is_winding_consistent,
            "positive_volume": m.volume > 0,
            "fits_build_volume": all(e <= v for e, v in zip(sorted(ext), sorted(volume))) and ext[0] <= volume[0] and ext[1] <= volume[1] and ext[2] <= volume[2],
            "on_bed(z=0)": abs(m.bounds[0][2]) < 1e-6,
            "single_body": len(m.split(only_watertight=False)) == 1,
        }
        # flat-bottom adhesion: area of faces lying on z=0
        low = m.faces[np.all(m.vertices[m.faces][:, :, 2] < 1e-4, axis=1)]
        bed_area = float(m.area_faces[np.all(m.vertices[m.faces][:, :, 2] < 1e-4, axis=1)].sum())
        checks["bed_contact>=50mm2"] = bed_area >= 50
        bad = [k for k, v in checks.items() if not v]
        ok &= not bad
        rep.append(f"  {p.name:<22} {ext[0]:6.1f}x{ext[1]:6.1f}x{ext[2]:6.1f} mm  vol {m.volume/1000:7.2f} cm3  bed {bed_area:6.0f} mm2  {'OK' if not bad else 'FAIL: '+', '.join(bad)}")
    print("\n".join(rep)); return ok

def pack_plates(parts, gap=6):
    """Shelf-pack parts onto PLATE x PLATE plates (largest first). Returns [[(part,x,y),...],...] with x,y = min corner."""
    usable = PLATE - 2*EDGE; plates = []
    for p in sorted(parts, key=lambda p: -p.mesh.extents[1]):
        w, d = p.mesh.extents[0], p.mesh.extents[1]; placed = False
        for pl in plates:
            for row in pl["rows"]:
                if row["x"] + w <= usable and d <= row["h"]:
                    pl["items"].append((p, row["x"], row["y"])); row["x"] += w + gap; placed = True; break
            if placed: break
            if pl["y"] + d <= usable:
                pl["rows"].append({"x": w + gap, "y": pl["y"], "h": d}); pl["items"].append((p, 0, pl["y"])); pl["y"] += d + gap; placed = True; break
        if not placed: plates.append({"rows": [{"x": w + gap, "y": 0, "h": d}], "items": [(p, 0, 0)], "y": d + gap})
    return [pl["items"] for pl in plates]

def export(design, parts, outdir):
    import os; os.makedirs(f"{outdir}/stl", exist_ok=True)
    for p in parts: p.mesh.export(f"{outdir}/stl/{p.name}.stl")
    plates = pack_plates(parts)
    for n, items in enumerate(plates, 1):
        export_3mf(items, f"{outdir}/{design}_plate{n}of{len(plates)}.3mf")
        print(f"  plate {n}/{len(plates)}: " + ", ".join(p.name for p, _, _ in items))

def export_3mf(items, path):
    """One 3MF per plate, one object per part (mm), each with a base colour; positions are plate coords (centred on 250 bed)."""
    cols = sorted({p.color for p, _, _ in items}); cidx = {c: i for i, c in enumerate(cols)}
    maxx = max(x + p.mesh.extents[0] for p, x, y in items); maxy = max(y + p.mesh.extents[1] for p, x, y in items)
    ox, oy = (PLATE - maxx) / 2, (PLATE - maxy) / 2
    objs, build = [], []
    for i, (p, x, y) in enumerate(items, start=2):
        m = p.mesh; v, f = m.vertices, m.faces
        vs = "".join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
        objs.append(f'<object id="{i}" name="{p.name}" type="model" pid="1" pindex="{cidx[p.color]}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
        tx, ty = ox + x - m.bounds[0][0], oy + y - m.bounds[0][1]
        build.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {tx:.3f} {ty:.3f} 0"/>')
    mats = "".join(f'<base name="{c}" displaycolor="{c}"/>' for c in cols)
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources><basematerials id="1">{mats}</basematerials>{"".join(objs)}</resources><build>{"".join(build)}</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)

# ---------- multi-colour single figure (parts stay in ONE shared coordinate frame) ----------
def ellipsoid(cx, cy, cz, rx, ry, rz, seg=48):
    return m3.Manifold.sphere(1.0, seg).scale([rx, ry, rz]).translate([cx, cy, cz])

def tile_priority(named):
    """named: list of (name, color, manifold) highest priority first. Each part has the higher-priority ones subtracted,
    so colours tile with NO overlapping volume (avoids double extrusion / ambiguous colour in the slicer)."""
    out, taken = [], None
    for name, color, man in named:
        solid = man if taken is None else man - taken
        taken = man if taken is None else taken + man
        out.append((name, color, solid))
    return out

class FigurePart:
    """Same interface as Part but keeps the shared assembled position (only the whole figure is dropped to z=0)."""
    def __init__(self, name, man, color, zshift):
        self.name, self.color = name, color
        self.mesh = to_trimesh(man); self.mesh.apply_translation([0, 0, -zshift])

def export_assembled(design, parts, outdir):
    import os; os.makedirs(f"{outdir}/stl_assembled_frame", exist_ok=True)
    for p in parts: p.mesh.export(f"{outdir}/stl_assembled_frame/{p.name}.stl")
    allv = np.vstack([p.mesh.vertices for p in parts]); lo, hi = allv.min(0), allv.max(0)
    tx, ty = PLATE/2 - (lo[0]+hi[0])/2, PLATE/2 - (lo[1]+hi[1])/2
    cols = sorted({p.color for p in parts}); cidx = {c: i for i, c in enumerate(cols)}
    objs, build = [], []
    for i, p in enumerate(parts, start=2):
        v, f = p.mesh.vertices, p.mesh.faces
        vs = "".join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
        objs.append(f'<object id="{i}" name="{p.name}" type="model" pid="1" pindex="{cidx[p.color]}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
        build.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {tx:.3f} {ty:.3f} 0"/>')
    mats = "".join(f'<base name="{c}" displaycolor="{c}"/>' for c in cols)
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources><basematerials id="1">{mats}</basematerials>{"".join(objs)}</resources><build>{"".join(build)}</build></model>')
    with zipfile.ZipFile(f"{outdir}/{design}.3mf", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)
