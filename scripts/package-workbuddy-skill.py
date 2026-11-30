#!/usr/bin/env python3
"""打包一个轻量 WorkBuddy 技能（skills/<名字>/），并检查平台规范里能机检的项。

用法：python3 scripts/package-workbuddy-skill.py <名字>

输出：
  dist/<名字>-workbuddy-<version>.zip   上传到开放平台「技能」的包，根目录是 <名字>/
  dist/<名字>-evalset.zip               「批量评测」的评测集（publishing/workbuddy/<名字>/evalset/）

市场字段直接写在 SKILL.md 的开头信息里；仓库用的 README.md 不打包。图标在 publishing/workbuddy/<名字>/icon.png，提交时单独上传。
video-studio-lite 体量大、要改路径，仍用它自己的 package-workbuddy.py。
"""
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ['name', 'display_name', 'display_name_en', 'description', 'description_zh', 'description_en', 'version', 'author']
BRANDS = ['小红书', '抖音', '快手', '微信', '视频号', '公众号', '腾讯', 'WorkBuddy', 'CodeBuddy', 'B站', '哔哩哔哩',
          '知乎', '豆瓣', '微博', 'Claude', 'Anthropic', 'ChatGPT', 'OpenAI', 'GPT', 'DeepSeek', 'Kimi', '豆包', '通义', '文心']
URL = re.compile(r'https?://|www\.|github\.com', re.I)


def fail(msg):
    raise SystemExit(f'✗ {msg}')


def frontmatter(text):
    if not text.startswith('---\n'):
        fail('SKILL.md 缺少开头的 ---')
    block = text[4:text.index('\n---', 4)]
    try:
        import yaml  # 有就用它严格校验；没有就退回逐行读键
        return yaml.safe_load(block)
    except ImportError:
        return {m.group(1): m.group(2).strip().strip('"') for m in re.finditer(r'^([\w-]+):\s*(.*)$', block, re.M)}


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    name = sys.argv[1]
    skill = ROOT / 'skills' / name
    meta = frontmatter((skill / 'SKILL.md').read_text())
    for key in REQUIRED:
        if not meta.get(key):
            fail(f'SKILL.md 开头信息缺少 {key}')
    if meta['name'] != name:
        fail('SKILL.md 的 name 要和目录名相同')
    if not re.fullmatch(r'\d+\.\d+\.\d+', str(meta['version'])):
        fail('version 必须是语义化版本')
    shown = f'{meta["display_name"]} {meta["display_name_en"]}'
    hit = [b for b in BRANDS if b.lower() in shown.lower()]
    if hit:
        fail(f'展示名称里有第三方品牌词：{hit}')
    for key in ('examples_zh', 'examples_en'):
        if key in meta and isinstance(meta[key], list) and len(meta[key]) != 3:
            fail(f'{key} 建议正好 3 条')

    icon = ROOT / 'publishing/workbuddy' / name / 'icon.png'
    if icon.is_file():
        head = icon.read_bytes()[:24]
        if head[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II', head[16:24]) != (512, 512):
            fail('icon.png 必须是 512×512 的 PNG')
        if icon.stat().st_size > 500 * 1024:
            fail('icon.png 超过 500KB')
    else:
        print(f'! 没有 {icon.relative_to(ROOT)}，提交时要另外准备图标')

    listed = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard',
                                      f'skills/{name}'], cwd=ROOT).decode().split('\0')
    files = sorted({ROOT / n for n in listed if n and (ROOT / n).is_file()})
    files = [p for p in files if p.name != 'README.md' and '__pycache__' not in p.parts and p.name != '.DS_Store']
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    out = dist / f'{name}-workbuddy-{meta["version"]}.zip'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            rel = p.relative_to(skill).as_posix()
            if p.is_symlink():
                fail(f'不能打包符号链接：{rel}')
            if len(Path(rel).parts) > 2:
                fail(f'平台只认两层目录：{rel}')
            if p.suffix in ('.md', '.txt') and URL.search(p.read_text()):
                fail(f'{rel} 里有网址')
            z.writestr(f'{name}/{rel}', p.read_bytes())
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        expanded = sum(i.file_size for i in z.infolist())
    if out.stat().st_size > 3_000_000 or expanded > 3 * 1024 * 1024:
        out.unlink()
        fail('包超过 3MB')
    print(f'{out.relative_to(ROOT)}：{out.stat().st_size:,} 字节，展开 {expanded:,} 字节，{len(names)} 个文件')
    for n in names:
        print('  ', n)

    evalset = ROOT / 'publishing/workbuddy' / name / 'evalset'
    if evalset.is_dir():
        eout = dist / f'{name}-evalset.zip'
        with zipfile.ZipFile(eout, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(evalset.rglob('*')):
                if p.is_file() and p.name != '.DS_Store':
                    z.write(p, p.relative_to(evalset).as_posix())
        n = sum(1 for l in (evalset / 'cases.jsonl').read_text().splitlines() if l.strip())
        print(f'{eout.relative_to(ROOT)}：{n} 条用例')


if __name__ == '__main__':
    main()
