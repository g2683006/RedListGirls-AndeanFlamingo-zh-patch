import struct, sys
def parse(path):
    d = open(path,'rb').read()
    p = 0
    nsec = struct.unpack_from('<I', d, p)[0]; p += 4
    secs = []
    for s in range(nsec):
        e = d.index(b'\0', p); name = d[p:e].decode('utf-8'); p = e+1
        n = struct.unpack_from('<I', d, p)[0]; p += 4
        items = []
        for i in range(n):
            e = d.index(b'\0', p); k = d[p:e].decode('utf-8'); p = e+1
            e = d.index(b'\0', p); v = d[p:e].decode('utf-8'); p = e+1
            items.append((k, v))
        secs.append((name, items))
    assert p == len(d), (p, len(d))
    return nsec, secs
def build(secs):
    out = bytearray(struct.pack('<I', len(secs)))
    for name, items in secs:
        out += name.encode('utf-8') + b'\0' + struct.pack('<I', len(items))
        for k, v in items:
            assert '\0' not in k and '\0' not in v
            out += k.encode('utf-8') + b'\0' + v.encode('utf-8') + b'\0'
    return bytes(out)
if __name__ == '__main__':
    for path in sys.argv[1:]:
        nsec, secs = parse(path)
        print('##', path, nsec)
        for name, items in secs:
            print('  ', name, len(items))
