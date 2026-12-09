"""Independent audit, run AFTER build. Checks the real geometry, not the numbers we meant to put in."""
import numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union

def overhangs(mesh, max_angle=45.0, min_z=0.3):
    """Downward-facing area (above the bed) whose slope from vertical exceeds max_angle.
    Vertical wall: n_z=0. Flat ceiling: n_z=-1. Overhang angle from vertical = asin(-n_z).
    Returns (steep_area, flat_bridge_area, flat_bridge_heights)."""
    n, tri = mesh.face_normals, mesh.vertices[mesh.faces]
    zmin = tri[:, :, 2].min(axis=1); above = zmin > min_z
    flat = above & (n[:, 2] < -0.999)
    steep = above & ~flat & (n[:, 2] < -np.sin(np.radians(max_angle)))
    return float(mesh.area_faces[steep].sum()), float(mesh.area_faces[flat].sum()), sorted({round(float(z), 1) for z in zmin[flat]})

def thin_features(mesh, min_w=0.8, step=1.0):
    """Slice every `step` mm; erode+dilate by min_w/2. Returns list of (z, lost_area_mm2) where features thinner than min_w vanish."""
    out = []
    for z in np.arange(step/2, mesh.extents[2], step):
        sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sec is None: continue
        polys = [Polygon(p) for p in sec.to_planar()[0].polygons_closed if p is not None]
        shape = unary_union([p for p in polys if p.is_valid and p.area > 0]) if polys else None
        if shape is None: continue
        # to_planar may differ per section; area-based check is frame independent
        opened = shape.buffer(-min_w/2).buffer(min_w/2)
        lost = shape.area - opened.area
        if lost > 0.5: out.append((round(float(z), 1), round(float(lost), 1)))
    return out

def interference(a, b, engine="manifold"):
    """Overlap volume (mm3) between two meshes in assembled position."""
    try: i = a.intersection(b, engine=engine)
    except Exception as e: return f"error: {e}"
    return 0.0 if i.is_empty else float(i.volume)
