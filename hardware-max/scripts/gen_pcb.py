"""Build the PCB from design.py: footprints, placement, nets, outline, pre-routes, texts.

Stage 'place' writes MAX_Breakout_placed.kicad_pcb (for autorouting),
stage 'finish' takes the routed board, adds zones/stitching, fills and saves MAX_Breakout.kicad_pcb.
"""
import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from hardware/
import os, sys, re
import pcbnew
from pcbnew import FromMM as MM, VECTOR2I
from design import COMPONENTS

FPDIR = '/usr/share/kicad/footprints'
HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.join(os.path.dirname(HERE), 'MAX_Breakout.pretty')
OX, OY = 100.0, 100.0          # board origin offset in KiCad coordinates
W, H = 25.7, 36.0              # board size like GY-NEO6MV2

def P(x, y):
    return VECTOR2I(MM(OX + x), MM(OY + y))

# ---------------------------------------------------------------- footprint lib
def make_footprints():
    """ublox_MAX with pads lengthened 0.8 mm outward (hand soldering / hot air), and the Keystone 3034
    coin-cell holder with a 10 mm centre pad (instead of 17.8 mm) so tracks can pass around the cell."""
    os.makedirs(LOCAL, exist_ok=True)
    src = open(f'{FPDIR}/RF_GPS.pretty/ublox_MAX.kicad_mod').read()
    def fix(m):
        x = float(m.group(2))
        nx = x + 0.4 if x > 0 else x - 0.4
        return f'(pad "{m.group(1)}" smd roundrect (at {nx:g} {m.group(3)}) (size 2.6 {m.group(4)})'
    out = re.sub(r'\(pad "(\d+)" smd roundrect \(at (-?[\d.]+) (-?[\d.]+)\) \(size 1\.8 ([\d.]+)\)', fix, src)
    out = out.replace('(footprint "ublox_MAX"', '(footprint "ublox_MAX_HandSolder"')
    out = out.replace('ublox MAX 6/7/8, (', 'ublox MAX M8/M10/F10, pads +0.8 mm outward for hand soldering, (')
    out = out.replace('5.9', '6.5')  # courtyard: cover the longer pads
    open(f'{LOCAL}/ublox_MAX_HandSolder.kicad_mod', 'w').write(out)
    s = open(f'{FPDIR}/Battery.pretty/BatteryHolder_Keystone_3034_1x20mm.kicad_mod').read()
    s = s.replace('(footprint "BatteryHolder_Keystone_3034_1x20mm"', '(footprint "CR2032_Keystone3034_SmallCenter"')
    s = re.sub(r'\(pad "2" smd circle \(at 0 0\) \(size 17\.8 17\.8\)', '(pad "2" smd circle (at 0 0) (size 10 10)', s)
    open(f'{LOCAL}/CR2032_Keystone3034_SmallCenter.kicad_mod', 'w').write(s)

def load_fp(fpid):
    lib, name = fpid.split(':')
    path = LOCAL if lib == 'MAX_Breakout' else f'{FPDIR}/{lib}.pretty'
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp

# ---------------------------------------------------------------- placement
# (x, y, rotation_deg) in board-local mm; side from design.py
PLACE = {
    'J1': (9.04, 2.54, 90),
    'U1': (12.85, 17.5, 270),
    # main supply, top left
    'C7': (5.6, 4.6, 0), 'U2': (6.2, 7.1, 0), 'C1': (3.2, 7.1, 90), 'C2': (9.0, 9.6, 180),
    'R1': (13.2, 6.3, 0),
    # fix LED, top right
    'Q1': (19.6, 8.2, 0), 'D3': (22.6, 8.6, 270), 'R4': (22.6, 11.9, 90), 'JP2': (19.8, 11.8, 0),
    # V_BCKP diode OR, left column
    'D1': (3.4, 14.8, 90), 'C3': (3.4, 18.0, 180), 'D2': (3.4, 20.8, 90),
    # supercap charge, right column
    'D5': (20.9, 15.4, 270), 'R2': (20.9, 19.1, 270),
    # battery / supercap OR + backup LDO, bottom right (next to J2/J3)
    'C5': (19.85, 23.15, 90), 'D4': (17.3, 30.25, 0), 'U3': (20.8, 26.6, 270), 'C4': (23.6, 27.0, 90),
    # antenna, bottom left
    'J4': (5.05, 30.2, 270),
    'L1': (8.84, 25.9, 180), 'R5': (12.05, 28.35, 180), 'C6': (9.63, 28.15, 270), 'JP1': (12.85, 25.9, 270),
    # THT, bottom row (outside the coin-cell insertion path)
    'J2': (7.9, 34.3, 90), 'J3': (14.2, 34.3, 90),
    # back side
    'BT1': (12.85, 18.5, 270),
    'TP1': (24.4, 30.0, 0), 'TP2': (1.3, 11.6, 0), 'TP4': (1.3, 24.0, 0), 'TP5': (5.0, 34.6, 0),
}
FP_OVERRIDE = {}

