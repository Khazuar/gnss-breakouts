#!/usr/bin/env python3
"""Build JLCPCB fabrication outputs for the NEO Breakout.

Two variants from the same board file:
  standard     - top side only, all passives/LED/U.FL/LDO assembled.
                 NEO module, L1, pin header and coin-cell holders are hand-soldered.
  with-module  - like standard, plus the NEO module (U1) and the antenna-bias
                 inductor L1 assembled by JLC (U1 has no LCSC number on purpose:
                 pick NEO-F10N / NEO-M9N / NEO-M8N in the JLC catalog).

The variants differ in the top paste layer (U1/L1 pads), BOM and CPL.
"""
import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from hardware/
import csv, math, os, shutil, subprocess, sys, tempfile, zipfile
import pcbnew
from design import COMPONENTS

BOARD = 'NEO_Breakout.kicad_pcb'
OUT = '../fab'
DOCS = '../docs'
ROT_FIX_PKG = {'SOT-23': 180}   # KiCad -> JLC rotation corrections
ROT_FIX_REF = {'J4': 270}       # U.FL (C88374), checked in the JLC preview
# JLC's U.FL model is centred differently from the KiCad footprint origin:
# shift towards the signal pad (footprint -X), in mm, footprint coordinates.
POS_FIX_REF = {'J4': (-0.25, 0.0)}
VARIANTS = {'standard': {'antenna'}, 'with-module': {'module', 'antenna'}}


def run(*args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL)


def build(variant, opts):
    d = os.path.join(OUT, variant)
    gd = os.path.join(d, 'gerber')
    os.makedirs(gd)
    tmp = tempfile.mkdtemp()
    brd_path = os.path.join(tmp, 'NEO_Breakout.kicad_pcb')
    b = pcbnew.LoadBoard(BOARD)
    asm = {c['ref']: c for c in COMPONENTS if c['jlc'] or c.get('opt') in opts}
    for c in asm.values():
        if c['jlc']:
            continue
        fp = b.FindFootprintByReference(c['ref'])
        fp.SetAttributes(fp.GetAttributes() & ~pcbnew.FP_EXCLUDE_FROM_POS_FILES & ~pcbnew.FP_EXCLUDE_FROM_BOM)
        for p in fp.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.IsOnLayer(pcbnew.F_Cu):
                ls = p.GetLayerSet(); ls.AddLayer(pcbnew.F_Paste); p.SetLayerSet(ls)
    b.Save(brd_path)

    run('kicad-cli', 'pcb', 'export', 'gerbers', '-l', 'F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts',
        '--subtract-soldermask', '-o', gd + '/', brd_path)
    run('kicad-cli', 'pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '--generate-map',
        '--map-format', 'gerberx2', '-o', gd + '/', brd_path)
    pos = os.path.join(tmp, 'pos.csv')
    run('kicad-cli', 'pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'front', '-o', pos, brd_path)

    with zipfile.ZipFile(os.path.join(d, f'NEO_Breakout_{variant}_Gerber.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(gd)):
            z.write(os.path.join(gd, f), f)

    rows = list(csv.DictReader(open(pos)))
    with open(os.path.join(d, f'NEO_Breakout_{variant}_CPL.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for r in rows:
            if r['Ref'] not in asm:
                continue
            rot = (float(r['Rot']) + ROT_FIX_PKG.get(r['Package'], 0) + ROT_FIX_REF.get(r['Ref'], 0)) % 360
            x, y = float(r['PosX']), float(r['PosY'])     # pos file: Y up, rotation CCW
            dx, dy = POS_FIX_REF.get(r['Ref'], (0.0, 0.0))
            a = math.radians(float(r['Rot']))
            x += dx * math.cos(a) + dy * math.sin(a)        # footprint coords are Y down
            y += dx * math.sin(a) - dy * math.cos(a)
            w.writerow([r['Ref'], f"{x:.4f}mm", f"{y:.4f}mm", 'Top', f"{rot:g}"])
    got = {r['Ref'] for r in rows}
    assert got == set(asm), got ^ set(asm)

    groups = {}
    for c in asm.values():
        comment = c.get('bom') or c['value']
        lcsc = c.get('assy_lcsc', c['lcsc']) if c.get('opt') else c['lcsc']
        groups.setdefault((comment, c['fp'].split(':')[1], lcsc), []).append(c['ref'])
    with open(os.path.join(d, f'NEO_Breakout_{variant}_BOM.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for (v, fp, l), refs in sorted(groups.items(), key=lambda x: sorted(x[1])[0]):
            w.writerow([v, ','.join(sorted(refs)), fp, l])
    shutil.rmtree(gd)
    shutil.rmtree(tmp)
    print(f'{variant}: {len(asm)} parts')


if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True)
    for v, o in VARIANTS.items():
        build(v, o)
    docs = DOCS
    os.makedirs(docs, exist_ok=True)
    run('kicad-cli', 'pcb', 'export', 'pdf', '-l', 'F.Cu,F.SilkS,F.Fab,Edge.Cuts', '--ibt',
        '-o', os.path.join(docs, 'NEO_Breakout_1to1_PaperTest.pdf'), BOARD)
    run('kicad-cli', 'pcb', 'export', 'pdf', '-l', 'B.Cu,B.SilkS,B.Fab,Edge.Cuts', '--mirror',
        '-o', os.path.join(docs, 'NEO_Breakout_Bottom.pdf'), BOARD)
    run('kicad-cli', 'sch', 'export', 'pdf', '-o', os.path.join(docs, 'NEO_Breakout_Schematic.pdf'),
        BOARD.replace('.kicad_pcb', '.kicad_sch'))
