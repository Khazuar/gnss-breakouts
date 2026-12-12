import os as _os, sys as _sys; _HERE = _os.path.dirname(_os.path.abspath(__file__)); _sys.path.insert(0, _HERE); _os.chdir(_os.path.dirname(_HERE))  # run from hardware/
import pcbnew, sys, re
b=pcbnew.LoadBoard(sys.argv[1])
if len(sys.argv)>3 and sys.argv[3]=='fill':
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.WriteDRCReport(b, sys.argv[2], pcbnew.EDA_UNITS_MILLIMETRES, True)
t=open(sys.argv[2]).read()
print(re.findall(r'\*\* Found \d+ [^*]+\*\*', t))
