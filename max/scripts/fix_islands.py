import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from max/
import pcbnew, sys
MM=pcbnew.FromMM
fn=sys.argv[1]
b=pcbnew.LoadBoard(fn)
gnd=b.FindNet('GND')
def islands():
    out=[]
    for z in b.Zones():
        if z.GetNetname()!='GND' or z.GetLayer()!=pcbnew.F_Cu: continue
        fp=z.GetFilledPolysList(pcbnew.F_Cu)
        outs=[(fp.Outline(i).Area(),i) for i in range(fp.OutlineCount())]
        big=max(outs)[1]
        for a,i in outs:
            if i!=big: out.append(pcbnew.SHAPE_POLY_SET(fp.Outline(i)) if False else fp.Outline(i))
    return out
def bottom_gnd_at(p):
    for z in b.Zones():
        if z.GetNetname()=='GND' and z.GetLayer()==pcbnew.B_Cu:
            return z.GetFilledPolysList(pcbnew.B_Cu).Contains(p, -1, MM(0.35))
    return False
items=[t for t in b.GetTracks()]+[p for f in b.GetFootprints() for p in f.Pads()]
def ok(p):
    if (pcbnew.VECTOR2I(MM(112.85),MM(116.2))-p).EuclideanNorm()<MM(5.6): return False
    if MM(101.2)<p.x<MM(103.55) and MM(110)<p.y<MM(123.8): return False  # link text on the back
    for cx,cy in ((2.5,2.5),(23.2,28.5)):
        if (pcbnew.VECTOR2I(MM(100+cx),MM(100+cy))-p).EuclideanNorm()<MM(2.5): return False
    v=pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3)); v.SetNet(gnd)
    for L in (pcbnew.F_Cu,pcbnew.B_Cu):
        sh=v.GetEffectiveShape(L)
        for it in items:
            if it.GetNetCode()==gnd.GetNetCode(): continue
            if not it.IsOnLayer(L): continue
            if it.GetEffectiveShape(L).Collide(sh, MM(0.21)): return False
    # holes / board edge
    for t in b.GetTracks():
        if t.Type()==pcbnew.PCB_VIA_T and (t.GetPosition()-p).EuclideanNorm()<MM(1.0): return False
    for f in b.GetFootprints():
        for p2 in f.Pads():
            if p2.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH and (p2.GetPosition()-p).EuclideanNorm()<MM(1.2): return False
    return True
added=0
for isl in islands():
    bb=isl.BBox(); done=False
    y=bb.GetTop()
    while y<bb.GetBottom() and not done:
        x=bb.GetLeft()
        while x<bb.GetRight() and not done:
            p=pcbnew.VECTOR2I(x,y)
            ps=pcbnew.SHAPE_POLY_SET(); ps.AddOutline(isl)
            if ps.Contains(p,-1,0) and ps.Collide(pcbnew.VECTOR2I(x,y),0) and bottom_gnd_at(p):
                # require via fully inside island
                c=pcbnew.SHAPE_POLY_SET(ps); c.Deflate(MM(0.25),8)
                if c.Contains(p) and ok(p):
                    v=pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3)); v.SetNet(gnd); b.Add(v); done=True; added+=1
            x+=MM(0.1)
        y+=MM(0.1)
    if not done: print('no spot for island', [round(pcbnew.ToMM(v)-100,2) for v in (bb.GetLeft(),bb.GetTop())])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(fn); print('island vias', added)
