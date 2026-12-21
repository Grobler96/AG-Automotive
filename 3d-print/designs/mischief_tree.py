"""Lopsided Mischief Tree - original tabletop tree, 5 parts, stacks on a central peg.
Tiers print wide-end DOWN (flat bottom). Peg on top of each piece, socket in underside of the next."""
import sys, numpy as np, manifold3d as m3; sys.path.insert(0, "lib")
from printkit import *

PEG_R, PEG_H, CL = 5.0, 12.0, FIT_CLEARANCE
SOCK_R, SOCK_D = PEG_R + CL, PEG_H + 0.6          # socket slightly deeper so parts seat fully
def socket(z0=0): return cyl(SOCK_R, SOCK_D, z0, 64)

def tier(r_bot, r_top, h, tilt_nub=True):
    body = frustum(r_bot, r_top, h)
    # scalloped 'branch' lumps around the bottom edge. Clipped by an outward cone that grows 0.9 mm per mm of height
    # (<=42 deg from vertical) so NO surface overhangs more than 45 deg -> prints without supports.
    lumps = [sphere(h*0.32, 32).translate([np.cos(a)*(r_bot-h*0.1), np.sin(a)*(r_bot-h*0.1), h*0.32]) for a in np.linspace(0, 2*np.pi, 9, endpoint=False)]
    envelope = frustum(r_bot - 6, r_bot - 6 + 0.9*h, h)
    body = union(body, m3.Manifold.batch_boolean([union(*lumps), envelope], m3.OpType.Intersect))
    body = body - socket(0)
    body = body.trim_by_plane([0,0,1], 0)
    return body + cyl(PEG_R, PEG_H, h - 0.01, 64)

base  = Part("tree_1_base",   cyl(68, 14) - socket(0) + cyl(PEG_R, PEG_H, 13.99, 64) , "#6B4226")
t1    = Part("tree_2_tier_low",  tier(52, 30, 50), "#1E8A3A")
t2    = Part("tree_3_tier_mid",  tier(38, 20, 45), "#2FA84F")
t3    = Part("tree_4_tier_top",  tier(26, 8, 40),  "#43C463")
# star: 5-point extruded star, flat on bed, socket underneath
pts = []
for i in range(10):
    a = np.pi/2 + i*np.pi/5; r = 22 if i % 2 == 0 else 9.5
    pts.append([r*np.cos(a), r*np.sin(a)])
star_body = m3.Manifold.extrude(m3.CrossSection([pts]), 18) - socket(0)
star = Part("tree_5_star", star_body, "#FFC83D")
parts = [base, t1, t2, t3, star]

# assembled z of each part's bottom (each piece rests flat on the top face of the one below; pegs sit inside sockets)
ASSEMBLY_Z = {"tree_1_base": 0, "tree_2_tier_low": 14, "tree_3_tier_mid": 64, "tree_4_tier_top": 109, "tree_5_star": 149}

def audit():
    import trimesh; from audit import overhangs, thin_features, interference
    ok = True
    for p in parts:
        st, fl, _ = overhangs(p.mesh); thin = thin_features(p.mesh); good = st < 10
        print(f"  audit {p.name:<18} steep-overhang {st:5.1f} mm2 {'OK' if good else 'FAIL'}; bridges {fl:4.0f} mm2 (10 mm span ok); thin spots {thin or 'none'}"); ok &= good
    A = {p.name: p.mesh.copy().apply_translation([0, 0, ASSEMBLY_Z[p.name]]) for p in parts}; n = list(ASSEMBLY_Z)
    for a, b in zip(n, n[1:]):
        v = interference(A[a], A[b]); print(f"  fit   {a} -> {b}: overlap {v} mm3 {'OK' if v == 0 else 'FAIL'}"); ok &= (v == 0)
    top = max(m.bounds[1][2] for m in A.values()); print(f"  assembled height {top:.0f} mm"); return ok

def fit_coupon():
    """Cheap test (~4 g): block with 5 sockets of different clearance + 1 peg. Find the tightest clearance that slides in by hand."""
    cls = [0.10, 0.15, 0.20, 0.25, 0.30]
    blk = box(5*20 + 6, 26, 8, center=False)
    # sockets open DOWNWARD (face on the bed, ceiling bridged) exactly like the real tree parts
    for i, c in enumerate(cls): blk = blk - cyl(PEG_R + c, 6, 0, 64).translate([13 + i*20, 13, 0])
    return [Part("fit_coupon_block", blk, "#999999"), Part("fit_coupon_peg", cyl(PEG_R, 5, 0, 64) + cyl(7, 2, 0, 64), "#999999")]

if __name__ == "__main__":
    ok = validate(parts) & audit()
    export("lopsided_mischief_tree", parts, "output/lopsided_mischief_tree")
    fc = fit_coupon(); ok &= validate(fc); export("fit_coupon", fc, "output/fit_coupon")
    print("ALL CHECKS PASSED" if ok else "CHECKS FAILED - DO NOT PRINT")