def build():
    make_footprints()
    b = pcbnew.BOARD()
    ds = b.GetDesignSettings()
    ds.m_TrackMinWidth = MM(0.2)
    ds.m_ViasMinSize = MM(0.5)
    ds.m_MinClearance = MM(0.2)
    ds.m_CopperEdgeClearance = MM(0.3)
    ds.m_HoleClearance = MM(0.25)
    ds.m_MinThroughDrill = MM(0.3)
    nc = ds.m_NetSettings.m_DefaultNetClass
    nc.SetClearance(MM(0.2)); nc.SetTrackWidth(MM(0.3)); nc.SetViaDiameter(MM(0.6)); nc.SetViaDrill(MM(0.3))
    b.SetCopperLayerCount(2)

    # nets
    netobj = {}
    for c in COMPONENTS:
        for net in c['pins'].values():
            if net and net not in netobj:
                ni = pcbnew.NETINFO_ITEM(b, net)
                b.Add(ni)
                netobj[net] = ni

    for c in COMPONENTS:
        if not c['fp']:
            continue
        fp = load_fp(FP_OVERRIDE.get(c['ref'], c['fp']))
        fp.SetReference(c['ref'])
        fp.SetValue(c['value'])
        x, y, rot = PLACE[c['ref']]
        b.Add(fp)
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        if c['side'] == 'B':
            fp.Flip(P(x, y), False)
        for pad in fp.Pads():
            net = c['pins'].get(pad.GetNumber())
            if net:
                pad.SetNet(netobj[net])
        # attributes for fab outputs
        if not c['jlc']:  # optional 'module' parts get paste + pos/BOM only in that fab variant (fab.py)
            for pad in fp.Pads():  # hand-soldered / DNP parts: no solder paste from the stencil
                ls = pad.GetLayerSet(); ls.RemoveLayer(pcbnew.F_Paste); ls.RemoveLayer(pcbnew.B_Paste); pad.SetLayerSet(ls)
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
        if c['jlc'] or c['ref'].startswith('TP') or c['ref'].startswith('J'):
            fp.Reference().SetLayer(pcbnew.B_Fab if c['side'] == 'B' else pcbnew.F_Fab)
        fp.Reference().SetTextSize(VECTOR2I(MM(0.8), MM(0.8)))
        fp.Reference().SetTextThickness(MM(0.12))
        fp.Value().SetVisible(False)

    # outline with 1 mm corner radius
    r = 1.0
    def seg(a, bb):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(P(*a)); s.SetEnd(P(*bb)); s.SetWidth(MM(0.1)); b.Add(s)
    def arc(c, start, mid, end):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(pcbnew.Edge_Cuts)
        s.SetArcGeometry(P(*start), P(*mid), P(*end)); s.SetWidth(MM(0.1)); b.Add(s)
    k = r * (1 - 0.70710678)
    seg((r, 0), (W - r, 0)); seg((W, r), (W, H - r)); seg((W - r, H), (r, H)); seg((0, H - r), (0, r))
    arc(None, (W - r, 0), (W - k, k), (W, r)); arc(None, (W, H - r), (W - k, H - k), (W - r, H))
    arc(None, (r, H), (k, H - k), (0, H - r)); arc(None, (0, r), (k, k), (r, 0))

    for pad in b.FindFootprintByReference('BT1').Pads():
        if pad.GetNumber() == '1' and pcbnew.ToMM(pad.GetPosition().y) - OY < 18.5:
            pad.SetNetCode(0)
    # JLC tooling holes: 1.152 mm NPTH, 0.148 mm solder mask expansion, opposite corners
    for i, (x, y) in enumerate([(23.6, 1.2), (2.1, 34.8)]):
        th = pcbnew.FOOTPRINT(b); th.SetReference(f'TH{i+1}'); th.SetValue('JLC tooling hole')
        th.Reference().SetVisible(False); th.Value().SetVisible(False)
        pad = pcbnew.PAD(th); pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(VECTOR2I(MM(1.152), MM(1.152))); pad.SetDrillSize(VECTOR2I(MM(1.152), MM(1.152)))
        ls = pcbnew.LSET.AllCuMask(); ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask)
        pad.SetLayerSet(ls)
        pad.SetLocalSolderMaskMargin(MM(0.148)); pad.SetLocalClearance(MM(0.3))
        th.Add(pad); b.Add(th); th.SetPosition(P(x, y))
        th.SetAttributes(th.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    # M2 mounting holes in the two free corners (NPTH 2.2 mm), no tracks/vias under the screw head
    import math
    for i, (x, y) in enumerate([(2.5, 2.5), (23.2, 33.5)]):
        mh = pcbnew.FOOTPRINT(b); mh.SetReference(f'MH{i+1}'); mh.SetValue('M2')
        mh.Reference().SetVisible(False); mh.Value().SetVisible(False)
        pad = pcbnew.PAD(mh); pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(VECTOR2I(MM(2.2), MM(2.2))); pad.SetDrillSize(VECTOR2I(MM(2.2), MM(2.2)))
        ls = pcbnew.LSET.AllCuMask(); ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask)
        pad.SetLayerSet(ls); pad.SetLocalClearance(MM(0.3))
        mh.Add(pad); b.Add(mh); mh.SetPosition(P(x, y))
        mh.SetAttributes(mh.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            kz = pcbnew.ZONE(b); kz.SetIsRuleArea(True); kz.SetLayer(L)
            kz.SetDoNotAllowTracks(True); kz.SetDoNotAllowVias(True); kz.SetDoNotAllowCopperPour(False)
            kz.SetDoNotAllowPads(False); kz.SetDoNotAllowFootprints(False)
            ol = kz.Outline(); ol.NewOutline()
            for k in range(24):
                a = 2 * math.pi * k / 24
                ol.Append(MM(OX + x + 2.1 * math.cos(a)), MM(OY + y + 2.1 * math.sin(a)))
            b.Add(kz)
    # keepout: no tracks/vias on F.Cu under the module body (keep a solid GND under the NEO)
    ko = pcbnew.ZONE(b); ko.SetIsRuleArea(True); ko.SetLayer(pcbnew.F_Cu)
    ko.SetDoNotAllowTracks(True); ko.SetDoNotAllowVias(True); ko.SetDoNotAllowCopperPour(False)
    ko.SetDoNotAllowPads(False); ko.SetDoNotAllowFootprints(False)
    o = ko.Outline(); o.NewOutline()
    for x, y in [(7.9, 12.8), (17.8, 12.8), (17.8, 22.2), (7.9, 22.2)]:
        o.Append(MM(OX + x), MM(OY + y))
    b.Add(ko)
    # texts
    def text(s, x, y, layer=pcbnew.F_SilkS, size=0.8, rot=0, mirror=False):
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
        t.SetTextSize(VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * 0.15))
        t.SetTextAngleDegrees(rot)
        if mirror:
            t.SetMirrored(True)
        b.Add(t)


    text('VIN', 9.04, 4.6); text('RX', 11.58, 4.6); text('TX', 14.12, 4.6); text('GND', 16.66, 4.6)
    text('LED', 24.6, 10.4, rot=90)
    text('ANT', 14.6, 25.9, rot=90)
    text('+', 7.9, 32.35); text('BAT', 9.9, 32.35)
    text('+', 14.2, 32.35); text('SCAP', 19.6, 32.35)
    B = pcbnew.B_SilkS
    text('SB', 24.4, 31.6, B, mirror=True); text('RST', 1.3, 10.1, B, mirror=True)
    text('VB', 1.3, 25.5, B, mirror=True); text('GND', 5.0, 33.1, B, mirror=True)
    text('MAX Breakout r0.2', 12.85, 5.2, B, mirror=True)
    text('CR2032', 12.85, 31.4, B, mirror=True)
    # no tracks/vias under the coin cell on the back (only its own pads)
    import math
    kc = pcbnew.ZONE(b); kc.SetIsRuleArea(True); kc.SetLayer(pcbnew.B_Cu)
    kc.SetDoNotAllowTracks(True); kc.SetDoNotAllowVias(True); kc.SetDoNotAllowCopperPour(False)
    kc.SetDoNotAllowPads(False); kc.SetDoNotAllowFootprints(False)
    ol = kc.Outline(); ol.NewOutline()
    for k in range(36):
        a_ = 2 * math.pi * k / 36
        ol.Append(MM(OX + 12.85 + 10.4 * math.cos(a_)), MM(OY + 18.5 + 10.4 * math.sin(a_)))
    b.Add(kc)
    return b, netobj

