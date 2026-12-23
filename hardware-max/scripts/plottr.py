import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from hardware/
import pcbnew, sys, matplotlib, itertools; matplotlib.use('Agg'); import matplotlib.pyplot as plt
b=pcbnew.LoadBoard(sys.argv[1]); f=lambda v: pcbnew.ToMM(v)-100
fig,ax=plt.subplots(figsize=(10,14)); cols={}; pal=itertools.cycle(plt.cm.tab20.colors)
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb=p.GetBoundingBox()
        c='#ccc' if p.IsOnLayer(pcbnew.F_Cu) else '#cce'
        ax.add_patch(plt.Rectangle((f(bb.GetX()),f(bb.GetY())),pcbnew.ToMM(bb.GetWidth()),pcbnew.ToMM(bb.GetHeight()),color=c,alpha=.7))
    ax.text(f(fp.GetPosition().x),f(fp.GetPosition().y),fp.GetReference(),fontsize=7,ha='center')
for t in b.GetTracks():
    n=t.GetNetname()
    if n not in cols: cols[n]=next(pal)
    if t.Type()==pcbnew.PCB_VIA_T:
        ax.plot(f(t.GetPosition().x),f(t.GetPosition().y),'o',color='k' if n=='GND' else cols[n],ms=4); continue
    ls='-' if t.GetLayer()==pcbnew.F_Cu else '--'
    ax.plot([f(t.GetStart().x),f(t.GetEnd().x)],[f(t.GetStart().y),f(t.GetEnd().y)],ls,color=cols[n],lw=3 if ls=='-' else 1.5)
for n,c in cols.items():
    if n!='GND': ax.plot([],[],color=c,label=n)
ax.legend(fontsize=7,loc='center left',bbox_to_anchor=(1,.5)); ax.set_xlim(0,25.7); ax.set_ylim(31,0); ax.set_aspect('equal'); ax.grid(alpha=.3)
plt.savefig(sys.argv[2],dpi=70,bbox_inches='tight')
