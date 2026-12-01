"""Red List Girls. -Andean Flamingo- 简体中文补丁 安装/还原脚本

用法：
  python install_zh.py [游戏目录]            安装（默认目录 = 本脚本所在目录的上一级或当前目录）
  python install_zh.py [游戏目录] --restore  还原为原版文件

只读取并修改玩家自己电脑上的游戏文件，补丁包本身不含任何原版文本、图像或声音。
"""
import sys, os, shutil, hashlib, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))

TARGETS = {
    'data06000.arc': '3e96dacf7585fa7a96bfe3022ed6a9ed4e504c8e28256b352ceb4b0fef84ff7e',
    'data01100.arc': 'ba3c5f89ccb11cb07bdc39b2f2854a436a9c86e5f7156880fc8f03847656ac15',
}
BACKUP = '_zh_backup'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def find_game(arg):
    cands = [arg] if arg else [os.getcwd(), os.path.dirname(HERE), HERE]
    for c in cands:
        if c and os.path.isfile(os.path.join(c, 'redlistgirls1.exe')):
            return os.path.abspath(c)
    if arg:
        sys.exit(f'找不到游戏：{arg} 里没有 redlistgirls1.exe')
    sys.exit('找不到游戏目录。请把补丁文件夹放进游戏目录再运行，或在命令行里指定游戏目录。')

def originals(game):
    """Return dict name -> path of a verified original copy (game dir or backup)."""
    out = {}
    bdir = os.path.join(game, BACKUP)
    for name, digest in TARGETS.items():
        for p in (os.path.join(bdir, name), os.path.join(game, name)):
            if os.path.isfile(p) and sha256(p) == digest:
                out[name] = p
                break
        else:
            sys.exit(f'{name} 和本补丁对应的原版（Steam 版 1.00）不一致，也没有找到原版备份。\n'
                     '可能是游戏更新过。请先在 Steam 里“验证游戏文件完整性”恢复原版，再运行安装。')
    return out

def install(game):
    orig = originals(game)
    bdir = os.path.join(game, BACKUP)
    os.makedirs(bdir, exist_ok=True)
    for name, p in orig.items():
        dst = os.path.join(bdir, name)
        if os.path.abspath(p) != os.path.abspath(dst):
            shutil.copy2(p, dst)
    import build_patch
    with tempfile.TemporaryDirectory() as tmp:
        build_patch.main(bdir, tmp, root=HERE)
        for name in TARGETS:
            shutil.copyfile(os.path.join(tmp, 'full', name), os.path.join(game, name))
    print('安装完成。启动游戏，在“更改语言”里选“简体中文”即可。')
    print(f'原版文件已备份在：{bdir}')

def restore(game):
    bdir = os.path.join(game, BACKUP)
    for name, digest in TARGETS.items():
        p = os.path.join(bdir, name)
        if not (os.path.isfile(p) and sha256(p) == digest):
            sys.exit(f'没有找到可用的原版备份 {p}。可以在 Steam 里“验证游戏文件完整性”恢复原版。')
    for name in TARGETS:
        shutil.copyfile(os.path.join(bdir, name), os.path.join(game, name))
    print('已还原为原版文件。')

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    game = find_game(args[0] if args else None)
    print('游戏目录：', game)
    if '--restore' in sys.argv:
        restore(game)
    else:
        install(game)
