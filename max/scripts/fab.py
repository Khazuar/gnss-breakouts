#!/usr/bin/env python3
"""Build the JLCPCB fabrication outputs (Gerber zip, BOM, CPL) for the MAX Breakout.

One variant, top side only, everything assembled including the MAX-M10S (U1, LCSC C4153167).
For a MAX-F10S, swap the part on the JLC BOM page. Only the pin headers and the coin-cell
holder are hand-soldered.
"""
import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from max/
import csv, math, os, shutil, subprocess, sys, tempfile, zipfile
from design import COMPONENTS

BOARD = 'MAX_Breakout.kicad_pcb'
OUT = '../fab/max'
DOCS = 'docs'
ROT_FIX_PKG = {'SOT-23': 180}   # KiCad -> JLC rotation corrections
ROT_FIX_REF = {'J4': 270}       # U.FL (C88374), checked in the JLC preview
# JLC's U.FL model is centred differently from the KiCad footprint origin:
# shift towards the signal pad (footprint -X), in mm, footprint coordinates.
POS_FIX_REF = {'J4': (-0.25, 0.0)}


def run(*args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL)


def build():
    d = OUT
    gd = os.path.join(d, 'gerber')
    os.makedirs(gd)
    tmp = tempfile.mkdtemp()
    asm = {c['ref']: c for c in COMPONENTS if c['jlc']}

    run('kicad-cli', 'pcb', 'export', 'gerbers', '-l', 'F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts',
        '--subtract-soldermask', '-o', gd + '/', BOARD)
    run('kicad-cli', 'pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '--generate-map',
        '--map-format', 'gerberx2', '-o', gd + '/', BOARD)
    pos = os.path.join(tmp, 'pos.csv')
    run('kicad-cli', 'pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'front', '-o', pos, BOARD)

    with zipfile.ZipFile(os.path.join(d, 'MAX_Breakout_Gerber.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(gd)):
            z.write(os.path.join(gd, f), f)

    rows = list(csv.DictReader(open(pos)))
    with open(os.path.join(d, 'MAX_Breakout_CPL.csv'), 'w', newline='') as f:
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
        groups.setdefault((comment, c['fp'].split(':')[1], c['lcsc']), []).append(c['ref'])
    with open(os.path.join(d, 'MAX_Breakout_BOM.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for (v, fp, l), refs in sorted(groups.items(), key=lambda x: sorted(x[1])[0]):
            w.writerow([v, ','.join(sorted(refs)), fp, l])
    shutil.rmtree(gd)
    shutil.rmtree(tmp)
    print(f'MAX Breakout: {len(asm)} parts')


if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True)
    build()
    docs = DOCS
    os.makedirs(docs, exist_ok=True)
    run('kicad-cli', 'pcb', 'export', 'pdf', '-l', 'F.Cu,F.SilkS,F.Fab,Edge.Cuts', '--ibt',
        '-o', os.path.join(docs, 'MAX_Breakout_1to1_PaperTest.pdf'), BOARD)
    run('kicad-cli', 'pcb', 'export', 'pdf', '-l', 'B.Cu,B.SilkS,B.Fab,Edge.Cuts', '--mirror',
        '-o', os.path.join(docs, 'MAX_Breakout_Bottom.pdf'), BOARD)
    run('kicad-cli', 'sch', 'export', 'pdf', '-o', os.path.join(docs, 'MAX_Breakout_Schematic.pdf'),
        BOARD.replace('.kicad_pcb', '.kicad_sch'))
