import struct, sys
OPS = {0x0000:'i',0x0001:'c',0x0002:'i',0x0003:'s',0x0008:'i',0x0009:'i',0x000A:'i',
       0x0017:'i',0x0019:'i',0x003F:'i',0x007B:'iii',0x007E:'i',0x007F:'si'}
def load(path):
    d = open(path,'rb').read()
    assert d.startswith(b'BurikoCompiledScriptVer1.00\0')
    hs = struct.unpack_from('<I', d, 0x1c)[0]
    code0 = 0x1c + hs
    nfunc = struct.unpack_from('<I', d, 0x20)[0]
    p = 0x24; funcs = []
    for i in range(nfunc):
        e = d.index(b'\0', p); funcs.append(d[p:e].decode('cp932')); p = e+1
    return d, code0, funcs
def cstr(d, off):
    e = d.index(b'\0', off); return d[off:e].decode('cp932', 'replace')
def disasm(d, code0):
    p = code0; out = []
    strmin = len(d)
    while p < strmin and p + 4 <= len(d):
        op = struct.unpack_from('<I', d, p)[0]
        tmpl = OPS.get(op, '')
        args = []
        q = p + 4
        for t in tmpl:
            v = struct.unpack_from('<I', d, q)[0]; q += 4
            if t == 's' or (op == 0x7e) or (op == 0x7b and len(args) == 2):
                strmin = min(strmin, code0 + v)
            if t == 's':
                args.append(('s', v, cstr(d, code0+v)))
            else:
                args.append((t, v))
        out.append((p - code0, op, args))
        p = q
    return out, strmin
if __name__ == '__main__':
    d, code0, funcs = load(sys.argv[1])
    print('funcs', funcs)
    ins, strmin = disasm(d, code0)
    for off, op, args in ins:
        a = ' '.join(f'"{x[2]}"' if x[0]=='s' else hex(x[1]) for x in args)
        print(f'{off:06x}  {op:04x}  {a}')
