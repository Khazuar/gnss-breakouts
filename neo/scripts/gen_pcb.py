"""Build the PCB from design.py: footprints, placement, nets, outline, pre-routes, texts.

Stage 'place' writes NEO_Breakout_placed.kicad_pcb (for autorouting),
stage 'finish' takes the routed board, adds zones/stitching, fills and saves NEO_Breakout.kicad_pcb.
"""
import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from neo/
import os, sys, re
import pcbnew
from pcbnew import FromMM as MM, VECTOR2I
from design import COMPONENTS

FPDIR = '/usr/share/kicad/footprints'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # neo/
LOCAL = os.path.join(HERE, 'NEO_Breakout.pretty')
OX, OY = 100.0, 100.0          # board origin offset in KiCad coordinates
W, H = 25.7, 36.0              # board size like GY-NEO6MV2

def P(x, y):
    return VECTOR2I(MM(OX + x), MM(OY + y))

# ---------------------------------------------------------------- footprint lib
def make_neo_footprint():
    """ublox_NEO with pads lengthened 1.0 mm outward for hand soldering."""
    os.makedirs(LOCAL, exist_ok=True)
    src = open(f'{FPDIR}/RF_GPS.pretty/ublox_NEO.kicad_mod').read()
    def fix(m):
        x = float(m.group(2))
        nx = x + 0.5 if x > 0 else x - 0.5
        return f'(pad "{m.group(1)}" smd roundrect (at {nx:g} {m.group(3)}) (size 2.8 0.8)'
    out = re.sub(r'\(pad "(\d+)" smd roundrect \(at (-?[\d.]+) (-?[\d.]+)\) \(size 1\.8 0\.8\)', fix, src)
    out = out.replace('(footprint "ublox_NEO"', '(footprint "ublox_NEO_HandSolder"')
    out = out.replace('ublox NEO 6/7/8, (', 'ublox NEO 6/7/8/F10, pads +1.0 mm outward for hand soldering, (')
    # courtyard: widen to cover the longer pads
    out = out.replace('7.15', '8.25')
    open(f'{LOCAL}/ublox_NEO_HandSolder.kicad_mod', 'w').write(out)

def load_fp(fpid):
    lib, name = fpid.split(':')
    path = LOCAL if lib == 'NEO_Breakout' else f'{FPDIR}/{lib}.pretty'
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp

# ---------------------------------------------------------------- placement
# (x, y, rotation_deg) in board-local mm; side from design.py
PLACE = {
    'J1': (9.04, 2.54, 90),
    'U1': (12.85, 18.5, 0),
    'C1': (17.0, 7.6, 270), 'C2': (14.4, 7.6, 270),
    'R1': (22.4, 8.0, 270),
    'J4': (5.05, 30.2, 270),
    'R5': (3.3, 22.9, 270), 'L1': (3.1, 25.15, 0), 'C6': (3.0, 27.36, 270),
    'JP1': (2.55, 18.1, 180),
    # fix LED, top left
    'JP2': (5.85, 2.3, 270), 'R4': (3.4, 6.0, 270), 'D3': (3.4, 9.1, 90), 'Q1': (6.4, 8.2, 180),
    # backup supply, bottom zone
    'D1': (9.7, 29.3, 0), 'U2': (13.75, 29.3, 0), 'D2': (17.8, 29.3, 0),
    'R2': (20.6, 29.3, 90), 'C3': (22.4, 29.3, 90),
    'C5': (11.0, 32.5, 0), 'C4': (15.45, 32.5, 0),
    # THT options right column
    'J2': (24.3, 17.6, 0), 'JP4': (24.3, 23.8, 90),
    # back side
    'BT1': (12.85, 18.5, 90), 'BT2': (12.85, 18.5, 90),
    'TP1': (1.6, 11.0, 0), 'TP4': (22.9, 27.4, 0), 'TP2': (1.25, 21.0, 0), 'TP5': (5.4, 34.4, 0),
}
FP_OVERRIDE = {}

