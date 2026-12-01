"""修改译文后，重新生成 payload/ 里的替换数据（需要 Python 3.8+）。

用法：python tools/make_payload.py <游戏目录>
会读取游戏目录（或其中 _zh_backup）里的原版 arc，按 translation/ 生成新的
payload/sc._bsi.dsc、payload/_languageselect.dsc 和 payload/expected.txt。
之后双击「安装中文补丁.bat」即可装上新译文。
"""
import sys, os, hashlib, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_patch
from bgiarc import read_arc

ORIG = {
    'data06000.arc': '3e96dacf7585fa7a96bfe3022ed6a9ed4e504c8e28256b352ceb4b0fef84ff7e',
    'data01100.arc': 'ba3c5f89ccb11cb07bdc39b2f2854a436a9c86e5f7156880fc8f03847656ac15',
}
ENTRY = {'data06000.arc': ('sc._bsi', 'sc._bsi.dsc'),
         'data01100.arc': ('_languageselect', '_languageselect.dsc')}

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def find_orig_dir(game):
    for d in (os.path.join(game, '_zh_backup'), game):
        if all(os.path.isfile(os.path.join(d, n)) and sha(os.path.join(d, n)) == h for n, h in ORIG.items()):
            return d
    sys.exit('没有找到原版 data06000.arc / data01100.arc（游戏目录和 _zh_backup 都核对过）。')

def main(game):
    src = find_orig_dir(game)
    out_dir = os.path.join(ROOT, 'payload')
    os.makedirs(out_dir, exist_ok=True)
    lines = []
    with tempfile.TemporaryDirectory() as tmp:
        build_patch.main(src, tmp, root=ROOT)
        for arc, (entry, fname) in ENTRY.items():
            full = os.path.join(tmp, 'full', arc)
            data, ents = read_arc(full)
            blob = next(data[o:o+s] for n, o, s, _ in ents if n == entry)
            open(os.path.join(out_dir, fname), 'wb').write(blob)
            lines.append(f'{arc} {sha(full)}')
    open(os.path.join(out_dir, 'expected.txt'), 'w', newline='\r\n').write('\n'.join(lines) + '\n')
    print('已更新 payload/。现在可以双击「安装中文补丁.bat」安装。')

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
