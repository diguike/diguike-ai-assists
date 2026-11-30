#!/usr/bin/env python3
"""按用户确认过的移动清单整理文件夹。默认只预演；加 --apply 才真的移动。只移动，从不删除、从不覆盖。

用法：
  python3 apply_moves.py <移动清单.csv> --root <工作区> [--log-dir <目录>]            预演
  python3 apply_moves.py <移动清单.csv> --root <工作区> [--log-dir <目录>] --apply    执行
  python3 apply_moves.py --undo <整理记录.json>                                       按记录挪回去

移动清单是 UTF-8 的 CSV，表头：原位置,新位置,理由。位置写相对工作区的路径；新位置以 / 结尾表示放进这个
文件夹、保留原名。整理记录默认写到 ./output/ 下，每移动成功一项就记一项，中途出错也能按记录撤回。

硬性保护（脚本自己检查，不靠人记）：
- 不覆盖：目标已存在就不动；判断时不分大小写、统一中文字符写法（Mac 和 Windows 默认不分大小写）。
- 不出界：拒绝绝对路径、..、符号链接，以及经过符号链接的路径。
- 不碰：说明文件（AGENTS.md、CODEBUDDY.md、CLAUDE.md 等）、隐藏文件和文件夹、含版本记录（.git 等）的文件夹。
- 不打架：同一来源出现两次、先后移动父文件夹和它里面的东西、目标落进另一条要移走的路径里，都在预演时拦下。
只用 Python 标准库。
"""
import csv
import json
import os
import sys
import time
import unicodedata
from pathlib import Path, PurePosixPath

INSTRUCTION = {'agents.md', 'codebuddy.md', 'codebuddy.local.md', 'claude.md', 'claude.local.md', 'gemini.md', '.cursorrules'}
VCS = {'.git', '.svn', '.hg'}


def key(rel):
    """比较用的键：统一斜杠、中文字符写法和大小写。"""
    return unicodedata.normalize('NFC', rel.replace('\\', '/').strip('/')).casefold()


def bad_rel(rel):
    p = PurePosixPath(rel.replace('\\', '/'))
    if not rel or p.is_absolute() or ':' in p.parts[0]:
        return '必须写相对工作区的路径'
    if any(part in ('..', '.', '') for part in p.parts):
        return '路径里不能有 .. 或空段'
    if any(part.startswith('.') for part in p.parts):
        return '隐藏文件和文件夹不动'
    return None


def via_link(root, path):
    """路径本身或它在工作区里的任何一层上级是符号链接。"""
    q = path
    while q != root:
        if q.is_symlink():
            return True
        if q.parent == q:
            return True
        q = q.parent
    return False


def exists_ci(path):
    """不分大小写、统一写法后，同一文件夹里是否已有同名的东西。"""
    if path.exists() or path.is_symlink():
        return True
    parent = path.parent
    if not parent.is_dir():
        return False
    k = key(path.name)
    return any(key(n) == k for n in os.listdir(parent))


def contains_vcs(path):
    if not path.is_dir():
        return False
    for _, dirnames, filenames in os.walk(path):
        if any(d.casefold() in VCS for d in dirnames) or any(f.casefold() in VCS for f in filenames):
            return True
    return False


def move_noreplace(src, dst):
    """移动且绝不覆盖：先独占地占住目标名，再把来源换到占位上；目标已被占用就报错。"""
    if os.name == 'nt':
        os.rename(src, dst)  # Windows 上目标已存在时直接报错
        return
    if src.is_dir() and not src.is_symlink():
        os.mkdir(dst)  # 已存在就报错
        try:
            os.rename(src, dst)  # POSIX 允许把文件夹换到空文件夹上
        except OSError:
            os.rmdir(dst)  # 只删自己刚建的空占位
            raise
    else:
        os.close(os.open(dst, os.O_CREAT | os.O_EXCL | os.O_WRONLY))  # 已存在（不分大小写的系统上同名不同大小写也算）就报错
        try:
            os.replace(src, dst)
        except OSError:
            os.unlink(dst)  # 只删自己刚建的空占位
            raise


def inside(root, path):
    try:
        path.resolve().relative_to(root)
        return True
    except ValueError:
        return False


