"""Generate a label-based KiCad 7 schematic from design.py."""
import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from max/
import uuid
from sexp import Sym, dump, find, findall
import libs
from design import COMPONENTS, PWR_FLAGS

PROJECT = 'MAX_Breakout'
ROOT = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'obs-max-breakout-root'))

def U(*k):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, 'obs-max/' + '/'.join(map(str, k))))

def S(x):
    return Sym(x)

def snap(v):
    return round(v / 1.27) * 1.27

# placement (schematic coordinates, mm). Grouped by function.
PLACE = {
    'U1': (110.49, 97.79),
    'J1': (30.48, 60.96), 'R1': (55.88, 57.15),
    'U2': (60.96, 30.48), 'C7': (45.72, 40.64), 'C1': (76.2, 40.64), 'C2': (88.9, 40.64), 'JP2': (190.5, 116.84),
    'D5': (152.4, 30.48), 'R2': (167.64, 30.48), 'J3': (182.88, 45.72), 'J2': (152.4, 60.96),
    'D4': (198.12, 50.8), 'C4': (213.36, 63.5), 'U3': (228.6, 50.8), 'C5': (246.38, 63.5),
    'D1': (259.08, 76.2), 'D2': (259.08, 101.6), 'C3': (271.78, 88.9), 'BT1': (241.3, 104.14),
    'J4': (45.72, 152.4), 'JP1': (55.88, 120.65), 'R5': (63.5, 128.27), 'L1': (78.74, 128.27), 'C6': (71.12, 138.43),
    'Q1': (190.5, 154.94), 'D3': (190.5, 139.7), 'R4': (190.5, 127.0),
    'TP1': (220.98, 125.73), 'TP2': (233.68, 125.73), 'TP4': (259.08, 125.73), 'TP5': (271.78, 125.73),
}

TEXTS = [
    ((20.32, 15.24), 'MAX Breakout  -  Rev 0.2 (first MAX revision)\n'
     'Fits MAX-M10S and MAX-F10S (same pinout). VIO_SEL open = 3.3 V I/O.\n'
     'J1 like GY-NEO6MV2: VIN RX TX GND, plus BAT (same net as J2). VIN 3.3...6 V -> U2 (XC6206, 3.3 V).', 1.6),
    ((137.16, 15.24), 'Backup supply V_BCKP (diode OR, nothing is ever charged except the supercap):\n'
     'VIN -> D5 -> R2 (100R) -> supercap on J3 (optional, 5.5 V type).\n'
     'Supercap / ext. battery J2 (2.2...6 V) -> D4 -> U3 (XC6206) -> D1a.\n'
     '3V3 -> D1b.   Coin cell BT1 -> D2 (own diode, no LDO, never charged).', 1.27),
    ((20.32, 165.1), 'Antenna: VCC_RF -> JP1 (ANT PWR, bridged) -> R5 (10R) -> L1 (47 nH bias-T) -> RF line.\n'
     'Cut JP1 for passive antennas with a DC short to GND.', 1.27),
    ((152.4, 165.1), 'Fix LED via MOSFET: TIMEPULSE is shared with SAFEBOOT_N\n'
     'and must not be pulled low at startup. LED runs from VIN.\nCut JP2 = LED off.', 1.27),
]

def prop(name, value, at, hide=False, size=1.27, justify=None):
    eff = [S('effects'), [S('font'), [S('size'), size, size]]]
    if justify:
        eff.append([S('justify')] + [S(j) for j in justify])
    if hide:
        eff.append(S('hide'))
    return [S('property'), name, value, [S('at'), at[0], at[1], 0], eff]