def track(b, net, pts, width=0.3, layer=pcbnew.F_Cu, locked=True):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(MM(width))
        t.SetLayer(layer); t.SetNet(net); t.SetLocked(locked); b.Add(t)

def via(b, net, x, y, locked=True):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetDrill(MM(0.3)); v.SetWidth(MM(0.6))
    v.SetNet(net); v.SetLocked(locked); b.Add(v); return v

def pad_xy(b, ref, num):
    fp = b.FindFootprintByReference(ref)
    for p in fp.Pads():
        if p.GetNumber() == num:
            pos = p.GetPosition()
            return (pcbnew.ToMM(pos.x) - OX, pcbnew.ToMM(pos.y) - OY)
    raise KeyError(ref + num)

def preroute(b, n):
    # RF: U1 pad 11 (bottom edge) straight down, then 45 deg to the U.FL centre pin
    x11, y11 = pad_xy(b, 'U1', '11')
    xj, yj = pad_xy(b, 'J4', '1')
    yk = 24.4
    track(b, n['RF_IN'], [(x11, y11), (x11, yk), (xj, yk + (x11 - xj)), (xj, yj)], width=0.5)
    # bias inductor tap onto the RF line
    xl, yl = pad_xy(b, 'L1', '2')
    track(b, n['RF_IN'], [(xl, yl), (x11 - (yl - yk), yl)], width=0.3)
    g = n['GND']
    # main LDO corner: GND of U2/C1/C7 to one via at the left edge
    xu, yu = pad_xy(b, 'U2', '1'); xc1, yc1 = pad_xy(b, 'C1', '2'); xc7, yc7 = pad_xy(b, 'C7', '2')
    track(b, g, [(xc7, yc7), (xc7, yc7 + 0.8), (xu + 0.65, yu), (xu, yu), (xc1, yc1), (1.7, yc1)], 0.4); via(b, g, 1.7, yc1)
    # C2 (100 nF, next to VCC/V_IO): GND via outside the coin-cell area
    xc, yc = pad_xy(b, 'C2', '2'); track(b, g, [(xc, yc), (xc - 0.02, 8.4)], 0.4); via(b, g, xc - 0.02, 8.4)
    # V_BCKP: escape from pad 6 between C2 and the RX/TIMEPULSE lines to a via left of the coin-cell tab
    x6, y6 = pad_xy(b, 'U1', '6')
    track(b, n['VB'], [(x6, y6), (x6, 9.4), (10.35, 8.0), (9.5, 8.0)], 0.3); via(b, n['VB'], 9.5, 8.0)
    # RESET: leave pad 9 sideways (under the 3V3 feed) to a via outside the coin-cell area
    x9, y9 = pad_xy(b, 'U1', '9')
    track(b, n['RESET'], [(x9, 11.6), (3.2, 11.6)], 0.25); via(b, n['RESET'], 3.2, 11.6)
    # 3V3 -> D1 (V_BCKP OR) along the left edge
    xa, ya = pad_xy(b, 'C1', '1'); xd, yd = pad_xy(b, 'D1', '1')
    track(b, n['3V3'], [(xa, ya), (1.9, ya + (xa - 1.9)), (1.9, yd), (xd, yd)], 0.3)
    # backup LDO GND
    xu, yu = pad_xy(b, 'U3', '1'); via(b, g, 22.75, 24.9); track(b, g, [(xu, yu), (22.75, 24.9)], 0.4)
    xc, yc = pad_xy(b, 'C4', '2'); track(b, g, [(xc, yc), (22.75, 24.9)], 0.4)
    xc, yc = pad_xy(b, 'C5', '2'); track(b, g, [(xc, yc), (22.75, 24.9)], 0.4)
    xc, yc = pad_xy(b, 'C3', '2'); track(b, g, [(xc, yc), (1.2, yc)], 0.4); via(b, g, 1.2, yc)

