#!/usr/bin/env python3
"""打包一个 WorkBuddy 专家，并检查平台规范里能机检的项。

用法：python3 scripts/package-workbuddy-expert.py <slug>

输出：
  dist/<slug>-workbuddy-expert-<version>.zip   上传到开放平台「专家」的包，根目录是 <slug>/
  dist/<slug>-evalset.zip                      「批量评测」的评测集，根目录直接是 header.json、cases.jsonl、workspace/

规范见 publishing/workbuddy/experts/规范.md。只打包 git 跟踪或未忽略的文件。
"""
import json
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED_EXTRACT = ROOT / 'publishing/workbuddy/experts/extract_text.py'
CATEGORIES = {
    '01-ProductDesign', '02-Engineering', '03-GameSpatial', '04-DataAI', '05-MarketingGrowth',
    '06-ContentCreative', '07-SalesCommerce', '08-FinanceInvestment', '09-OperationsHR',
    '10-ProjectQuality', '11-SecurityCompliance', '12-IndustryConsultant', '13-TencentZone',
    '14-WorldWise', '15-Education',
}
REQUIRED = ['name', 'version', 'description', 'author', 'agents', 'expertType', 'agentName',
            'displayName', 'profession', 'displayDescription', 'avatar', 'categoryId',
            'defaultInitPrompt', 'plugin', 'tags', 'quickPrompts']
# 名称、头衔、简介里不能出现的第三方品牌和平台词（公约 2.2.4、2.7.1）
BRANDS = ['小红书', '抖音', '快手', '微信', '视频号', '公众号', '腾讯', 'WorkBuddy', 'CodeBuddy', 'B站',
          '哔哩哔哩', '知乎', '豆瓣', '微博', 'Claude', 'Anthropic', 'ChatGPT', 'OpenAI', 'GPT',
          'DeepSeek', 'Kimi', '豆包', '通义', '文心', 'Word', 'WPS', 'Office']
# 打进包里的说明文字不能带网址（公约 2.5.2 引流；也不能把付费用户指向免费源码）
LEADS = re.compile(r'https?://|www\.|github\.com', re.I)
SKIP_PARTS = {'.claude-plugin', '__pycache__', '.DS_Store'}


def fail(msg):
    raise SystemExit(f'✗ {msg}')


def png_size(path):
    head = path.read_bytes()[:24]
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        fail(f'{path.name} 不是 PNG')
    return struct.unpack('>II', head[16:24])


def frontmatter(text, where):
    if not text.startswith('---\n'):
        fail(f'{where} 缺少开头的 ---')
    return text[4:text.index('\n---', 4)]


def bilingual(value, field):
    if not (isinstance(value, dict) and value.get('zh') and value.get('en')):
        fail(f'{field} 需要 {{zh, en}} 两种语言')


def tracked(rel):
    out = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard', rel],
                                  cwd=ROOT).decode().split('\0')
    return sorted({ROOT / n for n in out if n and (ROOT / n).is_file()})


