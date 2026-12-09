# Rewrite neighbor shards without meta/citation pages (same DROP list as graph2.py)
import json, os, re, numpy as np, urllib.parse as u
src = open('graph2.py', encoding='utf-8').read()
DROP = re.compile(re.search(r"DROP = re\.compile\(r'(.*?)', re\.I\)", src).group(1), re.I)
T = json.load(open('raw/_top.json', encoding='utf-8')); N = len(T['q']); E = np.load('raw/_edges.npy')
drop = np.array([bool(DROP.search(u.unquote(t))) for t in T['t']])
E = E[~drop[E[:, 0]] & ~drop[E[:, 1]]]
PR = np.array([p or 0 for p in T['pr']])
OUT = os.path.join('..', 'wikimap_site', 'data', 'nb')
o_ = np.argsort(E[:, 0], kind='stable'); i_ = np.argsort(E[:, 1], kind='stable')
Eo = E[o_]; Ei = E[i_]
so = np.searchsorted(Eo[:, 0], np.arange(N + 1)); si = np.searchsorted(Ei[:, 1], np.arange(N + 1))
SH = 2000
for s0 in range(0, N, SH):
    shard = {}
    for i in range(s0, min(N, s0 + SH)):
        o = Eo[so[i]:so[i + 1], 1]; n = Ei[si[i]:si[i + 1], 0]
        if len(o) or len(n):
            shard[i - s0] = [o[np.argsort(-PR[o])[:60]].tolist(), n[np.argsort(-PR[n])[:60]].tolist(), len(o), len(n)]
    json.dump(shard, open(os.path.join(OUT, f'{s0 // SH}.json'), 'w'), separators=(',', ':'))
print('ok', int(drop.sum()), 'dropped')
