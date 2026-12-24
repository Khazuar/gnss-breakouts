"""Pick GND stitching via spots on a grid that keep clearance to all non-GND copper and board edge."""
import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from max/
import pcbnew, json, sys
OX=OY=100.0
b=pcbnew.LoadBoard(sys.argv[1])
items=[]
gv=[]
for t in b.GetTracks():
    if t.GetNetname()=='GND':
        if t.Type()==pcbnew.PCB_VIA_T: gv.append((pcbnew.ToMM(t.GetPosition().x)-OX,pcbnew.ToMM(t.GetPosition().y)-OY))
        continue
    if t.Type()==pcbnew.PCB_VIA_T:
        p=t.GetPosition(); items.append(('c',pcbnew.ToMM(p.x)-OX,pcbnew.ToMM(p.y)-OY,pcbnew.ToMM(t.GetWidth())/2))
    else:
        s=t.GetStart(); e=t.GetEnd()
        items.append(('s',pcbnew.ToMM(s.x)-OX,pcbnew.ToMM(s.y)-OY,pcbnew.ToMM(e.x)-OX,pcbnew.ToMM(e.y)-OY,pcbnew.ToMM(t.GetWidth())/2))
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb=p.GetBoundingBox()
        items.append(('r',pcbnew.ToMM(bb.GetX())-OX,pcbnew.ToMM(bb.GetY())-OY,pcbnew.ToMM(bb.GetRight())-OX,pcbnew.ToMM(bb.GetBottom())-OY, p.GetNetname()=='GND' and p.GetAttribute()!=pcbnew.PAD_ATTRIB_PTH))
import math
def dseg(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L))
    return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
R=0.3; CL=0.3
keep_out=[(13.0,10.8,22.9,20.3),(13.1,23.9,16.6,27.0),(0.4,0.4,4.6,4.6),(21.1,26.4,25.3,30.6),(1.2,10.0,3.4,23.8)]  # module keepout on F.Cu, M2 screws, link text on the back
W,H=25.7,31.0
cands=[]
y=1.0
while y<H-0.9:
    x=0.7
    while x<W-0.9:
        ok=math.hypot(x-12.85,y-16.2)>5.6 and all(math.hypot(x-vx,y-vy)>=1.0 for vx,vy in gv)
        for (ax,ay,bx,by) in keep_out:
            if ax-R<=x<=bx+R and ay-R<=y<=by+R: ok=False
        for it in items:
            if not ok: break
            if it[0]=='c': ok = math.hypot(x-it[1],y-it[2]) >= it[3]+R+CL
            elif it[0]=='s': ok = dseg(x,y,*it[1:5]) >= it[5]+R+CL
            else:
                _,ax,ay,bx,by,gnd=it
                m = 0.25 if gnd else CL
                ok = not (ax-R-m<=x<=bx+R+m and ay-R-m<=y<=by+R+m)
        if ok: cands.append((round(x,2),round(y,2)))
        x=1.0 if x==0.7 else x+0.5
    y+=0.5
# thin out: keep vias at least 2.5 mm apart
sel=[]
for c in cands:
    if all(math.hypot(c[0]-s[0],c[1]-s[1])>=3.0 for s in sel): sel.append(c)
json.dump(sel,open('stitch.json','w'))
print(len(cands),'candidates,',len(sel),'stitching vias')
