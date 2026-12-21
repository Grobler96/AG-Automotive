import sys, io, contextlib; sys.path.insert(0,'lib'); sys.path.insert(0,'personal_use_only/designs')
import numpy as np; from PIL import Image
import green_hedgehog_runner as G; from printkit import to_trimesh; from render import render
with contextlib.redirect_stdout(io.StringIO()): pieces,items,oriented,asm,ok = G.main("personal_use_only/output/green_hedgehog_runner")
class O: pass
objs=[]
for n,l,c,m in asm: o=O(); o.mesh=to_trimesh(m); o.color=c; objs.append(o)
Image.fromarray(np.hstack([render(objs,az,12,520) for az in (0,40,90,150)])).save('personal_use_only/output/preview_runner_assembled.png')
# close-up of the head from the front
head=[o for (n,l,c,m),o in zip(asm,objs) if n.startswith('head') or n.startswith('hat')]
Image.fromarray(np.hstack([render(head,az,8,520) for az in (0,25,-25)])).save('personal_use_only/output/preview_runner_head.png'); print('ok')