def build():
    make_neo_footprint()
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
        if c['jlc'] or c['ref'].startswith('TP') or c['ref'] in ('J1', 'J2', 'JP1', 'JP2', 'JP4'):
            fp.Reference().SetLayer(pcbnew.B_Fab if c['side'] == 'B' else pcbnew.F_Fab)
        fp.Reference().SetTextSize(VECTOR2I(MM(0.8), MM(0.8)))
        fp.Reference().SetTextThickness(MM(0.12))
        fp.Value().SetVisible(False)
        if c['ref'] == 'L1':  # no room above/below: label vertical, left of the part
            fp.Reference().SetTextAngleDegrees(90); fp.Reference().SetPosition(P(1.15, 25.15))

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

    # the second tab of each holder is connected through the holder itself: leave it without net
    bp = None
    for pa in b.FindFootprintByReference('BT1').Pads():
        for pb in b.FindFootprintByReference('BT2').Pads():
            if pb.GetNumber() == '1':
                d = (pa.GetPosition() - pb.GetPosition()).EuclideanNorm()
                if bp is None or d < bp[0]:
                    bp = (d, pa, pb)
    for ref, keep in (('BT1', bp[1]), ('BT2', bp[2])):
        for pad in b.FindFootprintByReference(ref).Pads():
            if pad.GetNumber() == '1' and pad.GetPosition() != keep.GetPosition():
                pad.SetNetCode(0)
    # no copper pour around the CR1220 select solder bridge (between the closest BT1/BT2 tabs)
    import math
    best = None
    for pa in b.FindFootprintByReference('BT1').Pads():
        for pb in b.FindFootprintByReference('BT2').Pads():
            if pb.GetNumber() != '1':
                continue
            d = (pa.GetPosition() - pb.GetPosition()).EuclideanNorm()
            if best is None or d < best[0]:
                best = (d, pa, pb)
    ba, bb_ = best[1].GetBoundingBox(), best[2].GetBoundingBox()
    if ba.GetY() > bb_.GetY():
        ba, bb_ = bb_, ba
    gx0 = max(ba.GetX(), bb_.GetX()) - MM(0.6); gx1 = min(ba.GetRight(), bb_.GetRight()) + MM(0.6)
    gy0 = ba.GetBottom() - MM(0.05); gy1 = bb_.GetY() + MM(0.05)       # just the gap between the two tabs
    class _BB:  # tiny helper with the same interface as BOX2I
        def GetX(s): return gx0
        def GetY(s): return gy0
        def GetRight(s): return gx1
        def GetBottom(s): return gy1
    bb = _BB()
    ko2 = pcbnew.ZONE(b); ko2.SetIsRuleArea(True); ko2.SetLayer(pcbnew.B_Cu)
    ko2.SetDoNotAllowCopperPour(True); ko2.SetDoNotAllowTracks(True); ko2.SetDoNotAllowVias(True)
    ko2.SetDoNotAllowPads(False); ko2.SetDoNotAllowFootprints(False)
    o2 = ko2.Outline(); o2.NewOutline()
    for x, y in [(bb.GetX(), bb.GetY()), (bb.GetRight(), bb.GetY()), (bb.GetRight(), bb.GetBottom()), (bb.GetX(), bb.GetBottom())]:
        o2.Append(x, y)
    b.Add(ko2)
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
    for x, y in [(8.2, 10.6), (17.5, 10.6), (17.5, 26.4), (8.2, 26.4)]:
        o.Append(MM(OX + x), MM(OY + y))
    b.Add(ko)
    labels(b)
    return b, netobj

