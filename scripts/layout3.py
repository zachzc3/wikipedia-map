# Better layout for the Wikipedia map, keeping the same communities (comm.bin) and only rewriting xy.bin.
# 1. split every community into sub-clusters (Leiden on its own subgraph)
# 2. lay out the graph of sub-clusters (related clusters close), then push discs apart so they tile the frame
# 3. lay out each sub-cluster's articles inside its disc, then smooth across cluster borders
# Usage: python layout3.py [preview.png]
import json, os, sys, time
import numpy as np, igraph as ig
OUT = os.path.join('..', 'wikimap_site', 'data')
CACHE = 'raw/_lay_graph.npz'
if not os.path.exists(CACHE):
    src = open('graph2.py', encoding='utf-8').read()
    exec(src.split('h = g.subgraph(giant)')[0])  # edge filtering + sparsify from graph2 -> N, ua, ub, cnt, giant
    np.savez(CACHE, N=N, ua=ua, ub=ub, cnt=cnt)
z = np.load(CACHE); N = int(z['N']); ua, ub, cnt = z['ua'], z['ub'], z['cnt'].astype(float)
cm = np.fromfile(os.path.join(OUT, 'comm.bin'), dtype='<u2')
on = cm != 65535
print(N, 'articles', int(on.sum()), 'placed', len(ua), 'links', flush=True)
e_on = on[ua] & on[ub]; ua, ub, w = ua[e_on], ub[e_on], cnt[e_on]
rng = np.random.default_rng(1)

# ---- 1. each community gets its own layout (DrL on its own links), squashed to a disc of area ~ size
t = time.time()
C = int(cm[on].max()) + 1; size = np.bincount(cm[on], minlength=C)
R = np.sqrt(size / np.pi)
same = cm[ua] == cm[ub]
local = np.full((N, 2), np.nan)
for c in range(C):
    idx = np.where(cm == c)[0]
    loc = np.full(N, -1); loc[idx] = np.arange(len(idx))
    m = same & (cm[ua] == c)
    g = ig.Graph(n=len(idx), edges=np.stack([loc[ua[m]], loc[ub[m]]], 1).tolist()); g.es['weight'] = w[m].tolist()
    L = np.array(g.layout_drl(weights='weight').coords) if len(idx) > 50 else np.array(g.layout_fruchterman_reingold(weights='weight').coords)
    L -= np.median(L, 0)
    r = np.sqrt((L ** 2).sum(1)) + 1e-9; r90 = np.percentile(r, 85)
    L = L / r90 * R[c]                      # 85% of articles inside the disc
    r = np.sqrt((L ** 2).sum(1)) + 1e-9
    L *= (np.tanh(r / (1.25 * R[c])) * 1.25 * R[c] / r)[:, None]   # stragglers squashed toward the rim, not flung out
    local[idx] = L
print('community layouts', C, round(time.time() - t), 's', flush=True)

# ---- 2. arrange communities: related ones close, discs packed into a wide rounded frame
ca, cb = cm[ua], cm[ub]; d = ca != cb
cw = np.zeros((C, C)); np.add.at(cw, (ca[d], cb[d]), w[d]); cw = cw + cw.T
cs = cw / np.sqrt(np.outer(size, size))
iu = np.triu_indices(C, 1); sel = cs[iu] > np.percentile(cs[iu], 70)
cg = ig.Graph(n=C, edges=np.stack([iu[0][sel], iu[1][sel]], 1).tolist()); cg.es['weight'] = (cs[iu][sel] / cs[iu][sel].mean()).tolist()
P = np.array(cg.layout_fruchterman_reingold(weights='weight', niter=5000).coords)
P -= P.mean(0); P = P / np.abs(P).max() * np.sqrt(size.sum()) * 0.6
ASP = 1.35
for it in range(4000):
    D = P[:, None, :] - P[None, :, :]; dist = np.sqrt((D ** 2).sum(-1)) + 1e-9
    ov = np.clip((R[:, None] + R[None, :]) * 1.02 - dist, 0, None); np.fill_diagonal(ov, 0)
    share = size[None, :] / (size[:, None] + size[None, :])
    push = (D / dist[..., None] * (ov * share)[..., None]).sum(1)
    # attraction along strong links keeps neighbours touching
    att = ((-D) * (cs / cs.max())[..., None]).sum(1) * 0.002
    q = P / [ASP, 1]
    P += push * 0.6 + att - q * [ASP, 1] * 0.003
    if it % 1000 == 0: print(' pack', it, round(float(ov.sum()), 1), flush=True)
xy = np.full((N, 2), np.nan)
xy[on] = P[cm[on]] + local[on]
# smoothing: nudge each article toward its linked articles (blurs disc borders, pulls bridges into place)
deg = np.bincount(ua, w, N) + np.bincount(ub, w, N)
for it in range(3):
    sx = np.zeros((N, 2))
    np.add.at(sx, ua, xy[ub] * w[:, None]); np.add.at(sx, ub, xy[ua] * w[:, None])
    nb = sx / np.maximum(deg, 1e-9)[:, None]
    has = on & (deg > 0)
    xy[has] = xy[has] * 0.9 + nb[has] * 0.1
xy[on] += rng.normal(0, 0.3, (int(on.sum()), 2))
lo = np.nanpercentile(xy, .05, 0); hi = np.nanpercentile(xy, 99.95, 0)
xy = np.clip(xy, lo, hi); sc = 1000 / (hi - lo).max(); xy = (xy - lo) * sc
xy[~on] = np.nan
xy.astype('<f4').tofile(os.path.join(OUT, 'xy.bin'))
print('wrote xy.bin', flush=True)

if len(sys.argv) > 1:
    from PIL import Image
    W = 1400; img = np.zeros((W, W, 3));
    PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in ['#4e9af1', '#f15b5b', '#f1c04e', '#5bd18b', '#b77cf2', '#f18f4e', '#4ed6d6', '#f16fb5', '#9ad14e', '#8f9df1', '#d1a84e', '#4ef1a3']], float)
    p = (xy[on] / 1000 * (W - 1)).astype(int); col = PAL[cm[on] % len(PAL)]
    np.add.at(img, (p[:, 1], p[:, 0]), col * 0.9)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(sys.argv[1])
    print('preview', sys.argv[1])
