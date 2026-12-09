# Whole-map refinement: DrL over all articles at once, seeded from the continent layout (layout3.py),
# using DrL's low-temperature "refine" schedule so continents keep their places but borders and bridges settle.
# Usage: python layout4.py <out.bin> [preview.png] [seed_scale]
import os, sys, time
import numpy as np, igraph as ig
OUT = os.path.join('..', 'wikimap_site', 'data')
z = np.load('raw/_lay_graph.npz'); N = int(z['N']); ua, ub, w = z['ua'], z['ub'], z['cnt'].astype(float)
cm = np.fromfile(os.path.join(OUT, 'comm.bin'), dtype='<u2'); on = cm != 65535
seed = np.fromfile(os.path.join(OUT, 'xy.bin'), dtype='<f4').reshape(-1, 2).astype(float)
idx = np.where(on)[0]; loc = np.full(N, -1); loc[idx] = np.arange(len(idx))
m = on[ua] & on[ub]
g = ig.Graph(n=len(idx), edges=np.stack([loc[ua[m]], loc[ub[m]]], 1).tolist()); g.es['weight'] = w[m].tolist()
SC = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
S = (seed[idx] - 500) * SC
t = time.time()
L = np.array(g.layout_drl(weights='weight', seed=S.tolist(), options='refine').coords)
print('drl refine', round(time.time() - t), 's', 'seed range', np.ptp(S, 0), 'out range', np.ptp(L, 0), flush=True)
lo = np.percentile(L, .05, 0); hi = np.percentile(L, 99.95, 0)
L = np.clip(L, lo, hi); L = (L - lo) * (1000 / (hi - lo).max())
xy = np.full((N, 2), np.nan); xy[idx] = L
xy.astype('<f4').tofile(sys.argv[1])
if len(sys.argv) > 2:
    from PIL import Image
    W = 1400; img = np.zeros((W, W, 3))
    PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in ['#4e9af1', '#f15b5b', '#f1c04e', '#5bd18b', '#b77cf2', '#f18f4e', '#4ed6d6', '#f16fb5', '#9ad14e', '#8f9df1', '#d1a84e', '#4ef1a3']], float)
    p = (L / 1000 * (W - 1)).astype(int); col = PAL[cm[idx] % len(PAL)]
    np.add.at(img, (p[:, 1], p[:, 0]), col * 0.9)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(sys.argv[2])
