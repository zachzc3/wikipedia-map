# Lay out the top-article Wikipedia link graph (DrL) and find communities (Leiden).
# Writes the site files for the wikipedia-map repo into ../wikimap_site/data/.
import json, os, time, collections, urllib.parse
import numpy as np, igraph as ig
OUT = sys_out = os.path.join('..', 'wikimap_site', 'data'); os.makedirs(OUT, exist_ok=True)
T = json.load(open('raw/_top.json', encoding='utf-8'))
N = len(T['q']); E = np.load('raw/_edges.npy')
print(N, 'articles', len(E), 'links', flush=True)
import re
DROP = re.compile(r'identifier|Wayback_Machine|Time_zone|^UTC|Daylight_saving|[Cc]alendar|^ISO_|Geographic_coordinate|^Wiki(data|source|quote|media|species|books)|Wiktionary|Public_domain|Digital_object|^ISBN|^ISSN|Bibcode|PubMed|National_(Library|Diet_Library|Archives)|Biblioth|CiNii|Authority|Internet_Archive|Glottolog|ProQuest|^Category:|^Template:|^Portal:|^Help:|Ab_urbe_condita|Holocene_calendar|Regnal_year|Anno_Domini|^Doi|^OCLC|^Semantic_Scholar|^S2CID|^Hdl|^ArXiv|^PMC|^LCCN|Integrated_Authority|Virtual_International|Library_of_Congress_Control|Name_and_Title|Czech_National_Library|^ISNI|MusicBrainz|^IMDb|^Discogs|^AllMusic|Find_a_Grave|^ORCID|^ZooBank|^Encyclop', re.I)
import urllib.parse as _u
drop = np.array([bool(DROP.search(_u.unquote(t))) for t in T['t']])
ind = np.bincount(E[:, 1], minlength=N); hub = ind > 2000
fwd = E[:, 0].astype(np.int64) * N + E[:, 1]; rev = E[:, 1].astype(np.int64) * N + E[:, 0]
mutual = np.isin(fwd, rev)
ok = ~drop[E[:, 0]] & ~drop[E[:, 1]] & (mutual | ~hub[E[:, 1]])
print('dropped articles', int(drop.sum()), 'hubs', int(hub.sum()), 'links used', int(ok.sum()), flush=True)
EL = E[ok]
# undirected, weight 2 when both articles link to each other
a = np.minimum(EL[:, 0], EL[:, 1]).astype(np.int64); b = np.maximum(EL[:, 0], EL[:, 1]).astype(np.int64)
key = a * N + b
u, cnt = np.unique(key, return_counts=True)
ua = (u // N).astype(np.int32); ub = (u % N).astype(np.int32)
print(len(u), 'linked pairs', int((cnt == 2).sum()), 'mutual', flush=True)
# sparsify: each article keeps its K strongest links; strength = mutual weight / sqrt(deg_a * deg_b)
dg = np.bincount(ua, minlength=N) + np.bincount(ub, minlength=N)
st = cnt / np.sqrt(dg[ua].astype(float) * dg[ub])
K = 20; keep = np.zeros(len(u), bool)
for side in (ua, ub):
    o = np.lexsort((-st, side)); sd = side[o]
    first = np.searchsorted(sd, sd, side='left'); rk = np.arange(len(sd)) - first
    keep[o[rk < K]] = True
ua, ub, cnt, st = ua[keep], ub[keep], cnt[keep], st[keep]
print(len(ua), 'links kept for layout', flush=True)
g = ig.Graph(n=N, edges=np.stack([ua, ub], axis=1).tolist())
g.es['weight'] = (cnt.astype(float)).tolist()
deg = np.array(g.degree())
comp = g.connected_components(); giant = max(comp, key=len)
print('giant', len(giant), 'isolated', int((deg == 0).sum()), flush=True)
h = g.subgraph(giant); gi = np.array(giant)
t = time.time()
comm = h.community_leiden(objective_function='modularity', weights='weight', resolution=1.0, n_iterations=4)
print('leiden', len(comm), 'communities', round(h.modularity(comm, weights='weight'), 3), round(time.time() - t), 's', flush=True)
t = time.time()
lay = np.array(h.layout_drl(weights='weight').coords)
print('drl', round(time.time() - t), 's', flush=True)
lo = np.percentile(lay, .2, axis=0); hi = np.percentile(lay, 99.8, axis=0)
lay = np.clip(lay, lo, hi); sc = 1000 / (hi - lo).max(); lay = (lay - lo) * sc
mem = np.array(comm.membership)
sizes = np.bincount(mem); order = np.argsort(-sizes); rank = np.empty_like(order); rank[order] = np.arange(len(order))
PR = np.array([p or 0 for p in T['pr']], dtype=np.float64)
xy = np.full((N, 2), np.nan, dtype=np.float32); xy[gi] = lay
cm = np.full(N, 65535, dtype=np.uint16); cm[gi] = np.minimum(rank[mem], 65534)
# size class 0-255 from PageRank (log scale)
lp = np.log10(np.maximum(PR, 1e-3)); s8 = np.clip((lp - np.percentile(lp, 5)) / (lp.max() - np.percentile(lp, 5)) * 255, 0, 255).astype(np.uint8)
# community names: top 3 articles by PageRank
comms = []
# how much of each article's (layout) links stay inside its own community
hm = np.full(N, -1); hm[gi] = mem
same = (hm[ua] == hm[ub]) & (hm[ua] >= 0)
tot_w = np.bincount(ua, cnt, N) + np.bincount(ub, cnt, N)
in_w = np.bincount(ua[same], cnt[same], N) + np.bincount(ub[same], cnt[same], N)
ratio = in_w / np.maximum(tot_w, 1)
nscore = PR * ratio ** 2 * ~hub
for r, c in enumerate(order):
    idx = gi[mem == c]; top = idx[np.argsort(-nscore[idx])[:6]]
    comms.append({'n': int(sizes[c]), 'top': [int(i) for i in top]})
# files: positions (float32 x,y), community (uint16), size (uint8), ids + titles, neighbor shards
xy.astype('<f4').tofile(os.path.join(OUT, 'xy.bin'))
cm.astype('<u2').tofile(os.path.join(OUT, 'comm.bin'))
s8.tofile(os.path.join(OUT, 'size.bin'))
json.dump({'q': T['q'], 't': [urllib.parse.unquote(x).replace('_', ' ') for x in T['t']]}, open(os.path.join(OUT, 'ids.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(comms, open(os.path.join(OUT, 'comms.json'), 'w'), separators=(',', ':'))
# neighbors (both directions), up to 60 per article, most important first; sharded so the page loads only what it needs
out_l = [[] for _ in range(N)]; in_l = [[] for _ in range(N)]
for x, y in E.tolist(): out_l[x].append(y); in_l[y].append(x)
SH = 2000; os.makedirs(os.path.join(OUT, 'nb'), exist_ok=True)
for s0 in range(0, N, SH):
    shard = {}
    for i in range(s0, min(N, s0 + SH)):
        o = sorted(out_l[i], key=lambda j: -PR[j])[:60]; n_ = sorted(in_l[i], key=lambda j: -PR[j])[:60]
        if o or n_: shard[i - s0] = [o, n_, len(out_l[i]), len(in_l[i])]
    json.dump(shard, open(os.path.join(OUT, 'nb', f'{s0 // SH}.json'), 'w'), separators=(',', ':'))
for f in os.listdir(OUT):
    p = os.path.join(OUT, f)
    if os.path.isfile(p): print(f, os.path.getsize(p) // 1024, 'KB')
for c in comms[:30]: print(c['n'], [T['t'][i] for i in c['top'][:4]])