def main():
    lib_syms = {}
    items = []
    for c in COMPONENTS:
        lib_syms.setdefault(c['sym'], libs.load(c['sym']))
    lib_syms['power:PWR_FLAG'] = libs.load('power:PWR_FLAG')

    def place_symbol(libid, ref, value, fp, at, extra_props, pins_nets, dnp=False, in_bom=True, key=None):
        sym = lib_syms[libid]
        X, Y = at
        pins = libs.pins(sym)
        ys = [p['y'] for p in pins] or [0]
        top = Y - max(ys) - 2.54
        bot = Y - min(ys) + 2.54
        vertical = all(p['angle'] in (90.0, 270.0) for p in pins) and len(pins) <= 3 and libid != 'power:PWR_FLAG'
        if vertical:
            ref_at, val_at, just = (X + 2.54, Y - 1.27), (X + 2.54, Y + 1.27), ['left']
        else:
            ref_at, val_at, just = (X, top), (X, bot), None
        node = [S('symbol'), [S('lib_id'), libid], [S('at'), X, Y, 0], [S('unit'), 1],
                [S('in_bom'), S('yes' if in_bom else 'no')], [S('on_board'), S('yes' if fp or libid == 'power:PWR_FLAG' else 'no')], [S('dnp'), S('yes' if dnp else 'no')],
                [S('uuid'), U('sym', key or ref)]]
        node.append(prop('Reference', ref, ref_at, justify=just))
        node.append(prop('Value', value, val_at, justify=just))
        node.append(prop('Footprint', fp, (X, Y), hide=True))
        node.append(prop('Datasheet', '', (X, Y), hide=True))
        for k, v in extra_props.items():
            node.append(prop(k, v, (X, Y), hide=True))
        for p in pins:
            node.append([S('pin'), p['number'], [S('uuid'), U('pin', key or ref, p['number'])]])
        node.append([S('instances'), [S('project'), PROJECT, [S('path'), '/' + ROOT, [S('reference'), ref], [S('unit'), 1]]]])
        items.append(node)
        # labels / no-connects at pin ends
        for p in pins:
            px, py = X + p['x'], Y - p['y']
            net = pins_nets.get(p['number'], 'NOPIN')
            if net == 'NOPIN':
                continue
            if net is None:
                items.append([S('no_connect'), [S('at'), px, py], [S('uuid'), U('nc', key or ref, p['number'])]])
                continue
            la = (p['angle'] + 180) % 360
            just = 'left' if la in (0, 90) else 'right'
            items.append([S('label'), net, [S('at'), px, py, la], [S('fields_autoplaced')],
                          [S('effects'), [S('font'), [S('size'), 1.27, 1.27]], [S('justify'), S(just), S('bottom')]],
                          [S('uuid'), U('lbl', key or ref, p['number'])]])

    for c in COMPONENTS:
        extra = {'LCSC': c.get('assy_lcsc', c['lcsc']) if c.get('bom') else c['lcsc'],
                 'JLC': 'ja' if c['jlc'] else ('optional' if c.get('bom') else 'nein (Hand)'), 'Hinweis': c['note']}
        if c.get('bom'): extra['BOM'] = c['bom']
        dnp = ('optional' in c['value'])
        place_symbol(c['sym'], c['ref'], c['value'], c['fp'], PLACE[c['ref']], extra, c['pins'], dnp=dnp,
                     in_bom=not c['ref'].startswith('H'))
    # power flags
    for i, net in enumerate(PWR_FLAGS):
        at = (snap(20.32 + 15.24 * i), 182.88)
        place_symbol('power:PWR_FLAG', f'#FLG0{i+1}', 'PWR_FLAG', '', at, {}, {'1': net}, in_bom=False, key=f'flg{i}')
    for (x, y), t, size in TEXTS:
        items.append([S('text'), t, [S('at'), x, y, 0],
                      [S('effects'), [S('font'), [S('size'), size, size]], [S('justify'), S('left'), S('bottom')]],
                      [S('uuid'), U('txt', t[:20])]])

    sch = [S('kicad_sch'), [S('version'), 20230121], [S('generator'), S('eeschema')], [S('uuid'), ROOT],
           [S('paper'), 'A4'],
           [S('title_block'), [S('title'), 'MAX Breakout'], [S('date'), '2026-12-15'],
            [S('rev'), '0.2'], [S('comment'), 1, 'MAX-M10S / MAX-F10S, V_BCKP options']],
           [S('lib_symbols')] + list(lib_syms.values())]
    sch += items
    sch.append([S('sheet_instances'), [S('path'), '/', [S('page'), '1']]])
    open(f'{PROJECT}.kicad_sch', 'w').write(dump(sch) + '\n')
    print('written', len(items), 'items')

if __name__ == '__main__':
    main()
