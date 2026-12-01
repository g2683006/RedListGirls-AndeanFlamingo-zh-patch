import struct, sys, os

def read_arc(path):
    with open(path,'rb') as f:
        data = f.read()
    assert data[:12] == b'BURIKO ARC20', data[:12]
    n = struct.unpack_from('<I', data, 12)[0]
    base = 16 + n*0x80
    ents = []
    for i in range(n):
        e = data[16+i*0x80:16+(i+1)*0x80]
        name = e[:0x60].split(b'\0')[0].decode('cp932')
        off, size = struct.unpack_from('<II', e, 0x60)
        ents.append((name, base+off, size, e[0x68:]))
    return data, ents

def update_key(st):
    key, magic = st
    v0 = (20021 * (key & 0xffff)) & 0xffffffff
    v1 = (magic | (key >> 16)) & 0xffffffff
    v1 = (v1 * 20021 + key * 346) & 0xffffffff
    v1 = (v1 + (v0 >> 16)) & 0xffff
    st[0] = ((v1 << 16) + (v0 & 0xffff) + 1) & 0xffffffff
    return v1 & 0xff

def dsc_unpack(buf):
    magic = struct.unpack_from('<H', buf, 0)[0] << 16
    key, outsize, dec_count = struct.unpack_from('<III', buf, 0x10)
    st = [key, magic]
    codes = []
    for i in range(512):
        d = (buf[0x20+i] - update_key(st)) & 0xff
        if d:
            codes.append((d, i))
    codes.sort()
    # build tree
    hn = [None]*1023  # (is_parent, code, left, right)
    nodes_index = [[0]*512, [0]*512]
    next_idx = 1; depth_nodes = 1; depth = 0; child = 0; n = 0
    while n < len(codes):
        hidx = child; child ^= 1
        existed = 0
        while n < len(codes) and codes[n][0] == depth:
            hn[nodes_index[hidx][existed]] = (False, codes[n][1], 0, 0)
            n += 1; existed += 1
        create = depth_nodes - existed
        for i in range(create):
            l = next_idx; r = next_idx+1; next_idx += 2
            nodes_index[child][i*2] = l; nodes_index[child][i*2+1] = r
            hn[nodes_index[hidx][existed+i]] = (True, 0, l, r)
        depth += 1
        depth_nodes = create*2
    out = bytearray(outsize)
    dst = 0
    pos = 0x220
    bitbuf = 0; bitcnt = 0
    L = len(buf)
    def getbits(k):
        nonlocal bitbuf, bitcnt, pos
        while bitcnt < k:
            b = buf[pos] if pos < L else 0
            pos += 1
            bitbuf = (bitbuf << 8) | b
            bitcnt += 8
        bitcnt -= k
        v = (bitbuf >> bitcnt) & ((1<<k)-1)
        bitbuf &= (1<<bitcnt)-1
        return v
    for _ in range(dec_count):
        idx = 0
        while True:
            node = hn[idx]
            bit = getbits(1)
            idx = node[3] if bit else node[2]
            if not hn[idx][0]:
                break
        code = hn[idx][1]
        if code >= 256:
            offset = getbits(12) + 2
            count = (code & 0xff) + 2
            for k in range(count):
                out[dst] = out[dst-offset]; dst += 1
        else:
            out[dst] = code; dst += 1
        if dst >= outsize: break
    return bytes(out)

def unpack_entry(raw):
    if raw[:16] in (b'DSC FORMAT 1.00\0', b'SDC FORMAT 1.00\0'):
        return dsc_unpack(raw), raw[:3].decode()
    return raw, raw[:16]

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'list':
        for p in sys.argv[2:]:
            data, ents = read_arc(p)
            print('##', os.path.basename(p), len(ents))
            for name, off, size, extra in ents:
                print(f'  {name:40s} {size:10d} {data[off:off+16]!r}')
    elif cmd == 'x':
        out = sys.argv[2]
        os.makedirs(out, exist_ok=True)
        for p in sys.argv[3:]:
            data, ents = read_arc(p)
            d = os.path.join(out, os.path.basename(p))
            os.makedirs(d, exist_ok=True)
            for name, off, size, extra in ents:
                raw = data[off:off+size]
                try:
                    dec, kind = unpack_entry(raw)
                except Exception as ex:
                    print('fail', name, ex); dec = raw
                with open(os.path.join(d, name), 'wb') as f:
                    f.write(dec)

def dsc_pack(raw, key=0x12345678):
    """Wrap data in DSC FORMAT 1.00 using a flat 8-bit Huffman code (no LZ)."""
    magic = 0x5344 << 16  # 'DS'
    st = [key, magic]
    depth = bytearray()
    for i in range(512):
        dep = 8 if i < 256 else 0
        depth.append((dep + update_key(st)) & 0xff)
    hdr = b'DSC FORMAT 1.00\0' + struct.pack('<IIII', key, len(raw), len(raw), 0)
    return hdr + bytes(depth) + bytes(raw)

def write_arc(path, entries):
    """entries: list of (name, bytes) already in final (packed) form."""
    n = len(entries)
    out = bytearray(b'BURIKO ARC20' + struct.pack('<I', n))
    off = 0
    for name, data in entries:
        nm = name.encode('cp932')
        assert len(nm) < 0x60
        out += nm + b'\0' * (0x60 - len(nm)) + struct.pack('<II', off, len(data)) + b'\0' * 0x18
        off += len(data)
    for name, data in entries:
        out += data
    with open(path, 'wb') as f:
        f.write(out)