def labels(b):
    """All printed texts. Silkscreen only: `gen_pcb.py labels` applies them to the finished board without touching copper."""
    for ref in ('BT1', 'BT2'):
        b.FindFootprintByReference(ref).Reference().SetLayer(pcbnew.B_Fab)
    for d in [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT']:
        b.RemoveNative(d)
    B = pcbnew.B_SilkS
    def text(s, x, y, layer=pcbnew.F_SilkS, size=0.8, rot=0, height=None):
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
        t.SetTextSize(VECTOR2I(MM(size), MM(height or size))); t.SetTextThickness(MM((height or size) * 0.15))
        t.SetTextAngleDegrees(rot)
        t.SetMirrored(layer == B)
        b.Add(t)
    text('3V3', 9.04, 4.6); text('RX', 11.58, 4.6); text('TX', 14.12, 4.6); text('GND', 16.66, 4.6); text('BAT', 19.2, 4.6)
    text('VUSB', 2.55, 16.3); text('to GND', 2.6, 19.9)
    text('LED on', 6.0, 5.4); text('Fix', 1.3, 9.0, rot=90)
    text('CELL+', 23.75, 15.5)   # J2 is the coin-cell net without a regulator, not the same as BAT
    text('CHG', 24.1, 26.0)
    # back: nothing important under the CR2032 holder or its solder joints
    text('NEO r0.1a', 21.4, 4.6, B)
    text('CR2032/CR1220', 23.7, 10.6, B, rot=90)
    text('SB', 1.6, 9.5, B); text('RST', 1.4, 22.6, B)
    text('GND', 5.4, 32.9, B); text('VBCKP', 24.6, 27.4, B, rot=90)
    text('github.com/Khazuar/gnss-breakouts', 12.85, 31.05, B, height=1.0)
    text('CHG: ML/supercap only!', 14.35, 32.4, B)
    text('3V3 max 3.6V', 14.4, 33.55, B)
    text('BAT max 6V  CELL 3V', 14.4, 34.7, B)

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
    # RF: U1 pad 11 (left) -> straight left out of the pad row, then down to U.FL centre pin
    x11, y11 = pad_xy(b, 'U1', '11')
    xj, yj = pad_xy(b, 'J4', '1')
    # go left past the pad row, then diagonally to the U.FL pin (clear of GND pad 12)
    xk = 4.2; yk = yj - 1.0
    track(b, n['RF_IN'], [(x11, y11), (xk, y11), (xk, yk), (xj, yj)], width=0.5)
    # bias inductor tap (DNP) onto the RF line
    xl, yl = pad_xy(b, 'L1', '2')
    track(b, n['RF_IN'], [(xl, yl), (xk, yl)], width=0.3)
    # bias-T: R5 (VCC_RF) -> L1 (RF line) and filter cap C6 to GND, one column at the left edge
    xr2, yr2 = pad_xy(b, 'R5', '2'); xl1, yl1 = pad_xy(b, 'L1', '1'); xc6, yc6 = pad_xy(b, 'C6', '1')
    track(b, n['ANT_BIAS'], [(xr2, yr2), (xl1, yr2 + (xr2 - xl1)), (xl1, yl1)], width=0.3)
    track(b, n['ANT_BIAS'], [(xl1, yl1), (xc6, yl1 + (xc6 - xl1)), (xc6, yc6)], width=0.3)
    # left side: short stubs straight out of the pads, vias just outside the pad row (keeps the
    # soldering-iron side of the pad row free)
    B = pcbnew.B_Cu
    x1, y1 = pad_xy(b, 'U1', '1'); e = x1 - 1.4          # pad outer end
    xt, yt = pad_xy(b, 'TP1', '1')
    track(b, n['SAFEBOOT'], [(e, y1), (4.2, y1)], 0.25); via(b, n['SAFEBOOT'], 4.2, y1)
    track(b, n['SAFEBOOT'], [(4.2, y1), (xt, yt)], 0.25, B)
    x3, y3 = pad_xy(b, 'U1', '3'); xg, yg = pad_xy(b, 'Q1', '1')
    track(b, n['TIMEPULSE'], [(e, y3), (4.2, y3)], 0.25); via(b, n['TIMEPULSE'], 4.2, y3)
    # gate is bottom-right (Q1 rot 180); via left-below the gate, clear of the 3V3 track at x=7.2 on B.Cu
    vx, vy = xg - 0.75, yg + 0.85
    track(b, n['TIMEPULSE'], [(4.2, y3), (vx, vy)], 0.25, B); via(b, n['TIMEPULSE'], vx, vy)
    track(b, n['TIMEPULSE'], [(vx, vy), (xg, yg)], 0.25)
    x7, y7 = pad_xy(b, 'U1', '7'); xj, yj = pad_xy(b, 'JP1', '1')
    track(b, n['VDD_USB'], [(e, y7), (xj, yj)], 0.25)
    x8, y8 = pad_xy(b, 'U1', '8'); xt2, yt2 = pad_xy(b, 'TP2', '1')
    track(b, n['RESET'], [(e, y8), (4.1, y8)], 0.25); via(b, n['RESET'], 4.1, y8)
    track(b, n['RESET'], [(4.1, y8), (xt2, yt2)], 0.25, B)
    x9, y9 = pad_xy(b, 'U1', '9'); xr, yr = pad_xy(b, 'R5', '1')
    track(b, n['VCC_RF'], [(e, y9), (xr + 0.6, y9), (xr, yr)], 0.25)
    # 3V3 to the backup diode D1: bottom layer along the left, outside the CR1220 contact
    xa, ya = pad_xy(b, 'J1', '1')
    xd, yd = pad_xy(b, 'D1', '1')
    # jog right around the TIMEPULSE gate via of Q1
    track(b, n['3V3'], [(xa, ya), (7.2, 4.4), (7.2, 6.6), (8.6, 8.0), (8.6, 11.6), (7.2, 13.0), (7.2, 27.4)],
          width=0.3, layer=pcbnew.B_Cu)
    # 3V3 to the LED jumper JP2 on top, straight from J1 pin 1
    xp, yp = pad_xy(b, 'JP2', '1')
    track(b, n['3V3'], [(xa, ya), (xa - (ya - yp), yp), (xp, yp)], width=0.3)
    # fix LED chain: JP2 -> R4 (horizontal) -> LED (vertical) -> drain of Q1
    xq, yq = pad_xy(b, 'JP2', '2'); xr4, yr4 = pad_xy(b, 'R4', '1')
    track(b, n['LED_PWR'], [(xq, yq), (xq, yr4 - (xq - xr4)), (xr4, yr4)], 0.25)
    xr4b, yr4b = pad_xy(b, 'R4', '2'); xda, yda = pad_xy(b, 'D3', '2')
    track(b, n['LED_A'], [(xr4b, yr4b), (xda, yda)], 0.25)
    xdk, ydk = pad_xy(b, 'D3', '1'); xdd, ydd = pad_xy(b, 'Q1', '3')
    track(b, n['LED_K'], [(xdk, ydk), (xdk + (ydk - ydd), ydd), (xdd, ydd)], 0.25)
    via(b, n['3V3'], 7.2, 27.4)
    track(b, n['3V3'], [(7.2, 27.4), (xd, 27.4), (xd, yd)], width=0.3)

    # ---- right side, hand-planned (no crossings): TXD outermost over the header, RX_IN under it,
    # 3V3 inside, V_BCKP hops to pad 22 via the bottom side
    xj1, yj1 = pad_xy(b, 'J1', '1'); xj2, yj2 = pad_xy(b, 'J1', '2'); xj3, yj3 = pad_xy(b, 'J1', '3')
    x20, y20 = pad_xy(b, 'U1', '20'); x21, y21 = pad_xy(b, 'U1', '21')
    x22, y22 = pad_xy(b, 'U1', '22'); x23, y23 = pad_xy(b, 'U1', '23')
    pe = x20 + 1.4                                  # outer pad end, right row
    xr1a, yr1a = pad_xy(b, 'R1', '1'); xr1b, yr1b = pad_xy(b, 'R1', '2')
    track(b, n['TXD'], [(xj3, yj3), (xj3 + (yj3 - 1.0), 1.0), (21.6, 1.0), (23.4, 2.8), (23.4, y20), (pe, y20)], 0.25)
    track(b, n['RX_IN'], [(xj2, yj2), (xj2 + 1.4, yj2 + 1.4), (xr1a - 1.5, yj2 + 1.4), (xr1a, yj2 + 2.9), (xr1a, yr1a)], 0.25)
    track(b, n['RXD_M'], [(xr1b, yr1b), (xr1b, y21), (pe, y21)], 0.25)
    xc2, yc2 = pad_xy(b, 'C2', '1'); xc1, yc1 = pad_xy(b, 'C1', '1')
    yv = 5.6
    track(b, n['3V3'], [(xj1, yj1), (xj1, yv - 0.8), (xj1 + 0.8, yv), (19.0, yv), (21.2, yv + 2.2), (21.2, y23), (pe, y23)], 0.3)
    track(b, n['3V3'], [(xc2, yv), (xc2, yc2)], 0.3); track(b, n['3V3'], [(xc1, yv), (xc1, yc1)], 0.3)
    via(b, n['VB'], 21.6, y22); track(b, n['VB'], [(21.6, y22), (pe, y22)], 0.3)
    # ---- backup supply, local connections
    xa2, ya2 = pad_xy(b, 'D1', '2'); xu2, yu2 = pad_xy(b, 'U2', '2'); xc5, yc5 = pad_xy(b, 'C5', '1')
    track(b, n['VB_LDO'], [(xa2, ya2), (xu2, yu2)], 0.3); track(b, n['VB_LDO'], [(xc5, ya2), (xc5, yc5)], 0.3)
    xu3, yu3 = pad_xy(b, 'U2', '3'); xc4, yc4 = pad_xy(b, 'C4', '1')
    track(b, n['VBIN'], [(xu3, yu3), (xc4, yc4)], 0.3)
    # coin-cell tab (bottom side) straight to the D2 anodes through one via between them
    xd1, yd1 = pad_xy(b, 'D2', '1'); xd2, yd2 = pad_xy(b, 'D2', '2'); ym = (yd1 + yd2) / 2
    track(b, n['VCOIN'], [(xd1, yd1), (xd2, yd2)], 0.3); via(b, n['VCOIN'], xd1, ym)
    track(b, n['VCOIN'], [(xd1, ym), (15.0, ym)], 0.3, pcbnew.B_Cu)
    # V_BCKP collector: D1 cathode -> bottom side -> R2/C3 -> D2 cathode
    xk1, yk1 = pad_xy(b, 'D1', '3'); xk2, yk2 = pad_xy(b, 'D2', '3')
    xr2, yr2 = pad_xy(b, 'R2', '1'); xc3, yc3 = pad_xy(b, 'C3', '1')
    xv1 = xk1 - 1.35; via(b, n['VB'], xv1, yk1); track(b, n['VB'], [(xk1, yk1), (xv1, yk1)], 0.3)
    xv2 = (xr2 + xc3) / 2; yv2 = 31.15
    track(b, n['VB'], [(xr2, yr2), (xc3, yr2)], 0.3); track(b, n['VB'], [(xv2, yr2), (xv2, yv2)], 0.3); via(b, n['VB'], xv2, yv2)
    track(b, n['VB'], [(xk2, yk2), (xk2 + (yr2 - yk2), yr2), (xr2, yr2)], 0.3)
    track(b, n['VB'], [(xv1, yk1), (xv1, yk1 + 0.75), (xv1 + 1.1, yv2), (xv2, yv2)], 0.3, pcbnew.B_Cu)

def add_zone(b, net, layer, clearance=0.25):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer); z.SetNet(net)
    z.SetLocalClearance(MM(clearance))
    z.SetMinThickness(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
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
    b = pcbnew.LoadBoard(os.path.join(HERE, 'NEO_Breakout_placed.kicad_pcb'))
    import_ses(b, os.path.join(HERE, 'neo.ses'))
    gnd = b.FindNet('GND')
    for (x, y) in stitch:
        via(b, gnd, x, y, locked=False)
    add_zone(b, gnd, pcbnew.F_Cu)
    add_zone(b, gnd, pcbnew.B_Cu)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(os.path.join(HERE, 'NEO_Breakout.kicad_pcb'))
    print('finished')

if __name__ == '__main__':
    stage = sys.argv[1] if len(sys.argv) > 1 else 'place'
    if stage == 'place':
        b, n = build()
        preroute(b, n)
        b.Save(os.path.join(HERE, 'NEO_Breakout_placed.kicad_pcb'))
        print('placed')
    elif stage == 'finish':
        import json
        st = json.load(open(os.path.join(HERE, 'stitch.json'))) if os.path.exists(os.path.join(HERE, 'stitch.json')) else []
        finish(st)

    elif stage == 'labels':
        f = os.path.join(HERE, 'NEO_Breakout.kicad_pcb')
        b = pcbnew.LoadBoard(f); labels(b); b.Save(f)
        print('labels updated')
