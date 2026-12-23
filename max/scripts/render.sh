#!/bin/bash
# render.sh board.kicad_pcb out_prefix
B=$1; O=$2
X="--exclude-drawing-sheet --page-size-mode 2"
kicad-cli pcb export svg -l F.Cu,F.SilkS,F.Mask,F.CrtYd,Edge.Cuts,F.Fab $X -o $O-front.svg $B >/dev/null 2>&1
# back: copper and silkscreen separately (kicad-cli would draw the copper over the silkscreen)
kicad-cli pcb export svg -l B.Cu,Edge.Cuts --mirror $X -o $O-back.svg $B >/dev/null 2>&1
kicad-cli pcb export svg -l B.SilkS,Edge.Cuts --mirror $X -o $O-backsilk.svg $B >/dev/null 2>&1
python3 -c "import cairosvg" 2>/dev/null || pip install -q --break-system-packages cairosvg >/dev/null 2>&1
python3 - "$O" <<'PY'
import sys, io, cairosvg
from PIL import Image
o = sys.argv[1]
cairosvg.svg2png(url=f'{o}-front.svg', write_to=f'{o}-front.png', output_width=900, background_color='white')
r = lambda s, **k: Image.open(io.BytesIO(cairosvg.svg2png(url=f'{o}-{s}.svg', output_width=900, **k))).convert('RGBA')
a, b = r('back', background_color='white'), r('backsilk')
Image.alpha_composite(a, b).convert('RGB').save(f'{o}-back.png')
PY
