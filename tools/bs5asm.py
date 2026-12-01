# Reassemble BurikoCompiledScriptVer1.00 with code insertion support.
import struct
from bs5 import load, disasm, OPS, cstr

class Ins:
    def __init__(self, op, args, orig=None):
        self.op = op; self.args = args; self.orig = orig  # args: list of (type, value)
    def size(self):
        return 4 + 4*len(OPS.get(self.op, ''))

def parse(path):
    d, code0, funcs = load(path)
    ins, strmin = disasm(d, code0)
    lst = []
    for off, op, args in ins:
        a = []
        for x in args:
            if x[0] == 's': a.append(('s', x[2]))
            else: a.append((x[0], x[1]))
        lst.append(Ins(op, a, off))
    # 0x7e / 0x7b third operand reference strings by offset too -> resolve
    for i in lst:
        if i.op == 0x7e:
            i.args = [('S', cstr(d, code0 + i.args[0][1]))]
        elif i.op == 0x7b:
            i.args = [i.args[0], i.args[1], ('S', cstr(d, code0 + i.args[2][1]))]
    header = d[:code0]
    return header, lst

def assemble(header, lst):
    # compute new offsets
    pos = 0; newoff = {}
    for i in lst:
        if i.orig is not None: newoff[i.orig] = pos
        if getattr(i, 'label', None): newoff[i.label] = pos
        i.new = pos
        pos += i.size()
    codesize = pos
    strings = {}; strbuf = bytearray()
    def sref(s):
        if s not in strings:
            strings[s] = codesize + len(strbuf)
            strbuf.extend(s.encode('cp932') + b'\0')
        return strings[s]
    out = bytearray()
    for i in lst:
        out += struct.pack('<I', i.op)
        for t, v in i.args:
            if t == 'c':
                out += struct.pack('<I', newoff[v])
            elif t in ('s', 'S'):
                out += struct.pack('<I', sref(v))
            else:
                out += struct.pack('<I', v)
    return bytes(header) + bytes(out) + bytes(strbuf)