def add_zone(b, net, layer, clearance=0.25):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer); z.SetNet(net)
    z.SetLocalClearance(MM(clearance))
    z.SetMinThickness(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in [(0, 0), (W, 0), (W, H), (0, H)]:
        o.Append(MM(OX + x), MM(OY + y))
    z.SetAssignedPriority(0) if hasattr(z, "SetAssignedPriority") else None
    b.Add(z)
    return z

def import_ses(b, path):
    from sexp import parse, find, findall
    ses = parse(open(path).read())[0]
    routes = find(ses, 'routes')
    res = find(routes, 'resolution')
    scale = {'um': 0.001, 'mil': 0.0254, 'mm': 1.0}[str(res[1])] / float(res[2])
    no = find(routes, 'network_out')
    nt = nv = 0
    import math
    locked = []
    for t in b.GetTracks():
        if t.IsLocked() and t.Type() == pcbnew.PCB_TRACE_T:
            locked.append((t.GetNetname(), t.GetLayer(), pcbnew.ToMM(t.GetStart().x) - OX, pcbnew.ToMM(t.GetStart().y) - OY,
                           pcbnew.ToMM(t.GetEnd().x) - OX, pcbnew.ToMM(t.GetEnd().y) - OY))
    def on_locked(net, layer, x, y):
        for (n_, l_, ax, ay, bx, by) in locked:
            if n_ != net or l_ != layer:
                continue
            dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
            t = 0 if L == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
            if math.hypot(x - (ax + t * dx), y - (ay + t * dy)) < 0.02:
                return True
        return False
    for net in findall(no, 'net'):
        n = b.FindNet(str(net[1]))
        for w in findall(net, 'wire'):
            if any(isinstance(e, list) and e[0] == 'type' and str(e[1]) == 'protect' for e in w):
                continue
            path_ = find(w, 'path')
            layer = pcbnew.F_Cu if str(path_[1]) == 'F.Cu' else pcbnew.B_Cu
            width = float(path_[2]) * scale
            c = [float(v) * scale for v in path_[3:]]
            pts = [(c[i] - OX, -c[i + 1] - OY) for i in range(0, len(c), 2)]
            pts = [p for k, p in enumerate(pts) if k == 0 or abs(p[0] - pts[k - 1][0]) + abs(p[1] - pts[k - 1][1]) > 0.005]
            if len(pts) < 2:
                continue
            netname = str(net[1])
            segs = [(a, c2) for a, c2 in zip(pts, pts[1:])
                    if not (on_locked(netname, layer, *a) and on_locked(netname, layer, *c2))]
            for a, c2 in segs:
                track(b, n, [a, c2], width=width, layer=layer, locked=False); nt += 1
            continue
            track(b, n, pts, width=width, layer=layer, locked=False); nt += len(pts) - 1
        for v in findall(net, 'via'):
            via(b, n, float(v[2]) * scale - OX, -float(v[3]) * scale - OY, locked=False); nv += 1
    print('imported', nt, 'segments', nv, 'vias')

def finish(stitch=()):
    b = pcbnew.LoadBoard('MAX_Breakout_placed.kicad_pcb')
    import_ses(b, 'max.ses')
    gnd = b.FindNet('GND')
    for (x, y) in stitch:
        via(b, gnd, x, y, locked=False)
    add_zone(b, gnd, pcbnew.F_Cu)
    add_zone(b, gnd, pcbnew.B_Cu)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save('MAX_Breakout.kicad_pcb')
    print('finished')

if __name__ == '__main__':
    stage = sys.argv[1] if len(sys.argv) > 1 else 'place'
    if stage == 'place':
        b, n = build()
        preroute(b, n)
        b.Save('MAX_Breakout_placed.kicad_pcb')
        print('placed')
    elif stage == 'finish':
        import json
        st = json.load(open('stitch.json')) if os.path.exists('stitch.json') else []
        finish(st)

