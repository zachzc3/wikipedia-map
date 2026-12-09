# Re-pick community names, skipping catalog/format pages; keeps the layout.
import json, re, numpy as np, urllib.parse as u
OUT='../wikimap_site/data/'
T=json.load(open('raw/_top.json',encoding='utf-8')); N=len(T['q']); E=np.load('raw/_edges.npy')
cm=np.fromfile(OUT+'comm.bin','<u2'); comms=json.load(open(OUT+'comms.json'))
PR=np.array([p or 0 for p in T['pr']]); ind=np.bincount(E[:,1],minlength=N); hub=ind>2000
BAD=re.compile(r'Keyhole|GeoRSS|GPS_Exchange|^URL$|Istitut|Librar|Biblio|BIBSYS|LIBRIS|OKATO|OKTMO|leksikon|Encicl|Enciclop|Dictionary|Heritage_List|Catalog|Kecamatan|Authority|Archive|Register|Database|^List_of|identifier|Identifier|Lexikon|Encyclop',re.I)
bad=np.array([bool(BAD.search(u.unquote(t))) for t in T['t']])
# share of each article's links that stay in its community
a,b=E[:,0],E[:,1]; same=cm[a]==cm[b]
ratio=(np.bincount(a[same],minlength=N)+np.bincount(b[same],minlength=N))/np.maximum(np.bincount(a,minlength=N)+np.bincount(b,minlength=N),1)
sc=PR*ratio**2*~hub*~bad
for r,c in enumerate(comms):
    idx=np.where(cm==r)[0]; c['top']=[int(i) for i in idx[np.argsort(-sc[idx])[:6]]]
    lab=PR*(ratio>0.45)*~bad; c["label"]=u.unquote(T["t"][int(idx[np.argmax(lab[idx])])]).replace("_"," ")
json.dump(comms,open(OUT+'comms.json','w'),separators=(',',':'))
for c in comms[:32]: print(c["n"],c["label"],[u.unquote(T["t"][i]) for i in c["top"][:3]])
