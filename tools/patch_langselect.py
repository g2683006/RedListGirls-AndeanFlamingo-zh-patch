"""Add a 'Simplified Chinese' option (SetLanguageMode(3)) to _LanguageSelect."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bs5asm import parse, assemble, Ins

def L(op, *args, label=None):
    i = Ins(op, list(args)); i.label = label; return i

def patch(src_bytes_path):
    h, lst = parse(src_bytes_path)
    by = {i.orig: k for k, i in enumerate(lst)}
    def at(off): return lst[by[off]]
    # sanity checks against the shipped script
    assert at(0x4f8).args == [('s', '言語選択「日本語」')]
    assert at(0x524).args == [('s', '言語選択「英語」')]
    assert at(0x4cc).op == 0x0000 and at(0x4cc).args == [('i', 2)]
    assert at(0x54c).op == 0x0000 and at(0x54c).args == [('i', 8)]
    assert at(0x650).op == 0x0001 and at(0x650).args == [('c', 0x6ac)]
    assert at(0x6ac).op == 0x007e
    # 1) option count 2 -> 3, local cleanup 8 -> 12
    at(0x4cc).args = [('i', 3)]
    at(0x54c).args = [('i', 12)]
    # 2) third option block after the English one (ends with 0009 0x2 at 0x52c)
    k = by[0x52c] + 1
    blk = [L(0x0010), L(0x0000, ('i', 4)), L(0x0020), L(0x0011),
           L(0x0002, ('i', 4)), L(0x0003, ('s', '言語選択「簡体中文」')), L(0x0009, ('i', 2))]
    lst[k:k] = blk
    # 3) result == 2 -> SetLanguageMode(3); inserted before the epilogue at 0x6ac
    by = {i.orig: k for k, i in enumerate(lst) if i.orig is not None}
    at(0x650).args = [('c', 'sc_check')]
    k = by[0x6ac]
    blk = [L(0x007e, ('S', 'LoadValueFromLocalWork'), label='sc_check'),
           L(0x0000, ('i', 0)), L(0x003f, ('i', 1)), L(0x00e1),
           L(0x0000, ('i', 2)), L(0x0030), L(0x0001, ('c', 0x6ac)), L(0x0019, ('i', 0)),
           L(0x007e, ('S', 'SetLanguageMode')), L(0x0000, ('i', 3)), L(0x003f, ('i', 1)), L(0x010b)]
    lst[k:k] = blk
    return assemble(h, lst)

if __name__ == '__main__':
    out = patch(sys.argv[1])
    open(sys.argv[2], 'wb').write(out)
    print('written', len(out))
