#!/usr/bin/env python3
"""Build a self-contained WorkBuddy ZIP; only tracked source files are included."""
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'video-studio-lite'
VERSION = '1.0.2'
SLUG = 'topic-to-video'
META = {
    'display_name': '选题成片：AI动画短视频生成器',
    'display_name_en': 'Topic to Video: AI Animated Short Video Maker',
    'description_zh': '给一个选题、想法或产品介绍，自动完成调研、写口播稿、事实核查、分镜、中文配音和动画渲染，交付可直接发布的MP4、字幕、封面及抖音、小红书、视频号、B站发布文案。可做知识科普、教程、原理动画、大字口播、产品介绍、宣传片和系列栏目，适合自媒体博主和零基础新手，越用越贴合账号风格。不含真人出镜剪辑；本机渲染，需安装uv并联网配音。',
    'description_en': 'Turn a topic, idea or product brief into a finished Chinese animated short video: research, script, fact-check, storyboard, narration and rendering. Explainers, tutorials, kinetic-text talks, product intros, promos and series, with MP4, subtitles, covers and post copy for Douyin, Xiaohongshu, WeChat Channels and Bilibili. No live-action editing; renders locally, needs uv and online TTS.',
    'examples_zh': [
        '帮我做一期短视频：为什么飞机能飞起来。我只有这个想法，调研、写稿、配音和动画都交给你，要发抖音和小红书。',
        '给我的记账App做一个60秒产品介绍视频，讲清它解决什么问题、怎么用，附小红书和视频号的发布文案。',
        '做一条竖屏大字口播：普通人坚持写作的3个理由。以后每周一期，帮我定好系列名和固定片尾。',
    ],
    'examples_en': [
        'Make a short video on why planes can fly for Douyin and Xiaohongshu; I only have the idea, you handle the rest.',
        'Create a 60-second product intro for my budgeting app: the problem, how it works, plus post copy.',
        'Make a vertical kinetic-text talk on three reasons to keep writing, set up as a weekly series with a fixed outro.',
    ],
    'version': VERSION,
    'author': '递归客',
}


def main():
    # Include tracked files plus changes/new source files, while respecting .gitignore.
    listed = subprocess.check_output(
        ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard',
         'skills/video-studio-lite'], cwd=ROOT,
    ).decode().split('\0')
    files = sorted({ROOT / name for name in listed if name and (ROOT / name).is_file()})
    # Installation README stays in the source repo; the marketplace entrypoint is SKILL.md.
    files = [p for p in files if p.name != 'README.md' and not any(
        part in {'__pycache__', '.DS_Store', 'stats', 'work', 'out', '.venv'}
        for part in p.relative_to(SKILL).parts
    )]
    assert SKILL / 'LICENSE' in files, 'Missing bundled MIT license'
    assert SKILL / 'engine/polycheck.py' in files, 'Missing polyphone scanner'
    assert not any(p.name == 'asr_readback.py' for p in files)
    out = ROOT / 'dist' / f'{SLUG}-workbuddy-{VERSION}.zip'
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            assert not p.is_symlink(), f'Cannot publish a symlink: {p}'
            data = p.read_bytes()
            if p.name == 'SKILL.md' and p.parent == SKILL:
                text = data.decode().replace('name: video-studio-lite\n', f'name: {SLUG}\n', 1)
                end = text.index('\n---', 4)
                fields = ''.join(f'{k}: {json.dumps(v, ensure_ascii=False)}\n'
                                 for k, v in META.items())
                data = (text[:end] + '\n' + fields.rstrip() + text[end:]).encode()
            # WorkBuddy's parser rejects third-level resource directories.
            relative = p.relative_to(SKILL).as_posix()
            relative = relative.replace('assets/fonts/', 'assets/').replace('themes/parts/', 'themes/')
            assert len(Path(relative).parts) <= 2, f'Directory nesting exceeds platform limit: {relative}'
            if p.suffix in {'.py', '.js', '.css', '.json', '.md', '.txt'}:
                content = data.decode()
                content = content.replace('assets/fonts/', 'assets/').replace('themes/parts/', 'themes/')
                content = content.replace('fonts/WenKaiGB-Medium.woff2', 'WenKaiGB-Medium.woff2')
                content = content.replace('fonts/StudioDisplay-Regular.woff2', 'StudioDisplay-Regular.woff2')
                content = content.replace("theme.ASSETS / 'fonts' /", 'theme.ASSETS /')
                content = content.replace("PARTS = THEMES / 'parts'", 'PARTS = THEMES')
                content = content.replace("p.stem for p in THEMES.glob('*.json')",
                                          "p.stem for p in THEMES.glob('*.json') if p.stem not in PART_FILES.values()")
                data = content.encode()
            z.writestr(f'{SLUG}/' + relative, data)
    with zipfile.ZipFile(out) as z:
        expanded = sum(i.file_size for i in z.infolist())
    if out.stat().st_size > 3_000_000 or expanded > 3 * 1024 * 1024:
        out.unlink()
        raise SystemExit('Package exceeds compressed (3,000,000) or expanded (3 MiB) limit')
    print(f'{out}\n{out.stat().st_size:,} bytes ZIP; {expanded:,} bytes expanded; {len(files)} files')


if __name__ == '__main__':
    main()
