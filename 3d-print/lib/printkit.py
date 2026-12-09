"""Small toolkit: build solids (manifold3d), validate for printing, export STL + coloured 3MF."""
import zipfile, numpy as np, trimesh, manifold3d as m3

# Conservative usable volume (mm) common to BOTH printers (X2D dual-nozzle 235.5x256x256, P3C ~256^3),
# minus margin for purge/wipe areas and skirt.
SAFE_VOLUME = (225.0, 245.0, 245.0)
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
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)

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

def export(design, parts, outdir, layout_gap=8):
    import os; os.makedirs(f"{outdir}/stl", exist_ok=True)
    for p in parts: p.mesh.export(f"{outdir}/stl/{p.name}.stl")
    export_3mf(parts, f"{outdir}/{design}.3mf", layout_gap)

def export_3mf(parts, path, gap=8):
    """One 3MF, one object per part (mm units), each with its own base colour; laid out in a row on the bed."""
    cols = sorted({p.color for p in parts}); cidx = {c: i for i, c in enumerate(cols)}
    objs, items, x = [], [], 0.0
    for i, p in enumerate(parts, start=2):
        m = p.mesh; v, f = m.vertices, m.faces
        vs = "".join(f'<vertex x="{a:.5f}" y="{b:.5f}" z="{c:.5f}"/>' for a, b, c in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
        objs.append(f'<object id="{i}" name="{p.name}" type="model" pid="1" pindex="{cidx[p.color]}"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
        cx = x - m.bounds[0][0]; cy = -(m.bounds[0][1] + m.bounds[1][1]) / 2
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {cx+0:.3f} {cy:.3f} 0"/>'); x += m.extents[0] + gap
    shift = (125 - (x - gap) / 2)   # centre row on a ~250mm bed
    items = [it.replace('transform="1 0 0 0 1 0 0 0 1 ', 'transform="1 0 0 0 1 0 0 0 1 ') for it in items]
    mats = "".join(f'<base name="{c}" displaycolor="{c}"/>' for c in cols)
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources><basematerials id="1">{mats}</basematerials>{"".join(objs)}</resources><build>{"".join(items)}</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)
