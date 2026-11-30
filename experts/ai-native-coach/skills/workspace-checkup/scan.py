#!/usr/bin/env python3
"""工作区体检：只读扫描一个文件夹，找出让 AI 读不懂、找不到、容易改错的地方。只用 Python 标准库。

用法：python3 scan.py [文件夹，默认当前目录] [-o 结果.json] [--max-files 5000] [--exclude 相对路径 ...]

- 不修改、不移动、不删除任何文件。
- 只看普通文件：符号链接、管道等特殊文件跳过并计数，不跟进。
- 只读文件名、大小、修改时间；为找重复文件会读内容算指纹（有总量和时间上限）；为找密码会读小的文本文件。
  找到的疑似密码只报位置、类型和遮挡后的提示，不输出内容。
- --exclude 用来排除本次体检自己生成的交付物（比如 output/工作区体检），让整理前后的对比不受影响。
结果：stdout 打印中文摘要，-o 另存完整 JSON。
"""
import hashlib
import json
import os
import re
import stat
import sys
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

SKIP_DIRS = {'.git', '.svn', '.hg', 'node_modules', '.venv', 'venv', '__pycache__', '.cache', '.Trash',
             '.idea', '.vscode', '.next', '.nuxt', '.pytest_cache', '.mypy_cache',
             '$RECYCLE.BIN', 'System Volume Information'}
SKIP_FILES = {'.DS_Store', 'Thumbs.db', 'desktop.ini'}
INSTRUCTION_NAMES = ['CODEBUDDY.md', 'CODEBUDDY.local.md', 'AGENTS.md', 'CLAUDE.md', 'CLAUDE.local.md',
                     'GEMINI.md', '.cursorrules', 'README.md', 'README.txt', 'README', '说明.md', '读我.md']
HIDDEN_INSTRUCTIONS = ['.codebuddy/CODEBUDDY.md', '.claude/CLAUDE.md']  # 隐藏目录里也会被工具读的说明文件
TEXT_EXT = {'.md', '.markdown', '.txt', '.csv', '.tsv', '.json', '.yaml', '.yml', '.toml', '.ini', '.cfg',
            '.conf', '.env', '.py', '.js', '.ts', '.sh', '.html', '.htm', '.xml', '.sql', '.log', '.rtf'}
AI_READABLE_EXT = TEXT_EXT | {'.docx', '.pdf', '.xlsx', '.pptx', '.doc', '.xls', '.ppt'}
IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.heic', '.webp', '.bmp', '.tif', '.tiff'}
MEDIA_EXT = {'.mp4', '.mov', '.avi', '.mkv', '.mp3', '.wav', '.m4a', '.flac'}
CLOSED_EXT = {'.pages', '.key', '.numbers', '.xmind', '.psd', '.sketch', '.fig', '.ai', '.indd', '.mm', '.one'}
BUNDLE_EXT = {'.dmg', '.exe', '.msi', '.pkg', '.iso', '.zip', '.rar', '.7z', '.tar', '.gz', '.apk'}

VERSION_MARK = re.compile(
    r'([\s_\-—.（(]*(v\d+(\.\d+)*|V\d+|版本\d+|第?\d+版|最终版?|终版|定稿|final|FINAL|Final|最新版?|修改版?|改\d*|'
    r'修订\d*|副本|copy|Copy|\(\d+\)|（\d+）|\d{8}|\d{4}[-_.]\d{1,2}[-_.]\d{1,2}|旧版?|old|new|备份|bak|草稿\d*)[\s)）]*)+$')
# 整个名字只是这些词加数字、日期、编号，才算看不出内容；“2026-11-01-宣传海报”这种不算
VAGUE = re.compile(r'^((新建文件夹|新建.{0,6}(文档|文件|表格)|未命名|无标题|untitled|文档|Document|工作簿|Book|IMG|DSC|'
                   r'DCIM|截图|截屏|屏幕快照|Screenshot|Screen Shot|微信图片|mmexport|temp|tmp|新建|test|测试|aaa+|111+)'
                   r'[\s_\-()（）.\d]*|\d{1,6})$', re.I)