def check(expert, meta):
    for key in REQUIRED:
        if key not in meta:
            fail(f'plugin.json 缺少必填字段 {key}')
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', meta['name']):
        fail('name 只能用小写字母、数字和连字符')
    if meta['plugin'] != meta['name']:
        fail('plugin 必须和 name 相同')
    if not re.fullmatch(r'\d+\.\d+\.\d+', meta['version']):
        fail('version 必须是语义化版本')
    if meta['expertType'] != 'agent':
        fail('本仓库的专家都是单人专家，expertType 填 agent')
    if not (isinstance(meta['author'], dict) and meta['author'].get('name') and meta['author'].get('email')):
        fail('author 需要 {name, email}')
    for key in ('displayName', 'profession', 'displayDescription', 'defaultInitPrompt'):
        bilingual(meta[key], key)
    n = len(meta['displayName']['zh'])
    if n > 15:
        fail(f'displayName.zh 是 {n} 个字，平台上限 15 个字（含标点）')
    n = len(meta['displayDescription']['zh'])
    if not 40 <= n <= 50:
        fail(f'displayDescription.zh 是 {n} 个字，必须 40～50 个字')
    for key in ('tags', 'quickPrompts'):
        if len(meta[key]) != 3:
            fail(f'{key} 必须正好 3 个')
        for i, item in enumerate(meta[key]):
            bilingual(item, f'{key}[{i}]')
    if meta['defaultInitPrompt'] != meta['quickPrompts'][0]:
        fail('defaultInitPrompt 必须和 quickPrompts 第一条一字不差')
    if meta['categoryId'] not in CATEGORIES:
        fail(f'categoryId {meta["categoryId"]} 不在平台的行业分类里')
    shown = ' '.join(meta[k][lang] for k in ('displayName', 'profession', 'displayDescription') for lang in ('zh', 'en'))
    hit = [b for b in BRANDS if b.lower() in shown.lower()]
    if hit:
        fail(f'名称、头衔或简介里有第三方品牌词：{hit}')

    avatar = expert / meta['avatar']
    if not avatar.is_file():
        fail(f'找不到头像 {meta["avatar"]}')
    if png_size(avatar) != (512, 512):
        fail(f'头像必须 512×512，现在是 {png_size(avatar)}')
    if avatar.stat().st_size > 500 * 1024:
        fail('头像超过 500KB')

    agent_files = [expert / a for a in meta['agents']]
    if [p.stem for p in agent_files].count(meta['agentName']) != 1:
        fail('agentName 必须对应 agents 里的一个文件名')
    for p in agent_files:
        if not p.is_file():
            fail(f'找不到 {p.relative_to(expert)}')
        fm = frontmatter(p.read_text(), p.name)
        if re.search(r'^tools\s*:', fm, re.M):
            fail(f'{p.name} 不能自己声明 tools，平台统一分配')
        if not re.search(rf'^name:\s*{re.escape(p.stem)}\s*$', fm, re.M):
            fail(f'{p.name} 的 name 必须是 {p.stem}')
        for field in ('description', 'displayName', 'profession'):
            if not re.search(rf'^{field}\s*:', fm, re.M):
                fail(f'{p.name} 缺少 {field}')
    for s in meta.get('skills', []):
        d = expert / s
        if not (d / 'SKILL.md').is_file():
            fail(f'技能目录 {s} 里没有 SKILL.md')
        if (d / 'extract_text.py').is_file() and (d / 'extract_text.py').read_bytes() != SHARED_EXTRACT.read_bytes():
            fail(f'{s}/extract_text.py 和共用版本不一致，先从 publishing/workbuddy/experts/ 复制过去')

    cc = expert / '.claude-plugin/plugin.json'
    if cc.is_file() and json.loads(cc.read_text())['version'] != meta['version']:
        fail('.claude-plugin/plugin.json 的版本号要和 WorkBuddy 的一致')


def market_readme(expert):
    """仓库 README 里有安装方法和仓库地址；付费包里只留功能说明。"""
    text = (expert / 'README.md').read_text()
    m = re.search(r'^## .*(怎么用|怎么装|安装|使用方法|Claude Code).*$', text, re.M)
    text = (text[:m.start()] if m else text).rstrip() + '\n'
    if LEADS.search(text):
        fail('README 的功能说明部分里有网址或引流字样')
    return text


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    slug = sys.argv[1]
    expert = ROOT / 'experts' / slug
    meta_path = expert / '.codebuddy-plugin/plugin.json'
    if not meta_path.is_file():
        fail(f'找不到 {meta_path.relative_to(ROOT)}')
    meta = json.loads(meta_path.read_text())
    if meta['name'] != slug:
        fail('目录名要和 plugin.json 的 name 相同')
    check(expert, meta)

    files = [p for p in tracked(f'experts/{slug}') if not SKIP_PARTS & set(p.relative_to(expert).parts)]
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    out = dist / f'{slug}-workbuddy-expert-{meta["version"]}.zip'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            rel = p.relative_to(expert).as_posix()
            if p.is_symlink():
                fail(f'不能打包符号链接：{rel}')
            if rel == 'README.md':
                z.writestr(f'{slug}/README.md', market_readme(expert))
                continue
            if p.suffix == '.md' and LEADS.search(p.read_text()):
                fail(f'{rel} 里有网址或引流字样')
            z.writestr(f'{slug}/{rel}', p.read_bytes())
    with zipfile.ZipFile(out) as z:
        expanded = sum(i.file_size for i in z.infolist())
        names = z.namelist()
    if out.stat().st_size > 3_000_000:
        out.unlink()
        fail('包超过 3MB')
    print(f'{out.relative_to(ROOT)}：{out.stat().st_size:,} 字节，展开 {expanded:,} 字节，{len(names)} 个文件')
    for n in names:
        print('  ', n)

    evalset = ROOT / 'publishing/workbuddy/experts' / slug / 'evalset'
    if evalset.is_dir():
        cases = [json.loads(l) for l in (evalset / 'cases.jsonl').read_text().splitlines() if l.strip()]
        types = sorted(c['case_type'] for c in cases)
        allowed = {'positive', 'boundary', 'composition', 'negative', 'out_of_scope'}
        if set(types) - allowed:
            fail(f'评测集有不认识的 case_type：{set(types) - allowed}')
        eout = dist / f'{slug}-evalset.zip'
        with zipfile.ZipFile(eout, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(evalset.rglob('*')):
                if p.is_file() and p.name != '.DS_Store':
                    z.write(p, p.relative_to(evalset).as_posix())
        print(f'{eout.relative_to(ROOT)}：{len(cases)} 条用例（{", ".join(types)}）')


if __name__ == '__main__':
    main()
