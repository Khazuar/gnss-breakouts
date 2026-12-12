"""Generate a label-based KiCad 7 schematic from design.py."""
import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from hardware/
import uuid
from sexp import Sym, dump, find, findall
import libs
from design import COMPONENTS, PWR_FLAGS

PROJECT = 'NEO_Breakout'
ROOT = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'obs-neo-breakout-root'))

def U(*k):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, 'obs-neo/' + '/'.join(map(str, k))))

def S(x):
    return Sym(x)

def snap(v):
    return round(v / 1.27) * 1.27

# placement (schematic coordinates, mm). Grouped by function.
PLACE = {
    'U1': (110.49, 97.79),
    'J1': (30.48, 60.96), 'R1': (55.88, 57.15), 'C1': (55.88, 80.01), 'C2': (68.58, 80.01),
    'U2': (180.34, 50.8), 'C4': (165.1, 63.5), 'C5': (198.12, 63.5),
    'D1': (220.98, 50.8), 'D2': (220.98, 83.82), 'R2': (241.3, 95.25), 'C3': (241.3, 63.5),
    'JP4': (205.74, 101.6), 'J2': (180.34, 81.28), 'BT1': (190.5, 104.14), 'BT2': (165.1, 104.14), 'JP3': (177.8, 93.98),
    'J4': (45.72, 152.4), 'R5': (63.5, 128.27), 'L1': (78.74, 128.27), 'C6': (71.12, 138.43),
    'Q1': (190.5, 154.94), 'D3': (190.5, 139.7), 'R4': (190.5, 127.0), 'JP2': (190.5, 116.84),
    'JP1': (55.88, 104.14),
    'TP1': (220.98, 125.73), 'TP2': (233.68, 125.73), 'TP4': (259.08, 125.73),
    'TP5': (271.78, 125.73),

}

TEXTS = [
    ((20.32, 25.4), 'NEO Breakout  -  Rev 0.1\n'
     'Fits NEO-6M, NEO-M8N and NEO-F10N (same footprint).\n'
     'J1 like GY-NEO6MV2: 3V3 RX TX GND, plus pin 5 = V_BCKP input (3...5.5 V, optional).\n'
     'VCC 3.3 V only! No regulator in VCC (u-blox: no resistors/inductors in VCC).', 1.6),
    ((152.4, 30.48), 'Backup supply V_BCKP (diode OR):\n'
     'VCC -> D1a,  V_BCKP pin -> LDO U2 -> D1b,  battery (BT1/BT2/J2) -> D2.\n'
     'JP4 CHG closed: battery charges from V_BCKP via R2 (~3.0 V, <1 mA). BAV70: low leakage.\n'
     'Close JP4 ONLY with ML2032 / ML1220 or a supercap (>= 3.3 V). Never with CR cells!', 1.27),
    ((20.32, 120.65), 'Antenna: passive, directly at J4.\n'
     'Active antenna: VCC_RF -> R5 (10R) -> L1 (47 nH bias-T, DNP) -> RF line; C6 filters the supply.\n'
     'Fit L1 only for an active antenna (e.g. Murata LQG18HN47NJ00D, >300 mA).', 1.27),
    ((88.9, 165.1), 'Fix LED via MOSFET: on the F10N, TIMEPULSE is tied to SAFEBOOT_N\n'
     'via 1k internally and must not be pulled low at startup.\n'
     'Cut JP2 = LED off (saves power).', 1.27),
    ((88.9, 152.4), 'JP3 = solder bridge between the BT2 and BT1 tab on the PCB.\nClose only when a CR1220 is fitted (never with a CR2032).', 1.27),
    ((20.32, 101.6), 'JP1: NEO-M8N/6M close (VDD_USB to GND),\nNEO-F10N leave open (pin 7 = Reserved).', 1.27),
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
           [S('title_block'), [S('title'), 'NEO Breakout'], [S('date'), '2026-11-17'],
            [S('rev'), '0.1'], [S('comment'), 1, 'NEO-6M / NEO-M8N / NEO-F10N, V_BCKP options']],
           [S('lib_symbols')] + list(lib_syms.values())]
    sch += items
    sch.append([S('sheet_instances'), [S('path'), '/', [S('page'), '1']]])
    open(f'{PROJECT}.kicad_sch', 'w').write(dump(sch) + '\n')
    print('written', len(items), 'items')

if __name__ == '__main__':
    main()
