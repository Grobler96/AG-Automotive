"""Lopsided Mischief Tree - original tabletop tree, 5 parts, stacks on a central peg.
Tiers print wide-end DOWN (flat bottom). Peg on top of each piece, socket in underside of the next."""
import sys, numpy as np, manifold3d as m3; sys.path.insert(0, "lib")
from printkit import *

PEG_R, PEG_H, CL = 5.0, 12.0, FIT_CLEARANCE
SOCK_R, SOCK_D = PEG_R + CL, PEG_H + 0.6          # socket slightly deeper so parts seat fully
def socket(z0=0): return cyl(SOCK_R, SOCK_D, z0, 64)
def peg(z0):       return cyl(PEG_R, PEG_H, z0, 64) + frustum(PEG_R, PEG_R-0.6, 0.0001, z0+PEG_H, 64) if False else cyl(PEG_R, PEG_H, z0, 64)

def tier(r_bot, r_top, h, tilt_nub=True):
    body = frustum(r_bot, r_top, h) - socket(0)           # hollow socket from below
    # scalloped 'branch' skirt: ring of rounded lumps around the bottom edge, gives a wonky hand-made look
    lumps = [sphere(h*0.32, 32).translate([np.cos(a)*(r_bot-h*0.1), np.sin(a)*(r_bot-h*0.1), h*0.32]) for a in np.linspace(0, 2*np.pi, 9, endpoint=False)]
    body = union(body, *lumps) - socket(0)
    body = body.trim_by_plane([0,0,1], 0)                 # keep nothing below z=0
    return body + cyl(PEG_R, PEG_H, h - 0.01, 64)         # peg overlaps body slightly -> single solid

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

if __name__ == "__main__":
    ok = validate(parts)

    print(f"  assembled height ≈ {14+50+45+40+18 - 4*(PEG_H-0.6):.0f} mm, peg {PEG_R*2:.1f} mm in socket {SOCK_R*2:.1f} mm (clearance {CL} mm/side)")
    export("lopsided_mischief_tree", parts, "output/lopsided_mischief_tree"); print("OK" if ok else "VALIDATION FAILED")
