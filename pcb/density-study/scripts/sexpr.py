"""Minimal s-expression reader/writer for KiCad files.

Atoms are kept as Python str. Quoted strings are wrapped in Q so they are
written back quoted. Lists are Python lists.
"""


class Q(str):
    """A quoted string atom."""


def parse(text):
    pos = 0
    n = len(text)
    stack = [[]]
    while pos < n:
        c = text[pos]
        if c in ' \t\r\n':
            pos += 1
        elif c == '(':
            stack.append([])
            pos += 1
        elif c == ')':
            done = stack.pop()
            stack[-1].append(done)
            pos += 1
        elif c == '"':
            pos += 1
            buf = []
            while text[pos] != '"':
                if text[pos] == '\\':
                    nxt = text[pos + 1]
                    buf.append({'n': '\n', 't': '\t', '"': '"', '\\': '\\'}.get(nxt, '\\' + nxt))
                    pos += 2
                else:
                    buf.append(text[pos])
                    pos += 1
            pos += 1
            stack[-1].append(Q(''.join(buf)))
        else:
            start = pos
            while pos < n and text[pos] not in ' \t\r\n()':
                pos += 1
            stack[-1].append(text[start:pos])
    assert len(stack) == 1
    return stack[0][0] if len(stack[0]) == 1 else stack[0]


def _atom(a):
    if isinstance(a, Q):
        return '"' + a.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
    if isinstance(a, float):
        s = ('%.6f' % a).rstrip('0').rstrip('.')
        return '0' if s in ('-0', '') else s
    return str(a)


def dump(node, indent=0):
    if not isinstance(node, list):
        return _atom(node)
    if all(not isinstance(x, list) for x in node):
        return '(' + ' '.join(_atom(x) for x in node) + ')'
    pad = '\t' * (indent + 1)
    head = []
    rest = []
    for i, x in enumerate(node):
        if isinstance(x, list):
            rest = node[i:]
            break
        head.append(x)
    out = '(' + ' '.join(_atom(x) for x in head)
    for x in rest:
        out += '\n' + pad + dump(x, indent + 1)
    out += '\n' + '\t' * indent + ')'
    return out


def find(node, key):
    """First child list whose head is key."""
    for x in node:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def find_all(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def load_lib_symbol(lib_path, name):
    """Return a flattened copy of a library symbol (resolves `extends`)."""
    with open(lib_path) as f:
        lib = parse(f.read())
    syms = {s[1]: s for s in find_all(lib, 'symbol')}
    sym = syms[name]
    ext = find(sym, 'extends')
    if ext is None:
        return sym
    parent = load_lib_symbol(lib_path, ext[1])
    out = [x for x in sym if not (isinstance(x, list) and x[0] == 'extends')]
    child_props = {p[1] for p in find_all(out, 'property')}
    # inherit parent flags/properties not overridden
    for x in parent[2:]:
        if isinstance(x, list) and x[0] == 'property' and x[1] not in child_props:
            out.append(x)
        elif isinstance(x, list) and x[0] == 'symbol':
            sub = list(x)
            sub[1] = Q(sub[1].replace(parent[1], name, 1))
            out.append(sub)
        elif isinstance(x, list) and x[0] in ('pin_names', 'pin_numbers', 'exclude_from_sim', 'in_bom', 'on_board') \
                and find(out, x[0]) is None:
            out.insert(2, x)
    return out
