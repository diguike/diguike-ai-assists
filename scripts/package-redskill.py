#!/usr/bin/env python3
"""Build the Xiaohongshu Red Skill package from a verified WorkBuddy ZIP.

Red Skill only accepts text/code files: its uploader silently drops .woff2 and the
extension-less LICENSE, and the engine then refuses to start (theme font missing).
So this build uses system fonts, ships LICENSE.txt, and leaves other platforms' names
out of the public text (author's rule for Xiaohongshu).
Usage: python3 scripts/package-redskill.py [source.zip]
"""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'dist' / 'topic-to-video-workbuddy-1.0.2.zip'
VERSION = '1.0.0'
OUT = ROOT / 'dist' / f'topic-to-video-redskill-{VERSION}.zip'
ALLOWED = {'.md', '.txt', '.html', '.css', '.js', '.py', '.json'}
BANNED = re.compile('抖音|视频号|B站|微信|WorkBuddy|Bilibili|Douyin|WeChat')

# (file, old, new): each must match exactly once
PATCHES = [
    ('engine/theme.py', "'Songti SC': (", "'WenKai GB': ('Kaiti SC', 'STKaiti', 'KaiTi', 'PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', 'WenQuanYi Zen Hei'),\n"
     "            'Studio Display': ('PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', 'WenQuanYi Zen Hei'),\n            'Songti SC': ("),
    ('engine/theme.py', "            raise FileNotFoundError(f'theme font missing: assets/{self.font_file}')",
     "            self.font_file = None  # this edition ships no font files: use the system stand-ins in FALLBACK"),
    ('engine/theme.py', "        self.fonts = [dict(x) for x in cfg.get('fonts') or []]\n        for x in self.fonts:\n            if not (ASSETS / x['file']).exists():\n                raise FileNotFoundError(f\"theme font missing: assets/{x['file']}\")",
     "        self.fonts = [dict(x) for x in cfg.get('fonts') or [] if (ASSETS / x['file']).exists()]"),
    ('engine/cli.py', "font = ImageFont.truetype(str(theme.ASSETS / 'WenKaiGB-Medium.ttf'), 30)", "font = cjk_font(30)"),
    ('engine/cli.py', "small = ImageFont.truetype(str(theme.ASSETS / 'WenKaiGB-Medium.ttf'), 22)", "small = cjk_font(22)"),
    ('engine/cli.py', "tiny = ImageFont.truetype(str(theme.ASSETS / 'WenKaiGB-Medium.ttf'), 18)", "tiny = cjk_font(18)"),
    ('engine/cli.py', "    pick = ('s00', 's01', 's02', 's03', 's04', 's05')\n", """    pick = ('s00', 's01', 's02', 's03', 's04', 's05')

    def cjk_font(size):
        for f in ('/System/Library/Fonts/PingFang.ttc', '/System/Library/Fonts/Hiragino Sans GB.ttc', '/System/Library/Fonts/STHeiti Medium.ttc',
                  'C:/Windows/Fonts/msyh.ttc', '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'):
            if Path(f).exists():
                return ImageFont.truetype(f, size)
        return ImageFont.load_default(size)

"""),
    ('SKILL.md', '交付MP4、字幕、封面和抖音/小红书/视频号/B站发布文案', '交付MP4、字幕、封面和小红书等平台的发布文案'),
    ('SKILL.md', '竖屏 30 秒～3 分钟，B站可横屏 5～15 分钟', '竖屏 30 秒～3 分钟，长视频可横屏 5～15 分钟'),
    ('SKILL.md', '命令的 WorkBuddy、Claude Code 等宿主', '命令的 AI 助手（如 Claude Code）'),
    ('SKILL.md', '抖音、小红书、视频号、B站的标题、正文和标签', '目标平台的标题、正文和标签'),
    ('SKILL.md', '## 数据与使用边界\n', '## 数据与使用边界\n\n- 这一版不带字体文件，用系统自带的中文字体（Mac 楷体 / 苹方，Windows 楷体 / 微软雅黑），不同电脑上字形会有差别。\n'),
    ('SKILL.md', 'macOS 和 Linux 容器已验证，Windows 仍需真实用户验证', '这一版在 macOS 上验证过，Windows 和 Linux 还没有验证'),
    ('playbooks/topic-to-video.md', '面向抖音、小红书、视频号和B站的知识讲解创作', '面向小红书等平台的知识讲解创作'),
    ('playbooks/topic-to-video.md', '## 抖音', '## 快节奏短视频'),
    ('playbooks/topic-to-video.md', '## 视频号', '## 转发型短视频'),
    ('playbooks/topic-to-video.md', '## B站', '## 中长视频'),
    ('playbooks/topic-to-video.md', '抖音开头突出具体问题，小红书正文补充解释和来源，视频号适合转发的日常表达，B站补充简介、来源与适用的章节结构', '快节奏短视频开头突出具体问题，小红书正文补充解释和来源，转发型用日常表达，中长视频补充简介、来源与适用的章节结构'),
    ('playbooks/topic-to-video.md', '| 抖音 |', '| 快节奏短视频 |'),
    ('playbooks/topic-to-video.md', '| 视频号 |', '| 转发型短视频 |'),
    ('playbooks/topic-to-video.md', '| B站 |', '| 中长视频 |'),
    ('engine/build.py', 'the Bilibili 16:9 cover keeps', 'the 16:9 cover keeps'),
]


def main():
    files = {}
    with zipfile.ZipFile(SRC) as z:
        for i in z.infolist():
            if not i.is_dir():
                files[i.filename.split('/', 1)[1]] = z.read(i)
    files['LICENSE.txt'] = files.pop('LICENSE')
    for n in ('SmileySans', 'WenKaiGB'):
        files.pop(f'assets/{n}-LICENSE.txt')  # the fonts they cover are not shipped
    text = {k: v.decode() for k, v in files.items() if Path(k).suffix in ALLOWED}
    dropped = sorted(set(files) - set(text))
    assert all(Path(k).suffix == '.woff2' for k in dropped), dropped
    # front matter: drop WorkBuddy-only fields and set this edition's version
    head, body = text['SKILL.md'].split('\n---\n', 1)
    keep = [ln for ln in head.split('\n') if not re.match(r'(display_name|display_name_en|description_zh|description_en|examples_zh|examples_en):', ln)]
    text['SKILL.md'] = '\n'.join(re.sub(r'^version:.*', f'version: "{VERSION}"', ln) for ln in keep) + '\n---\n' + body
    for name, old, new in PATCHES:
        assert text[name].count(old) == 1, (name, old, text[name].count(old))
        text[name] = text[name].replace(old, new)
    for name in ('themes/type.json', 'themes/shouxie.json', 'references/style.md'):
        text[name] = text[name].replace('霞鹜文楷', '系统楷体').replace('得意黑', '系统粗黑')
    # the one code use left: episode authors may name a cover file 'B站…'; keep that behaviour
    for name, t in text.items():
        hits = [ln for ln in t.split('\n') if BANNED.search(ln)]
        assert not hits or name == 'engine/build.py', (name, hits[:3])
    OUT.unlink(missing_ok=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(text):
            z.writestr(f'topic-to-video/{name}', text[name])
    print(OUT, f'{OUT.stat().st_size:,} bytes, {len(text)} files; dropped {dropped}')


if __name__ == '__main__':
    main()
