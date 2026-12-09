# Extract links among the top articles (raw/_top.json) from the English Wikipedia SQL dumps.
# Writes raw/_edges.npy: int32 pairs (from_index, to_index) into the _top list.
# usage: python links2.py <dump dir>
# The dumps have one row per line, e.g. page: (12,0,'Anarchism',0,...), linktarget: (id,ns,'Title'),
# pagelinks: (from_page_id,from_ns,target_id). We scan big chunks with one regex call each, for speed.
import gzip, json, re, sys, time, urllib.parse
from array import array
import numpy as np
D = sys.argv[1]
T = json.load(open('raw/_top.json', encoding='utf-8'))
T2I = {urllib.parse.unquote(t).replace(' ', '_').encode('utf-8'): i for i, t in enumerate(T['t'])}
print(len(T2I), 'titles', flush=True)
unesc = lambda b: re.sub(rb"\\(.)", rb"\1", b)
CH = 64 << 20
def chunks(path):
    t = time.time(); tot = 0; rest = b''
    with gzip.open(path, 'rb') as f:
        while True:
            b = f.read(CH)
            if not b: break
            b = rest + b; k = b.rfind(b'\n'); rest = b[k + 1:]
            tot += len(b) - len(rest)
            if tot // (4 << 30) != (tot - len(b) + len(rest)) // (4 << 30):
                print(path.rsplit('/', 1)[-1], round(tot / 1e9), 'GB', round(time.time() - t), 's', flush=True)
            yield b[:k + 1]
    if rest: yield rest
import pickle, os
if os.path.exists('raw/_ids.pkl'):
    pid, lt = pickle.load(open('raw/_ids.pkl', 'rb')); print('cached ids', len(pid), len(lt), flush=True)
else:
  pid = {}
  rx = re.compile(rb"^\((\d+),0,'((?:[^'\\]|\\.)*)',0,", re.M)
  for c in chunks(f'{D}/enwiki-page.sql.gz'):
      for a, t in rx.findall(c):
          i = T2I.get(unesc(t))
          if i is not None: pid[a] = i
  print('page ids', len(pid), flush=True)
  # 2. link target id -> index
  lt = {}
  rx = re.compile(rb"^\((\d+),0,'((?:[^'\\]|\\.)*)'\)", re.M)
  for c in chunks(f'{D}/enwiki-linktarget.sql.gz'):
      for a, t in rx.findall(c):
          i = T2I.get(unesc(t))
          if i is not None: lt[a] = i
  print('link targets', len(lt), flush=True)
  pickle.dump((pid, lt), open('raw/_ids.pkl', 'wb'))
  if len(sys.argv) > 2: sys.exit()
# 3. links between them
A = array('i'); B = array('i')
rx = re.compile(rb"^\((\d+),0,(\d+)\)", re.M)
for c in chunks(f'{D}/enwiki-pagelinks.sql.gz'):
    for a, b in rx.findall(c):
        a = pid.get(a)
        if a is not None:
            b = lt.get(b)
            if b is not None and b != a: A.append(a); B.append(b)
E = np.stack([np.frombuffer(A, dtype=np.int32), np.frombuffer(B, dtype=np.int32)], axis=1)
E = np.unique(E, axis=0)
np.save('raw/_edges.npy', E)
print('edges', len(E), flush=True)