YEARISH = re.compile(r'^(19|20)\d{2}([-_.年]?\d{1,2}[月]?)*$')
ZONE_RAW = re.compile(r'(素材|原始|原件|资料|raw|source|sources|input|inbox|收件)', re.I)
ZONE_OUT = re.compile(r'(成品|输出|产出|交付|导出|发布|output|outputs|final|deliver|export|dist)', re.I)
ZONE_ARCHIVE = re.compile(r'(归档|旧|存档|archive|old|history|过期)', re.I)
KEYWORDS = r'(api[_\-]?key|access[_\-]?key|secret|token|password|passwd|pwd|密码|口令|密钥|支付密码)'
SECRETS = [
    ('API 密钥', re.compile(r'\b(sk-[A-Za-z0-9_\-]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|xox[bap]-[A-Za-z0-9\-]{10,})')),
    ('私钥', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('密码或令牌', re.compile(r'["\']' + KEYWORDS + r'["\']\s*:\s*["\'][^"\']{4,}["\']', re.I)),          # JSON / YAML 写法
    ('密码或令牌', re.compile(r'(?<![\w?&])' + KEYWORDS + r'\s*[:=：]\s*["\']?[^\s"\'<>]{4,}', re.I)),       # 笔记、配置写法
    ('密码或令牌', re.compile(r'^\s*(export\s+)?[A-Z0-9_]*(KEY|TOKEN|SECRET|PASSWORD|PASSWD)[A-Z0-9_]*\s*=\s*["\']?[^\s"\']{4,}')),
    ('身份证号', re.compile(r'(?<!\d)[1-9]\d{5}(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)')),
]
SECRET_FILE = re.compile(r'^(\.env(\..+)?|id_rsa|id_ed25519|.*\.pem|.*\.p12|.*密码.*|.*password.*|.*credentials.*)$', re.I)
HASH_BUDGET_BYTES = 2 * 1024 ** 3
HASH_BUDGET_SECONDS = 60


def human(n):
    for unit in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or unit == 'GB':
            return f'{n:.0f}{unit}' if unit == 'B' else f'{n:.1f}{unit}'
        n /= 1024


def norm(s):
    return unicodedata.normalize('NFC', s)


def stem_key(name):
    p = Path(norm(name))
    base = VERSION_MARK.sub('', p.stem).strip(' _-—.')
    return (base or p.stem).casefold(), p.suffix.lower()


def read_text(path):
    data = path.read_bytes()
    if data[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return data.decode('utf-16', errors='ignore')
    for enc in ('utf-8-sig', 'gb18030'):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode('utf-8', errors='ignore')


def mask(line, m):
    """遮挡后的提示：留下关键词，值换成星号，方便判断是不是真的密码而不泄露内容。"""
    head = line[max(0, m.start() - 8):m.start()].strip()
    kw = re.search(KEYWORDS, m.group(0), re.I)
    label = kw.group(0) if kw else m.group(0)[:4]
    return f'{head[-8:]}…{label}…******'.strip('…')


def find_secrets(path, rel, size, stats):
    hits = []
    if SECRET_FILE.match(path.name):
        hits.append({'file': rel, 'line': None, 'kind': '敏感文件名', 'hint': path.name})
    textlike = path.suffix.lower() in TEXT_EXT or path.name.lower().startswith('.env')
    if not textlike:
        return hits
    if size > 1024 * 1024:
        stats['secret_skipped_large'] += 1
        return hits
    try:
        lines = read_text(path).splitlines()
    except OSError:
        stats['read_errors'] += 1
        return hits
    stats['secret_checked'] += 1
    for i, line in enumerate(lines, 1):
        for kind, rx in SECRETS:
            m = rx.search(line)
            if m and line.rfind('<', 0, m.start()) <= line.rfind('>', 0, m.start()):  # 网页标签属性里的不算
                hits.append({'file': rel, 'line': i, 'kind': kind, 'hint': mask(line, m)})
                break
        if len(hits) >= 20:
            break
    return hits


def refuse(root):
    home = Path.home().resolve()
    if root == Path(root.anchor) or root == home or root.parent == Path(root.anchor):
        return True
    low = str(root).lower()
    return low.startswith(('/system', '/library', '/usr', '/bin', '/etc', 'c:\\windows', 'c:\\program files'))


def main():
    args = sys.argv[1:]
    out, max_files, excludes = None, 5000, []
    while '--exclude' in args:
        i = args.index('--exclude'); excludes.append(args[i + 1].strip('/').replace('\\', '/')); del args[i:i + 2]
    if '-o' in args:
        i = args.index('-o'); out = Path(args[i + 1]); del args[i:i + 2]
    if '--max-files' in args:
        i = args.index('--max-files'); max_files = int(args[i + 1]); del args[i:i + 2]
    root = Path(args[0] if args else '.').expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f'找不到文件夹：{root}')
    if refuse(root):
        print(f'{root} 是整个用户目录、磁盘根目录或系统目录，不适合整体体检。请指定一个具体的工作文件夹，比如“文档/某个项目”。')
        sys.exit(2)
    excluded = {e.casefold() for e in excludes}

    stats = defaultdict(int)
    files, dirs, truncated = [], [], False
    empty_dirs, crowded, deep = [], [], []
    for dirpath, dirnames, filenames in os.walk(root):
        d = Path(dirpath)
        rel_d = d.relative_to(root)
        keep = []
        for name in sorted(dirnames):
            rel = (rel_d / name).as_posix()
            if name in SKIP_DIRS or name.startswith('.') or rel.casefold() in excluded:
                continue
            if (d / name).is_symlink():
                stats['skipped_links'] += 1
                continue
            keep.append(name)
        dirnames[:] = keep
        names = []
        for f in sorted(filenames):
            if f in SKIP_FILES or f.startswith('~$') or (rel_d / f).as_posix().casefold() in excluded:
                continue
            p = d / f
            try:
                st = p.lstat()
            except OSError:
                stats['read_errors'] += 1
                continue
            if stat.S_ISLNK(st.st_mode):
                stats['skipped_links'] += 1
                continue
            if not stat.S_ISREG(st.st_mode):
                stats['skipped_special'] += 1
                continue
            names.append((f, st))
        if d != root:
            # 只装着被排除内容（本次交付物）的文件夹，当它不存在
            only_excluded = not names and not dirnames and any(e.startswith(rel_d.as_posix().casefold() + '/') for e in excluded)
            if not only_excluded:
                dirs.append(rel_d.as_posix())
                if not names and not dirnames:
                    empty_dirs.append(rel_d.as_posix())
        if len(names) > 50:
            crowded.append({'dir': rel_d.as_posix() or '.', 'files': len(names)})
        for f, st in names:
            rel = (rel_d / f).as_posix()
            files.append((d / f, rel, st.st_size, st.st_mtime))
            if len(rel_d.parts) + 1 > 5:
                deep.append(rel)
            if len(files) >= max_files:
                truncated = True
                break
        if truncated:
            break

    # 说明文件：普通位置 + 隐藏目录里工具会读的固定位置
    instructions = []
    candidates = [(p, rel, size, mtime) for p, rel, size, mtime in files if p.name in INSTRUCTION_NAMES]
    for rel in HIDDEN_INSTRUCTIONS:
        p = root / rel
        if p.parent.is_symlink() or not str(p.resolve()).startswith(str(root) + os.sep):
            stats['skipped_links'] += 1  # 隐藏目录本身是链接、指到工作区外的，不读
            continue
        try:
            st = p.lstat()
            if stat.S_ISREG(st.st_mode):
                candidates.append((p, rel, st.st_size, st.st_mtime))
        except OSError:
            pass
    for p, rel, size, mtime in candidates:
        try:
            text = read_text(p) if size < 2 * 1024 * 1024 else ''
        except OSError:
            stats['read_errors'] += 1
            text = ''
        instructions.append({'file': rel, 'at_root': rel.count('/') == 0 or rel in HIDDEN_INSTRUCTIONS,
                             'lines': text.count('\n') + 1 if text else None, 'chars': len(text),
                             'modified': time.strftime('%Y-%m-%d', time.localtime(mtime))})
    root_names = {i['file'] for i in instructions if i['at_root']}
    if 'CODEBUDDY.md' in root_names or '.codebuddy/CODEBUDDY.md' in root_names:
        loaded = 'CODEBUDDY.md' if 'CODEBUDDY.md' in root_names else '.codebuddy/CODEBUDDY.md'
    else:
        loaded = 'AGENTS.md' if 'AGENTS.md' in root_names else None

    # 版本、重复、命名、类型
    groups = defaultdict(list)
    by_size = defaultdict(list)
    vague, large, bundles, secrets = [], [], [], []
    kinds = defaultdict(int)
    for p, rel, size, mtime in files:
        parent = str(Path(rel).parent)
        groups[(parent,) + stem_key(p.name)].append(rel)
        if size > 0:
            by_size[size].append(p)
        if VAGUE.match(norm(p.stem)):
            vague.append(rel)
        ext = p.suffix.lower()
        kind = ('ai_readable' if ext in AI_READABLE_EXT else 'image' if ext in IMAGE_EXT else 'media' if ext in MEDIA_EXT
                else 'closed' if ext in CLOSED_EXT else 'bundle' if ext in BUNDLE_EXT else 'other')
        kinds[kind] += 1
        if size > 100 * 1024 * 1024:
            large.append({'file': rel, 'size': human(size)})
        if ext in BUNDLE_EXT:
            bundles.append(rel)
        secrets.extend(find_secrets(p, rel, size, stats))
    for rel in dirs:
        name = norm(Path(rel).name)
        if VAGUE.match(name) and not YEARISH.match(name):
            vague.append(rel + '/')
    versions = [sorted(v) for v in groups.values() if len(v) >= 2]

    duplicates, hashed, started, dup_partial = [], 0, time.time(), False
    for size, ps in sorted(by_size.items()):
        if len(ps) < 2:
            continue
        if size > 50 * 1024 * 1024:
            continue
        if hashed + size * len(ps) > HASH_BUDGET_BYTES or time.time() - started > HASH_BUDGET_SECONDS:
            dup_partial = True
            break
        hashes = defaultdict(list)
        for p in ps:
            try:
                h = hashlib.sha1(p.read_bytes()).hexdigest()
            except OSError:
                stats['read_errors'] += 1
                continue
            hashed += size
            hashes[h].append(p.relative_to(root).as_posix())
        duplicates += [sorted(v) for v in hashes.values() if len(v) >= 2]

    top = [d for d in dirs if '/' not in d]
    zones = {'raw': [d for d in top if ZONE_RAW.search(d)], 'output': [d for d in top if ZONE_OUT.search(d)],
             'archive': [d for d in top if ZONE_ARCHIVE.search(d)]}
    loose = [rel for _, rel, _, _ in files if '/' not in rel and Path(rel).name not in INSTRUCTION_NAMES]
    tree = [{'dir': d, 'files': sum(1 for _, rel, _, _ in files if rel.startswith(d + '/'))} for d in top]

    result = {
        'root': str(root), 'scanned_at': time.strftime('%Y-%m-%d %H:%M'), 'truncated': truncated, 'excluded': excludes,
        'file_count': len(files), 'dir_count': len(dirs), 'total_size': human(sum(s for _, _, s, _ in files)),
        'instruction_files': instructions, 'workbuddy_loads': loaded,
        'top_level': tree, 'root_loose_files': loose, 'zones': zones,
        'version_groups': versions[:30], 'duplicates': duplicates[:30], 'duplicates_partial': dup_partial,
        'vague_names': vague[:40], 'deep_paths': deep[:15], 'crowded_dirs': crowded, 'empty_dirs': empty_dirs[:30],
        'large_files': large[:20], 'bundles': bundles[:20], 'secrets': secrets[:30], 'kinds': dict(kinds),
        'coverage': {'secret_checked_text_files': stats['secret_checked'],
                     'secret_skipped_large_text_files': stats['secret_skipped_large'],
                     'read_errors': stats['read_errors'], 'skipped_links': stats['skipped_links'],
                     'skipped_special_files': stats['skipped_special']},
    }
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    R, C, k = result, result['coverage'], result['kinds']
    print(f'扫描：{R["root"]}' + (f'（已排除：{"、".join(excludes)}）' if excludes else ''))
    print(f'文件 {R["file_count"]} 个，文件夹 {R["dir_count"]} 个，共 {R["total_size"]}' + ('（文件太多，只扫了前一部分）' if truncated else ''))
    print('说明文件：' + ('、'.join(f'{i["file"]}（{str(i["lines"]) + " 行" if i["lines"] else "读不了"}，{i["modified"]} 改）' for i in instructions) or '没有'))
    print(f'按 WorkBuddy 的规则会自动读的：{loaded or "没有（根目录没有 CODEBUDDY.md，也没有 AGENTS.md）"}')
    print(f'一级文件夹：{len(top)} 个；根目录散放文件：{len(loose)} 个')
    print(f'分区：素材类 {zones["raw"] or "无"}；成品类 {zones["output"] or "无"}；归档类 {zones["archive"] or "无"}')
    print(f'疑似多版本：{len(versions)} 组；内容完全相同的重复文件：{len(duplicates)} 组' + ('（文件太大太多，只查了一部分）' if dup_partial else ''))
    print(f'名字看不出内容：{len(vague)} 个；超过 5 层深：{len(deep)} 个；单个文件夹超过 50 个文件：{len(crowded)} 处；空文件夹：{len(empty_dirs)} 个')
    print(f'超过 100MB：{len(large)} 个；安装包和压缩包：{len(bundles)} 个')
    print(f'疑似密码、密钥、证件号：{len(secrets)} 处（只记位置，不输出内容；查了 {C["secret_checked_text_files"]} 个文本文件，'
          f'太大没查 {C["secret_skipped_large_text_files"]} 个；Word、PDF、表格、图片里的内容没查）')
    print(f'文件类型：AI 能直接读的 {k.get("ai_readable", 0)}，图片 {k.get("image", 0)}，音视频 {k.get("media", 0)}，'
          f'专有格式 {k.get("closed", 0)}，安装包压缩包 {k.get("bundle", 0)}，其他 {k.get("other", 0)}')
    if C['read_errors'] or C['skipped_links'] or C['skipped_special_files']:
        print(f'没读到的：读取失败 {C["read_errors"]} 个，符号链接 {C["skipped_links"]} 个，特殊文件 {C["skipped_special_files"]} 个')
    if out:
        print(f'完整结果：{out}')


if __name__ == '__main__':
    main()
