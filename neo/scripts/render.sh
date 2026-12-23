#!/bin/bash
# render.sh board.kicad_pcb out_prefix
B=$1; O=$2
kicad-cli pcb export svg -l F.Cu,F.SilkS,F.Mask,F.CrtYd,Edge.Cuts,F.Fab --exclude-drawing-sheet --page-size-mode 2 -o $O-front.svg $B >/dev/null 2>&1
kicad-cli pcb export svg -l B.Cu,B.SilkS,B.CrtYd,Edge.Cuts --mirror --exclude-drawing-sheet --page-size-mode 2 -o $O-back.svg $B >/dev/null 2>&1
for s in front back; do python3 -c "
import cairosvg" 2>/dev/null || pip install -q --break-system-packages cairosvg >/dev/null 2>&1; python3 -c "
import cairosvg; cairosvg.svg2png(url='$O-$s.svg', write_to='$O-$s.png', output_width=900, background_color='white')"  2>/dev/null; done
