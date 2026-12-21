"""Tiny numpy z-buffer renderer for sanity-checking shape (no GPU/GL needed)."""
import numpy as np
from PIL import Image
def render(parts, azim, elev, size=520, bg=(246,246,246)):
    allv = np.vstack([p.mesh.vertices for p in parts]); c = (allv.max(0)+allv.min(0))/2; r = (allv.max(0)-allv.min(0)).max()/2*1.08
    a, e = np.radians(azim), np.radians(elev)
    Rz = np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]); Rx = np.array([[1,0,0],[0,np.cos(e),-np.sin(e)],[0,np.sin(e),np.cos(e)]])
    R = Rx @ Rz
    img = np.full((size,size,3), bg, np.uint8); zb = np.full((size,size), -1e9)
    L = np.array([0.35,-0.55,0.75]); L/=np.linalg.norm(L)
    for p in parts:
        col = np.array([int(p.color[i:i+2],16) for i in (1,3,5)], float)
        v = (p.mesh.vertices - c) @ R.T; n = p.mesh.face_normals @ R.T
        sh = np.clip(0.35 + 0.65*np.abs(n @ (R@L)) ,0,1)
        px = (v[:,0]/r*0.5+0.5)*(size-1); py = (1-(v[:,2]/r*0.5+0.5))*(size-1); depth = -v[:,1]  # camera looks along +y after rotation; nearer = smaller y
        for f, s_, nn in zip(p.mesh.faces, sh, n):
            if nn[1] > 0.0: continue       # back-facing
            xs, ys, zs = px[f], py[f], depth[f]
            x0, x1 = int(max(xs.min(),0)), int(min(xs.max(), size-1)); y0, y1 = int(max(ys.min(),0)), int(min(ys.max(), size-1))
            if x1<x0 or y1<y0: continue
            gx, gy = np.meshgrid(np.arange(x0,x1+1), np.arange(y0,y1+1))
            d = (ys[1]-ys[2])*(xs[0]-xs[2])+(xs[2]-xs[1])*(ys[0]-ys[2])
            if abs(d) < 1e-9: continue
            w0 = ((ys[1]-ys[2])*(gx-xs[2])+(xs[2]-xs[1])*(gy-ys[2]))/d; w1 = ((ys[2]-ys[0])*(gx-xs[2])+(xs[0]-xs[2])*(gy-ys[2]))/d; w2 = 1-w0-w1
            m = (w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)
            z = w0*zs[0]+w1*zs[1]+w2*zs[2]
            sub = zb[y0:y1+1, x0:x1+1]; upd = m & (z > sub)
            sub[upd] = z[upd]; img[y0:y1+1, x0:x1+1][upd] = (col*s_).astype(np.uint8)
    return img
