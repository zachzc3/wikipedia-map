"""Build an undirected, sampled article graph for the in-browser route finder."""
import json, pathlib, array, sys
root=pathlib.Path(__file__).resolve().parents[1]/'data'
edges=[[] for _ in json.loads((root/'ids.json').read_text())['t']]
for path in sorted((root/'nb').glob('*.json')):
    for offset,row in json.loads(path.read_text()).items():
        i=int(path.stem)*2000+int(offset)
        for targets in row[:2]:
            for j in targets[:6]:
                edges[i].append(j)
                edges[j].append(i)
indices=array.array('I',[0])
payload=array.array('I')
for adj in edges:
    payload.extend(sorted(set(adj)))
    indices.append(len(payload))
if sys.byteorder=='big':
    indices.byteswap()
    payload.byteswap()
(root/'paths.bin').write_bytes(indices.tobytes()+payload.tobytes())
