"""Build the Simplified Chinese patch files from the user's own game data.

usage: build_patch.py <game_dir_or_staged_dir> <out_dir> [--fallback jp|en]
Reads data06000.arc and data01100.arc from the game, writes:
  out_dir/override/data06001.arc   (sc._bsi only)
  out_dir/override/data01102.arc   (patched _LanguageSelect only)
  out_dir/full/data06000.arc       (original + new sc._bsi)
  out_dir/full/data01100.arc       (original + patched _LanguageSelect)
"""
import sys, os, json, glob, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bgiarc import read_arc, unpack_entry, dsc_pack, write_arc
from bsi import parse as bsi_parse_file, build as bsi_build
import patch_langselect

ROOT = os.path.dirname(HERE)

def bsi_parse_bytes(b):
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b); name = f.name
    try: return bsi_parse_file(name)[1]
    finally: os.unlink(name)

def load_translations(root=ROOT):
    zh = {}
    for p in sorted(glob.glob(os.path.join(root, 'translation', 'zh', '*.txt'))):
        for ln, line in enumerate(open(p, encoding='utf-8').read().splitlines(), 1):
            if not line.strip(): continue
            k, v = line.split('\t', 1)
            assert len(k) == 6 and k.isdigit(), (p, ln, k)
            assert k not in zh, ('duplicate', k, p)
            zh[k] = v
    return zh

def main(game, out, fallback='jp', root=ROOT):
    data, ents = read_arc(os.path.join(game, 'data06000.arc'))
    files = {}
    for name, off, size, _ in ents:
        files[name] = unpack_entry(data[off:off+size])[0]
    jp = dict(bsi_parse_bytes(files['jp._bsi']))
    en = dict(bsi_parse_bytes(files['en._bsi']))
    meta = json.load(open(os.path.join(root, 'translation', 'meta.json'), encoding='utf-8'))
    zh = load_translations(root)
    base = jp if fallback == 'jp' else en
    secs = []
    for sec in ['[name2]', '[selection]', '[system]', '_LanguageSelect']:
        items = []
        for k, v in en[sec]:
            items.append((k, meta[sec].get(k, v)))
        secs.append((sec, items))
    body = []
    done = 0
    for k, v in jp['RLG_1st']:
        if k in zh: body.append((k, zh[k].replace('──', '——'))); done += 1
        else: body.append((k, dict(base['RLG_1st'])[k]))
    secs.append(('RLG_1st', body))
    sc = bsi_build(secs)
    print(f'RLG_1st translated: {done}/{len(body)}')

    d2, e2 = read_arc(os.path.join(game, 'data01100.arc'))
    tmp = tempfile.NamedTemporaryFile(delete=False); tmp.close()
    raw = {}
    for name, off, size, _ in e2:
        raw[name] = d2[off:off+size]
    open(tmp.name, 'wb').write(unpack_entry(raw['_languageselect'])[0])
    ls = patch_langselect.patch(tmp.name)
    os.unlink(tmp.name)

    os.makedirs(os.path.join(out, 'override'), exist_ok=True)
    os.makedirs(os.path.join(out, 'full'), exist_ok=True)
    write_arc(os.path.join(out, 'override', 'data06001.arc'), [('sc._bsi', dsc_pack(sc))])
    write_arc(os.path.join(out, 'override', 'data01102.arc'), [('_languageselect', dsc_pack(ls))])
    full6 = []
    for name, off, size, _ in ents:
        full6.append((name, dsc_pack(sc) if name == 'sc._bsi' else data[off:off+size]))
    write_arc(os.path.join(out, 'full', 'data06000.arc'), full6)
    full1 = [(n, dsc_pack(ls) if n == '_languageselect' else raw[n]) for n, _, _, _ in e2]
    write_arc(os.path.join(out, 'full', 'data01100.arc'), full1)
    open(os.path.join(out, 'sc._bsi'), 'wb').write(sc)
    print('ok')

if __name__ == '__main__':
    fb = 'jp'
    if '--fallback' in sys.argv:
        fb = sys.argv[sys.argv.index('--fallback') + 1]
    main(sys.argv[1], sys.argv[2], fb)
