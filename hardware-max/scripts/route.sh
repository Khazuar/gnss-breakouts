#!/bin/bash
set -e
cd "$(dirname "$0")/.."
FREEROUTING_JAR=${FREEROUTING_JAR:-freerouting.jar}
python3 scripts/gen_pcb.py place
mkdir -p render; python3 -c "
import pcbnew
b=pcbnew.LoadBoard('MAX_Breakout_placed.kicad_pcb')
pcbnew.ExportSpecctraDSN(b,'max.dsn')"
python3 - <<'PY'
import re
s=open('max.dsn').read()
# GND is poured, not routed: own net class, ignored by the router (-inc), but its prerouted
# tracks/vias stay in the DSN as obstacles
s=re.sub(r'(\(class kicad_default[^()]*?)\bGND\b', r'\1', s)
s=s.replace('    (class kicad_default', '    (class gndclass GND\n      (circuit (use_via Via[0-1]_600:300_um))\n      (rule (width 300) (clearance 200.1))\n    )\n    (class kicad_default', 1)
open('max_nognd.dsn','w').write(s)
PY
timeout 300 xvfb-run -a java -jar "$FREEROUTING_JAR" -de max_nognd.dsn -do max.ses -mp 100 -inc gndclass 2>&1 | grep -iE "completed" | tail -2
rm -f stitch.json
python3 scripts/gen_pcb.py finish
python3 scripts/stitch.py MAX_Breakout.kicad_pcb
python3 scripts/gen_pcb.py finish
python3 scripts/fix_islands.py MAX_Breakout.kicad_pcb
python3 scripts/drc.py MAX_Breakout.kicad_pcb drc1.rpt
grep -E "^\[" drc1.rpt | sort | uniq -c | sort -rn | grep -v lib_footprint || true
scripts/render.sh MAX_Breakout.kicad_pcb render/board 2>&1 | tail -1
