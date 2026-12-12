import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from hardware/
from sexp import parse, find, findall
from design import COMPONENTS
onboard={c['ref'] for c in COMPONENTS if c['fp']}
def nets():
    n={}
    for c in COMPONENTS:
        if c['ref'] not in onboard: continue
        for p,net in c['pins'].items():
            if net: n.setdefault(net,[]).append((c['ref'],p))
    return n
n=parse(open('NEO_Breakout.net').read())[0]
got={}
for net in findall(find(n,'nets'),'net'):
    name=find(net,'name')[1].lstrip('/')
    nodes=sorted((find(x,'ref')[1],find(x,'pin')[1]) for x in findall(net,'node') if not find(x,'ref')[1].startswith('#'))
    if name.startswith('unconnected') or name.startswith('Net-('):
        if nodes: print("UNNAMED/UNCONNECTED", name, nodes)
        continue
    if nodes: got[name]=nodes
exp={k:sorted(v) for k,v in nets().items()}
ok=True
for k in sorted(set(exp)|set(got)):
    if exp.get(k)!=got.get(k):
        ok=False; print("DIFF",k,"exp",exp.get(k),"got",got.get(k))
print("netlist matches design:",ok, len(got),"nets")
