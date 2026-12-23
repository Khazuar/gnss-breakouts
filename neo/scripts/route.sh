#!/bin/bash
set -e
cd "$(dirname "$0")/.."
FREEROUTING_JAR=${FREEROUTING_JAR:-freerouting.jar}
python3 scripts/gen_pcb.py place
mkdir -p render; python3 -c "
import pcbnew
b=pcbnew.LoadBoard('NEO_Breakout_placed.kicad_pcb')
pcbnew.ExportSpecctraDSN(b,'neo.dsn')"
python3 - <<'PY'
import re
s=open('neo.dsn').read()
m=re.search(r'\(net GND\s*\(pins[^)]*\)\s*\)', s); s=s.replace(m.group(0),'')
s=re.sub(r'(\(class kicad_default[^)]*?)\bGND\b', r'\1', s)
open('neo_nognd.dsn','w').write(s)
PY
timeout 300 xvfb-run -a java -jar "$FREEROUTING_JAR" -de neo_nognd.dsn -do neo.ses -mp 100 2>&1 | grep -iE "completed" | tail -2
rm -f stitch.json
python3 scripts/gen_pcb.py finish
python3 scripts/stitch.py NEO_Breakout.kicad_pcb
python3 scripts/gen_pcb.py finish
python3 scripts/fix_islands.py NEO_Breakout.kicad_pcb
python3 scripts/drc.py NEO_Breakout.kicad_pcb drc1.rpt
grep -E "^\[" drc1.rpt | sort | uniq -c | sort -rn | grep -v lib_footprint || true
scripts/render.sh NEO_Breakout.kicad_pcb render/board 2>&1 | tail -1
