# Top articles by danker PageRank that have an English Wikipedia article, plus all of our people.
import bz2, json, sys, os
ARGS=sys.argv[1:]; sys.argv=sys.argv[:1]+['people']
from fetch2 import q
N=int(ARGS[1]); out='raw/_top.json'
ours=set()
for f in ('people','people_x','people_y'):
    for r in json.load(open(f'raw/{f}.json',encoding='utf-8')): ours.add(r['p']['value'].rsplit('/',1)[1])
cand=[]
with bz2.open(ARGS[0],'rt',encoding='utf-8') as f:
    for line in f:
        qq,_,v=line.partition('\t'); cand.append((qq,float(v)))
        if len(cand)>=int(N*1.6): break
print('candidates',len(cand),flush=True)
pr=dict(cand)
want=[c for c,_ in cand]+[o for o in ours if o not in pr]
titles={}
for i in range(0,len(want),5000):
    c=want[i:i+5000]
    r=q("SELECT ?x ?t WHERE { VALUES ?x { %s } ?t schema:about ?x ; schema:isPartOf <https://en.wikipedia.org/> }" % ' '.join('wd:'+x for x in c))
    for x in r: titles[x['x']['value'].rsplit('/',1)[1]]=x['t']['value'].rsplit('/wiki/',1)[1]
    print(i,len(titles),flush=True)
top=[c for c,_ in cand if c in titles][:N]
s=set(top)
for o in ours:
    if o in titles and o not in s: top.append(o); s.add(o)
json.dump({'q':top,'t':[titles[x] for x in top],'pr':[pr.get(x) for x in top]},open(out,'w',encoding='utf-8'))
print('top',len(top),'ours included',len(ours&s))
