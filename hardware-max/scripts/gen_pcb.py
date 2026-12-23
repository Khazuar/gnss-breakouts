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
W, H = 25.7, 31.0              # width and header like GY-NEO6MV2, 5 mm shorter
CX, CY = 12.85, 16.2           # coin cell centre (back)
UX, UY = 20.3, 15.5           # GNSS module centre (front, at the right edge)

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
# Parts are placed so that connected pads line up (straight tracks): e.g. U2/C1/D1 on 3V3,
# D1/C5/U3 on VB_LDO, U3/C4/D4 on VBIN2, D5/R2/D4 on VCHG/SCAP, D1/C3/D2 on VB.
PLACE = {
    'J1': (9.04, 2.54, 90),
    'U1': (UX, UY, 270),
    # main supply, top left
    'C7': (5.7, 4.7, 180), 'U2': (5.6, 7.4, 90), 'C1': (9.3, 11.15, 0), 'C2': (13.0, 9.9, 180),
    # fix LED + RX resistor, between header and module
    'JP2': (9.04, 6.5, 270), 'R4': (12.0, 6.6, 0), 'D3': (15.5, 6.6, 180), 'Q1': (19.8, 6.6, 180),
    'R1': (UX + 2.2, 6.7, 270),
    # V_BCKP diode OR, left column
    'D1': (4.4, 12.1, 180), 'C3': (4.235, 14.55, 0), 'D2': (4.4, 17.05, 180),
    # supercap charge
    'D5': (3.25, 22.02, 0), 'R2': (6.92, 22.02, 0),
    # battery / supercap OR + backup LDO, centre column (above J2/J3)
    'C5': (10.175, 13.05, 0), 'U3': (10.35, 15.72, 270), 'C4': (11.125, 18.39, 0), 'D4': (10.35, 21.08, 90),
    # antenna, directly below RF_IN / VCC_RF
    'J4': (UX - 3.3, 25.75, 270), 'L1': (UX - 2.51, 23.0, 180),
    'C6': (20.3, 25.1, 270), 'R5': (22.6, 25.36, 180), 'JP1': (22.75, 23.37, 0),
    # THT, bottom row (outside the coin-cell insertion path)
    'J3': (6.5, 29.6, 270), 'J2': (10.1, 29.6, 90),
    # test pads: RESET on the front next to pin 9, the others on the back beside the cell
    'TP2': (13.2, 11.9, 0),
    'BT1': (CX, CY, 270),
    'TP1': (24.4, 24.3, 0), 'TP4': (1.6, 6.6, 0), 'TP5': (24.35, 9.5, 0),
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
        if c['ref'] == 'J3':  # no room for the header silk at the board edge; the label is enough
            for g_ in list(fp.GraphicalItems()):
                if g_.GetLayer() == pcbnew.F_SilkS:
                    fp.Remove(g_)
        if c['ref'] == 'U1':
            fp.Reference().SetPosition(P(14.5, 17.5))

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
        if pad.GetNumber() == '1' and pcbnew.ToMM(pad.GetPosition().y) - OY < CY:
            pad.SetNetCode(0)
    # JLC tooling holes: 1.152 mm NPTH, 0.148 mm solder mask expansion, opposite corners
    for i, (x, y) in enumerate([(23.6, 1.2), (2.1, 25.6)]):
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
    for i, (x, y) in enumerate([(2.5, 2.5), (23.2, H - 2.5)]):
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
    for x, y in [(UX - 4.95, UY - 4.7), (UX + 4.95, UY - 4.7), (UX + 4.95, UY + 4.7), (UX - 4.95, UY + 4.7)]:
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
    text('LED', 15.5, 7.95)
    text('ANT', 25.0, 23.8, rot=90)
    text('RST', 13.2, 13.65)
    text('SCAP', 3.6, 27.6); text('+', 6.5, 27.6)
    text('+', 10.1, 27.6); text('BAT', 12.5, 27.6)
    B = pcbnew.B_SilkS
    text('SB', 24.4, 25.9, B, mirror=True)
    text('VB', 1.6, 8.3, B, mirror=True); text('GND', 24.3, 11.1, B, mirror=True)
    text('MAX r0.2', 21.3, 3.9, B, mirror=True)
    text('CR2032', 18.6, 28.4, B, mirror=True)
    # no tracks/vias under the coin cell on the back (only its own pads)
    import math
    kc = pcbnew.ZONE(b); kc.SetZoneName('COIN_CELL'); kc.SetIsRuleArea(True); kc.SetLayer(pcbnew.B_Cu)
    kc.SetDoNotAllowTracks(True); kc.SetDoNotAllowVias(True); kc.SetDoNotAllowCopperPour(False)
    kc.SetDoNotAllowPads(False); kc.SetDoNotAllowFootprints(False)
    ol = kc.Outline(); ol.NewOutline()
    for k in range(36):
        a_ = 2 * math.pi * k / 36
        ol.Append(MM(OX + CX + 10.4 * math.cos(a_)), MM(OY + CY + 10.4 * math.sin(a_)))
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
    """All signal tracks by hand; the autorouter only has to confirm that nothing is left open."""
    p = lambda ref, num: pad_xy(b, ref, num)
    def t(net, *pts, w=0.3, layer=pcbnew.F_Cu):
        track(b, n[net], list(pts), w, layer)
    # RF: U1 pad 11 straight down into the U.FL centre pin. L1 sits at a right angle to the line, its pad on the line.
    x11, y11 = p('U1', '11')
    t('RF_IN', (x11, y11 + 0.8), (x11, p('J4', '1')[1]), w=0.8)
    for x, y in [(x11 - 1.45, 22.9), (x11 - 1.45, 24.2), (x11 + 1.3, 24.2), (x11 + 1.6, 27.8)]:  # GND fence
        via(b, n['GND'], x, y)
    # antenna supply: VCC_RF -> JP1 -> R5 -> C6/L1
    x, y = p('U1', '14'); xj, yj = p('JP1', '1')
    t('VCC_RF', (x, y), (x, 22.3), (x + (yj - 22.3), yj), (xj, yj))
    t('VRF_SW', p('JP1', '2'), p('R5', '1'))
    xl, yl = p('L1', '1'); xc, yc = p('C6', '1'); xr, yr = p('R5', '2')
    t('ANT_BIAS', (xl, yl), (xc - 0.42, yc), (xc, yc), (xr - (yr - yc), yc), (xr, yr))
    # RX/TX: leave the header pads straight down, no copper between the solder joints
    xh, yh = p('J1', '2'); xr, yr = p('R1', '1')
    t('RX_IN', (xh, yh), (xh, 4.75), (xr - (yr - 4.75), 4.75), (xr, yr))
    t('RXD_M', p('R1', '2'), p('U1', '3'))
    xh, yh = p('J1', '3'); x2, y2 = p('U1', '2')
    t('TXD', (xh, yh), (xh, 4.15), (x2 - 1.5, 4.15), (x2, 5.65), (x2, y2))
    # fix LED
    xq, yq = p('Q1', '1'); x4, y4 = p('U1', '4')
    t('TIMEPULSE', (xq, yq), (x4, yq + (x4 - xq)), (x4, y4))
    t('LED_K', p('Q1', '3'), p('D3', '1')); t('LED_A', p('D3', '2'), p('R4', '2'))
    t('LED_PWR', (p('JP2', '2')[0], 6.85), (p('R4', '1')[0], 6.85))
    # VIN: header -> JP2, C7, U2, and down the left edge to D5
    x, y = p('J1', '1'); xc, yc = p('C7', '1'); xu, yu = p('U2', '3'); xd, yd = p('D5', '1')
    t('VIN', (x, y), p('JP2', '1')); t('VIN', (x, yc), (xc, yc), (xu, yc + (xc - xu)), (xu, yu))
    t('VIN', (xu, 5.75), (xd + 0.7, 5.75), (xd, 6.45), (xd, yd), p('D5', '2'))
    # 3V3: straight from U2 to V_IO/VCC, branches down to C2 and to C1/D1
    x2, y2 = p('U2', '2'); x7, y7 = p('U1', '7'); x8, y8 = p('U1', '8')
    t('3V3', (x2, 8.6), (x7, 8.6), (x7, y7)); t('3V3', (x8, 8.6), (x8, y8))
    t('3V3', (p('C2', '1')[0], 8.6), p('C2', '1'))
    t('3V3', (x2, y2), (x2, p('C1', '1')[1])); t('3V3', p('D1', '2'), p('C1', '1'))
    # V_BCKP: pocket between LED row and 3V3 line, then on the back to TP4 and down to D1/C3/D2
    x6, y6 = p('U1', '6'); xd, yd = p('D1', '3')
    t('VB', (x6, y6), (x6, 8.9), (x6 - 0.8, 8.1), (8.2, 8.1), (7.1, 7.0), (7.1, 6.6)); via(b, n['VB'], 7.1, 6.6)
    t('VB', (7.1, 6.6), p('TP4', '1'), layer=pcbnew.B_Cu); via(b, n['VB'], xd, 6.6)
    t('VB', (xd, 6.6), (xd, yd), p('C3', '1'), p('D2', '3'))
    # RESET / SAFEBOOT test pads
    x, y = p('U1', '9'); xt, yt = p('TP2', '1'); t('RESET', (x, 10.6), (xt + (yt - 10.6), 10.6), (xt, yt))
    x, y = p('U1', '18'); xt, yt = p('TP1', '1')
    t('SAFEBOOT', (x, y), (x, 22.7)); via(b, n['SAFEBOOT'], x, 22.7)
    t('SAFEBOOT', (x, 22.7), (x, yt - (x - xt)), (xt, yt), layer=pcbnew.B_Cu)
    # backup supply
    t('VB_LDO', p('D1', '1'), p('C5', '1'), p('U3', '2'))
    t('VBIN2', p('U3', '3'), p('D4', '3'))
    t('VCHG', p('D5', '3'), p('R2', '1')); t('SCAP', p('R2', '2'), p('D4', '1'))
    x, y = p('R2', '2'); xj, yj = p('J3', '1'); t('SCAP', (x, y), (x, yj - (x - xj)), (xj, yj))
    x, y = p('D4', '2'); xj, yj = p('J2', '1'); t('VBAT', (x, y), (x, 26.0), (xj, 26.0 + (x - xj)), (xj, yj))
    # coin cell: holder tab -> via -> between the pads of R2 -> D2
    x, y = p('D2', '1'); x2, y2 = p('D2', '2'); xr = 6.92; yt = max(q.GetPosition().y for q in b.FindFootprintByReference('BT1').Pads() if q.GetNumber() == '1')
    yt = pcbnew.ToMM(yt) - OY
    t('VCOIN', (x2, y2), (x, y), (xr, y + (xr - x)), (xr, 26.0)); via(b, n['VCOIN'], xr, 26.0)
    t('VCOIN', (xr, 26.0), (xr + (yt - 26.0), yt), (CX, yt), layer=pcbnew.B_Cu)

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
    for z in b.Zones():
        if z.GetZoneName() == 'COIN_CELL':
            z.SetDoNotAllowVias(False)
            bad = [v for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() != 'GND'
                   and (v.GetPosition() - P(CX, CY)).EuclideanNorm() < MM(10.4)]
            assert not bad, 'non-GND via under the coin cell'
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