def load_plan(csv_path, root, protect=()):
    with open(csv_path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if not rows or not {'原位置', '新位置'} <= set(rows[0]):
        raise SystemExit('移动清单的表头必须有“原位置,新位置,理由”三列。')
    items, problems = [], []
    for n, r in enumerate(rows, 2):
        src_rel, dst_rel = (r.get('原位置') or '').strip(), (r.get('新位置') or '').strip()
        if not src_rel and not dst_rel:
            continue
        why = bad_rel(src_rel) or bad_rel(dst_rel.rstrip('/'))
        src = root / src_rel
        dst = root / dst_rel.rstrip('/')
        if not why and dst_rel.endswith('/'):
            dst = dst / src.name
        if not why:
            if via_link(root, src) or via_link(root, dst.parent if not dst.exists() else dst):
                why = '路径经过符号链接，不动'
            elif not inside(root, src) or not inside(root, dst):
                why = '路径跑到工作区外面了'
            elif not src.exists():
                why = '原位置找不到这个文件或文件夹'
            elif src.name.casefold() in INSTRUCTION:
                why = '说明文件不动'
            elif contains_vcs(src):
                why = '这个文件夹里有版本记录，不整体移动'
            elif any(pr == src.resolve() or src.resolve() in pr.parents for pr in protect):
                why = '这里放着移动清单或整理记录，整理过程中不能挪'
            elif exists_ci(dst):
                why = '新位置已经有同名的（不分大小写），不覆盖'
        item = {'行': n, 'src': src.relative_to(root).as_posix() if not why else src_rel,
                'dst': dst.relative_to(root).as_posix() if not why else dst_rel, 'why': (r.get('理由') or '').strip()}
        if why:
            problems.append({**item, '问题': why})
        else:
            items.append(item)

    # 清单内部互相影响的情况
    srcs = {}
    for it in items:
        srcs.setdefault(key(it['src']), []).append(it)
    for it in items:
        ks, kd = key(it['src']), key(it['dst'])
        why = None
        if len(srcs[ks]) > 1:
            why = '同一个来源出现了不止一次'
        elif sum(1 for o in items if key(o['dst']) == kd) > 1:
            why = '有别的行也要放到同一个新位置'
        elif kd == ks or kd.startswith(ks + '/'):
            why = '不能把文件夹挪进它自己里面'
        else:
            for o in items:
                if o is it:
                    continue
                ko = key(o['src'])
                if ks.startswith(ko + '/') or ko.startswith(ks + '/'):
                    why = f'和第 {o["行"]} 行是上下级关系，先后移动会出错，合并成一条'
                    break
                if kd.startswith(ko + '/'):
                    why = f'新位置在第 {o["行"]} 行要移走的文件夹里面'
                    break
                kod = key(o['dst'])
                if kd.startswith(kod + '/') or kod.startswith(kd + '/'):
                    why = f'和第 {o["行"]} 行的新位置是上下级关系，先后放会冲突'
                    break
        if why:
            it['问题'] = why
    problems += [it for it in items if '问题' in it]
    plan = [it for it in items if '问题' not in it]
    return plan, sorted(problems, key=lambda p: p['行'])


def write_log(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)


def undo(log_path):
    log = json.loads(Path(log_path).read_text(encoding='utf-8'))
    root = Path(log['root']).resolve()
    if not root.is_dir():
        raise SystemExit(f'工作区不在了：{root}')
    back, skipped = 0, []
    for m in reversed(log['moves']):
        why = bad_rel(m['src']) or bad_rel(m['dst'])
        cur, orig = root / m['dst'], root / m['src']
        if not why and m.get('state') == 'pending' and not cur.exists():
            continue  # 准备移动但没动成，原样还在
        if not why:
            if via_link(root, cur) or via_link(root, orig.parent):
                why = '路径经过符号链接'
            elif not inside(root, cur) or not inside(root, orig):
                why = '路径跑到工作区外面了'
            elif not cur.exists():
                why = '整理后的位置已经没有这一项'
            elif exists_ci(orig):
                why = '原位置已经被别的东西占了'
        if why:
            skipped.append(f'{m["dst"]}（{why}）')
            continue
        orig.parent.mkdir(parents=True, exist_ok=True)
        move_noreplace(cur, orig)
        back += 1
    removed = 0
    for d in sorted(log.get('created_dirs', []), key=lambda s: -s.count('/')):
        q = root / d
        if not bad_rel(d) and inside(root, q) and not q.is_symlink() and q.is_dir() and not any(q.iterdir()):
            q.rmdir()  # 只收回整理时新建、现在仍是空的文件夹
            removed += 1
    print(f'已挪回 {back} 项，收回整理时新建的空文件夹 {removed} 个。')
    if skipped:
        print(f'有 {len(skipped)} 项没有挪回：')
        for s in skipped:
            print(f'  ✗ {s}')
        sys.exit(1)


def main():
    args = sys.argv[1:]
    if args[:1] == ['--undo'] and len(args) == 2:
        return undo(args[1])
    if '--root' not in args or len(args) < 3:
        raise SystemExit(__doc__)
    i = args.index('--root')
    root = Path(args[i + 1]).expanduser().resolve()
    log_dir = Path('output')
    rest = args[:i] + args[i + 2:]
    if '--log-dir' in rest:
        j = rest.index('--log-dir')
        log_dir = Path(rest[j + 1])
        rest = rest[:j] + rest[j + 2:]
    apply = '--apply' in rest
    csv_path = [a for a in rest if a != '--apply'][0]
    plan, problems = load_plan(csv_path, root, protect=[log_dir.resolve(), Path(csv_path).resolve()])

    print(f'工作区：{root}')
    print(f'可以执行 {len(plan)} 项，有问题 {len(problems)} 项。')
    for m in plan:
        print(f'  {m["src"]}  →  {m["dst"]}' + (f'    （{m["why"]}）' if m['why'] else ''))
    for p in problems:
        print(f'  ✗ 第 {p["行"]} 行 {p["src"]}：{p["问题"]}')
    if not apply:
        print('这是预演，没有移动任何文件。确认无误后加 --apply 执行。')
        return
    if problems:
        raise SystemExit('清单里有问题的行，先改好清单再执行；这次没有移动任何文件。')

    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    log = log_dir / f'整理记录-{stamp}.json'
    n = 2
    while log.exists():
        log = log_dir / f'整理记录-{stamp}-{n}.json'
        n += 1
    data = {'root': str(root), 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'status': '进行中',
            'moves': [], 'created_dirs': [], 'emptied_dirs': []}
    write_log(log, data)
    try:
        for m in plan:
            src, dst = root / m['src'], root / m['dst']
            if exists_ci(dst) or not src.exists():  # 执行前再查一次，防止期间有变化
                raise RuntimeError(f'{m["dst"]} 已被占用或 {m["src"]} 已不在')
            missing = [q for q in [dst.parent, *dst.parent.parents] if inside(root, q) and q != root and not q.exists()]
            dst.parent.mkdir(parents=True, exist_ok=True)
            data['created_dirs'] += [q.relative_to(root).as_posix() for q in reversed(missing)]
            entry = {'src': m['src'], 'dst': m['dst'], 'why': m['why'], 'state': 'pending'}
            data['moves'].append(entry)
            write_log(log, data)  # 先记下要动哪一项，动到一半出事也查得到
            move_noreplace(src, dst)
            entry['state'] = 'done'
            write_log(log, data)
    except Exception as e:  # 中途出错：留下已完成部分的记录，告诉用户怎么撤回
        done = sum(1 for x in data['moves'] if x['state'] == 'done')
        data['status'] = f'中途出错：{e}'
        try:
            write_log(log, data)
        except OSError as e2:
            print(f'整理记录也写不进去了（{e2}）。已完成的移动：{[x for x in data["moves"] if x["state"] == "done"]}')
        print(f'第 {done + 1} 项出错，已停止：{e}')
        print(f'已完成 {done} 项，没有删除任何文件。记录：{log}')
        print(f'要撤回已完成的部分：python3 {Path(__file__).name} --undo {log}')
        sys.exit(1)
    for m in data['moves']:  # 东西挪走后变空的原文件夹：不删，列给用户
        q = (root / m['src']).parent
        while q != root and inside(root, q) and q.is_dir() and not any(q.iterdir()):
            rel = q.relative_to(root).as_posix()
            if rel not in data['emptied_dirs']:
                data['emptied_dirs'].append(rel)
            q = q.parent
    data['status'] = '完成'
    write_log(log, data)
    print(f'已移动 {len(data["moves"])} 项，没有删除也没有覆盖任何文件。记录：{log}')
    if data['emptied_dirs']:
        print(f'这些文件夹挪空了，没有删，需要的话请自己删掉：{"、".join(data["emptied_dirs"])}')
    print(f'要撤回：python3 {Path(__file__).name} --undo {log}')


if __name__ == '__main__':
    main()
