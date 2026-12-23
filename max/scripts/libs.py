"""Load and flatten KiCad library symbols."""
import copy
from sexp import parse, find, findall, Sym

SYMDIR = '/usr/share/kicad/symbols'
_cache = {}

def _lib(lib):
    if lib not in _cache:
        _cache[lib] = parse(open(f'{SYMDIR}/{lib}.kicad_sym').read())[0]
    return _cache[lib]

def _raw(lib, name):
    for s in findall(_lib(lib), 'symbol'):
        if s[1] == name:
            return s
    raise KeyError(f'{lib}:{name}')

def load(libid):
    """Return flattened symbol s-expr named 'Lib:Name' (for embedding in lib_symbols)."""
    lib, name = libid.split(':')
    s = copy.deepcopy(_raw(lib, name))
    ext = find(s, 'extends')
    if ext:
        parent = load(f'{lib}:{ext[1]}')
        pname = parent[1].split(':')[1]
        flat = copy.deepcopy(parent)
        # replace properties by child's ones
        flat = [e for e in flat if not (isinstance(e, list) and e and e[0] == 'property')]
        props = findall(s, 'property')
        # insert props after header items
        idx = next(i for i, e in enumerate(flat) if isinstance(e, list) and e and e[0] == 'symbol')
        flat[idx:idx] = props
        # rename units
        for u in findall(flat, 'symbol'):
            u[1] = u[1].replace(pname, name)
        s = flat
    s[1] = f'{lib}:{name}'
    # unit names must not carry lib prefix
    for u in findall(s, 'symbol'):
        if ':' in u[1]:
            u[1] = u[1].split(':')[1]
    return s

def pins(sym):
    """List of dicts: number, name, x, y, angle, type, unit."""
    out = []
    for u in findall(sym, 'symbol'):
        unit = int(u[1].rsplit('_', 2)[-2])
        for p in findall(u, 'pin'):
            at = find(p, 'at')
            name = find(p, 'name')[1]
            num = find(p, 'number')[1]
            out.append(dict(number=num, name=name, x=float(at[1]), y=float(at[2]),
                            angle=float(at[3]) if len(at) > 3 else 0.0, type=str(p[1]), unit=unit))
    return out

if __name__ == '__main__':
    for l in ['Regulator_Linear:XC6206PxxxMR', 'Diode:BAT54C', 'Diode:BAV70', 'Transistor_FET:2N7002', 'Device:LED',
              'Device:Battery_Cell', 'Device:C_Polarized', 'Connector:Conn_Coaxial', 'Jumper:SolderJumper_2_Open']:
        s = load(l)
        print(l, [(p['number'], p['name'], p['type']) for p in pins(s)])
