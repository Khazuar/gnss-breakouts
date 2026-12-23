"""Minimal S-expression parser/serializer for KiCad files."""
import re

class Sym(str):
    """Unquoted atom."""
    pass

_tok = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)', re.S)

def parse(text):
    pos = 0
    stack = [[]]
    for m in _tok.finditer(text):
        t = m.group(1)
        if t == '(':
            stack.append([])
        elif t == ')':
            lst = stack.pop()
            stack[-1].append(lst)
        elif t.startswith('"'):
            stack[-1].append(t[1:-1].replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\'))
        else:
            stack[-1].append(Sym(t))
    return stack[0]

def q(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'

def dump(x, indent=0):
    if isinstance(x, list):
        if not x:
            return '()'
        simple = all(not isinstance(e, list) for e in x)
        if simple:
            return '(' + ' '.join(dump(e) for e in x) + ')'
        parts = []
        head = []
        for e in x:
            if not isinstance(e, list) and not parts:
                head.append(dump(e))
            else:
                parts.append(e)
        s = '(' + ' '.join(head)
        for e in parts:
            s += '\n' + '  ' * (indent + 1) + dump(e, indent + 1)
        s += '\n' + '  ' * indent + ')'
        return s
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, bool):
        return 'yes' if x else 'no'
    if isinstance(x, (int, float)):
        if isinstance(x, float):
            r = f'{x:.4f}'.rstrip('0').rstrip('.')
            return r if r not in ('-0', '') else '0'
        return str(x)
    return q(str(x))

def find(lst, key):
    for e in lst:
        if isinstance(e, list) and e and e[0] == key:
            return e
    return None

def findall(lst, key):
    return [e for e in lst if isinstance(e, list) and e and e[0] == key]
