#!/usr/bin/env python3
"""读稿用的两个小检查。只用 Python 标准库。

用法：
  python3 script_check.py stats  <剧本.txt>
      按格式猜场次、地点、有台词的角色、每人的台词量，估台词时长。输出的是候选数字：
      写进报告前要通读核实（人物表在哪结束、有没有跨行的台词、场次标题认对没有），
      和原文对不上的以原文为准。识别不完整时会直接提示，不给人数和时长。
  python3 script_check.py quotes <报告.md> <剧本.txt>
      把报告里所有「」括起来的引文（可以跨行）拿去剧本里逐条搜，列出搜不到的、
      没有闭合的「。一条引文都没提取到时，说明校验没有完成。

剧本先用 extract_text.py 转成纯文本。文件里有 `<!-- 正文开始 -->`（和 `<!-- 正文结束 -->`）时，
只读这两行之间的正文：写剧本时立意、人物小传、分场提纲和正文放在同一个文件里。
"""
import re
import sys
import unicodedata
from collections import OrderedDict
from pathlib import Path

CN_NUM = '零〇一二三四五六七八九十百两'
SCENE_RE = re.compile(r'^#{3,}\s*\S|^(第[' + CN_NUM + r'\d]+[场景]|序场|终场)(\s|$|[：:·、])')
ACT_RE = re.compile(r'^##\s*(?!人物|Characters|Cast|Dramatis)\S|^(第[' + CN_NUM + r'\d]+幕|独幕|序幕|尾声|楔子)(\s|$|[：:·、])')
CAST_HEAD_RE = re.compile(r'^#*\s*(人物|人物表|剧中人物|登场人物|出场人物|Characters|Cast|Dramatis Personae)\s*[：:]?\s*$', re.I)
CAST_LINE_RE = re.compile(r'^(人物|人物表|剧中人物|登场人物|出场人物)\s*[：:]\s*(.+)$')
PLACE_RE = re.compile(r'^[【\[［]?\s*(地点|地)\s*[】\]］：:]\s*(.+)$')
INFO_RE = re.compile(r'^[【\[［]|^(时间|时)\s*[：:]')
STAGE_RE = re.compile(r'^[（(].*[)）]$')
# 英文名字可以是几个词（JOHN SMITH、Mr. Lee），按冒号前的完整名字取；中文名字不带空格
EN_NAME = r"[A-Z][A-Za-z.'’\-]*(?:[ \t][A-Z][A-Za-z.'’\-]*){0,3}"
CJK_NAME = r'[^\s：:，,—（(【\[［#>\-*]{1,10}?'
DIALOGUE_RE = re.compile(r'^(' + EN_NAME + '|' + CJK_NAME + r')\s*(?:[（(][^）)]*[)）])?\s*[：:]\s*(.+)$')
PLAIN_CAST_RE = re.compile(r'^(?:(' + EN_NAME + r')\s*(——|—|：|:|，|,)|([^\s：:，,—（(]{1,10})\s*(——|—|：|:|，|,|\s))\s*(.*)$')
BULLET_RE = re.compile(r'^[-*•·]\s*(' + EN_NAME + r'(?=\s*(?:[：:，,—(（]|$))|[^\s：:，,—（(]{1,10})')
NOT_NAMES = {'时间', '地点', '时', '地', '人物', '编剧', '作者', '剧名', '布景', '幕启', '注', '备注', '说明',
             'Time', 'Place', 'Setting', 'Note', 'Notes', 'Scene', 'Characters', 'Cast', 'Title', 'Author'}
PAREN_RE = re.compile(r'[（(][^）)]*[)）]')
WORD_RE = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")


def read(path):
    data = Path(path).read_bytes()
    for enc in ('utf-8-sig', 'gb18030'):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise SystemExit(f'读不出 {path} 的编码，请先用 extract_text.py 转成 UTF-8 文本。')


BODY_START, BODY_END = '<!-- 正文开始 -->', '<!-- 正文结束 -->'


def read_script(path):
    text = read(path)
    if BODY_START in text:
        text = text.split(BODY_START, 1)[1]
        if BODY_END in text:
            text = text.split(BODY_END, 1)[0]
    return text


def is_cjk(ch):
    o = ord(ch)
    return 0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF or 0xF900 <= o <= 0xFAFF


def measure(text):
    """台词量：去掉括号里的表演提示；中文数字，英文数词，两种分开算。"""
    text = PAREN_RE.sub('', text)
    return sum(1 for ch in text if is_cjk(ch)), len(WORD_RE.findall(text))


def plain_cast(s):
    m = PLAIN_CAST_RE.match(s)
    if not m:
        return None
    return (m.group(1) or m.group(3)), (m.group(2) or m.group(4)), m.group(5)


def parse(lines):
    cast, cast_style = [], None
    tentative, ambiguous = [], []  # 按「名字：描述」写的人物表行，也可能其实是台词
    in_cast, cast_done = False, False
    scenes = OrderedDict()
    current, act = None, None
    places, roles = [], OrderedDict()
    counts = {'content': 0, 'dialogue': 0, 'stage': 0, 'cont': 0, 'other': 0, 'stage_size': 0}
    prev, pending = None, None

    def scene_key():
        nonlocal current
        if current is None:
            current = act or '（未分场）'
            scenes.setdefault(current, OrderedDict())
        return current

    def add_line(name, text, cont=False):
        cjk, words = measure(text)
        r = roles.setdefault(name, {'lines': 0, 'cjk': 0, 'words': 0, 'cont': 0, 'scenes': []})
        if cont:
            r['cont'] += 1
        else:
            r['lines'] += 1
        r['cjk'] += cjk
        r['words'] += words
        key = scene_key()
        if key not in r['scenes']:
            r['scenes'].append(key)
        scenes[key][name] = scenes[key].get(name, 0) + 1

    for line in lines:
        s = line.strip()
        if not s or s.startswith('>'):
            continue
        if s.startswith('# ') and not s.startswith('##'):
            continue
        if CAST_HEAD_RE.match(s) and not cast_done:
            in_cast = True
            continue
        m = CAST_LINE_RE.match(s)
        if m and not roles and not cast_done and current is None:
            cast += [n.strip() for n in re.split(r'[、，,；;\s]+', m.group(2)) if n.strip()]
            continue
        heading = s.startswith('#') or ACT_RE.match(s) or SCENE_RE.match(s) or INFO_RE.match(s) or STAGE_RE.match(s)
        if in_cast:
            if heading:
                # 人物表后面接的是标题、时间地点或舞台提示：前面那些行确实是人物表
                in_cast, cast_done, tentative = False, True, []
            else:
                b = BULLET_RE.match(s)
                pc = None if b else plain_cast(s)
                if b and cast_style != 'plain':
                    cast_style = 'bullet'
                    cast.append(b.group(1))
                    continue
                if pc and cast_style != 'bullet' and pc[0] not in cast and pc[0] not in NOT_NAMES:
                    cast_style = 'plain'
                    cast.append(pc[0])
                    if pc[1] in ('：', ':'):
                        tentative.append(s)  # 「名字：……」看不出是介绍还是台词，等人物表怎么结束再定
                    continue
                # 名字重复了、或者这一行不像人物表：没有标题就直接接了台词，前面的「名字：……」都存疑
                in_cast, cast_done = False, True
                ambiguous, tentative = tentative, []
        counts['content'] += 1
        if ACT_RE.match(s):
            act = re.sub(r'^#+\s*', '', s)
            current, prev, pending = None, None, None
            counts['content'] -= 1
            continue
        if SCENE_RE.match(s):
            name = re.sub(r'^#+\s*', '', s)
            current = f'{act} {name}' if act else name
            scenes.setdefault(current, OrderedDict())
            prev, pending = None, None
            counts['content'] -= 1
            continue
        pm = PLACE_RE.match(s)
        if pm:
            places.append(pm.group(2).strip())
        if pm or INFO_RE.match(s):
            scene_key()
            counts['content'] -= 1
            prev = None
            continue
        if STAGE_RE.match(s):
            counts['stage'] += 1
            counts['stage_size'] += sum(measure(s[1:-1]))
            scene_key()
            prev = None
            continue
        if s in cast or s in roles:  # 名字单独一行，下一行是台词
            pending, prev = s, None
            counts['content'] -= 1
            continue
        if pending:
            add_line(pending, s)
            counts['dialogue'] += 1
            prev, pending = pending, None
            continue
        sp = re.match(r'^(\S{1,10})[\s　]+(\S.*)$', s)
        if sp and sp.group(1) in cast and any(is_cjk(c) for c in sp.group(1)):  # 「周老师　您是……？」
            add_line(sp.group(1), sp.group(2))
            counts['dialogue'] += 1
            prev = sp.group(1)
            continue
        m = DIALOGUE_RE.match(s)
        if m and m.group(1).strip() not in NOT_NAMES:
            name = m.group(1).strip()
            add_line(name, m.group(2))
            counts['dialogue'] += 1
            prev = name
            continue
        if prev:  # 紧跟在台词后面、没有名字的段落：可能是跨行台词，也可能是没加括号的舞台提示
            add_line(prev, s, cont=True)
            counts['cont'] += 1
            continue
        counts['other'] += 1
        counts['stage_size'] += sum(measure(s))
        scene_key()
    if '（未分场）' in scenes and not scenes['（未分场）']:
        del scenes['（未分场）']  # 剧名、编剧署名这类开头的行，不算一场
    if in_cast and tentative:
        ambiguous = tentative
    return cast, scenes, places, roles, counts, ambiguous


def warnings_for(cast, roles, counts, ambiguous=()):
    w = []
    if ambiguous:
        shown = '；'.join(f'「{x}」' for x in ambiguous[:6]) + ('……' if len(ambiguous) > 6 else '')
        w.append(f'人物表后面没有场次标题、时间地点或舞台提示，直接接了台词。下面 {len(ambiguous)} 行按人物表算了，'
                 f'也可能其实是台词（待核）：{shown}')
    content = max(counts['content'], 1)
    if not roles:
        w.append('一句台词都没认出来（可能整段被当成了人物表，或者台词不是「名字：台词」的写法）')
    elif counts['dialogue'] / content < 0.3:
        w.append(f'认出的台词只占正文段落的 {counts["dialogue"] / content:.0%}，大部分段落没认出是谁说的')
    if counts['cont'] and counts['cont'] > 0.2 * max(counts['dialogue'], 1):
        w.append(f'有 {counts["cont"]} 段没有名字的续行，按上一位说话人算了；它们也可能是没加括号的舞台提示')
    if len(cast) > 20:
        w.append(f'人物表认出了 {len(cast)} 项，可能把台词也当成了人物表')
    if cast and len(roles) >= 2:
        outside = [n for n in roles if n not in cast]
        if len(outside) > len(roles) / 2:
            w.append('说话人大多不在人物表里：' + '、'.join(outside[:8]) + '，可能认错了名字')
    return w


def minutes(cjk, words):
    lo = cjk / 220 + words / 160
    hi = cjk / 180 + words / 130
    return lo, hi


def stats(path):
    cast, scenes, places, roles, counts, ambiguous = parse(read_script(path).splitlines())
    warns = warnings_for(cast, roles, counts, ambiguous)
    print('【候选数字】脚本按格式猜的。写进报告前通读核实：人物表在哪结束、有没有跨行的台词、场次标题认对没有；和原文对不上的以原文为准。')
    if warns:
        print('⚠ 识别不完整，下面的人数、字数和时长不能直接用，请通读剧本自己数，报告里写明是按原文估的：')
        for x in warns:
            print('  - ' + x)
    print(f'人物表：' + ('、'.join(cast) if cast else '（没认出人物表）'))
    print(f'场次：{len(scenes)}')
    for k, who in scenes.items():
        print(f'  {k}：' + ('、'.join(who) if who else '（没有认出台词）'))
    uniq = list(OrderedDict.fromkeys(places))
    print(f'地点：{len(uniq)} 处' + ('（' + '；'.join(uniq) + '）' if uniq else '（没找到【地点】行，请从舞台提示判断）'))
    head = '认出的说话人（不完整，只用来对照原文）' if warns else f'有台词的角色：{len(roles)} 个'
    print(head)
    for name, r in sorted(roles.items(), key=lambda kv: -(kv[1]['cjk'] + kv[1]['words'])):
        size = '，'.join(x for x in (f'{r["cjk"]} 字' if r['cjk'] else '', f'{r["words"]} 个英文词' if r['words'] else '') if x) or '0 字'
        extra = f'（含 {r["cont"]} 段续行）' if r['cont'] else ''
        print(f'  {name}：{r["lines"]} 句{extra}，{size}，出现在 {len(r["scenes"])} 场')
    missing = [n for n in roles if cast and n not in cast]
    if missing and not warns:
        print('人物表里没有、但有台词的：' + '、'.join(missing) + '（可能是格式问题，也可能是作者漏写）')
    silent = [n for n in cast if n not in roles]
    if silent:
        print('人物表里有、但没认出台词的：' + '、'.join(silent))
    if warns:
        print('台词字数和演出时长：不给。识别不完整时这两个数会错得很远。')
        return
    print('演员数：脚本只数有台词的角色。还要加上没台词的角色和群众演员；能不能一人兼几角是待核的假设，'
          '要看不说话时在不在台上、换装来不来得及。')
    names = list(roles)
    pairs = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]
             if not set(roles[a]['scenes']) & set(roles[b]['scenes'])]
    if pairs and len(scenes) > 1:
        print('从不在同一场说话的（兼角的候选，待核）：' + '；'.join(f'{a}/{b}' for a, b in pairs[:12])
              + ('……' if len(pairs) > 12 else ''))
    cjk = sum(r['cjk'] for r in roles.values())
    words = sum(r['words'] for r in roles.values())
    parts = []
    if cjk:
        parts.append(f'中文台词 {cjk} 字（每分钟 180～220 字）')
    if words:
        parts.append(f'英文台词 {words} 词（按一般英语口语每分钟 130～160 词粗估）')
    print('台词量：' + '；'.join(parts) + '。不含括号里的表演提示和舞台提示'
          + (f'；其中 {counts["cont"]} 段是没有名字的续行' if counts['cont'] else ''))
    lo, hi = minutes(cjk, words)
    print(f'台词时间：约 {lo:.1f}～{hi:.1f} 分钟。停顿、动作、换景另算，实际演出通常更长')
    spoken = cjk + words
    ratio = f'，是台词量的 {counts["stage_size"] / spoken:.0%}' if spoken else ''
    print(f'舞台提示：{counts["stage"]} 段；认不出的其他段落：{counts["other"]} 段；'
          f'两者合计约 {counts["stage_size"]} 字{ratio}（写剧本时舞台提示不超过台词的一半）')


# ---------- 引文核对 ----------

BLOCK_START = re.compile(r'^\s*(\||#|>|[-*+]\s|\d+[.、)]\s?)')


def wide(ch):
    return unicodedata.east_asian_width(ch) in 'WF'


def norm(s):
    """只把排版换行接起来：换行两边有一边是全角字符就直接接，否则换成一个空格。词和词之间的空格不删。"""
    s = s.replace('\r', '')
    s = re.sub(r'(?<=(\S))[ \t\u3000]*\n[\s\u3000]*(?=(\S))',
               lambda m: '' if wide(m.group(1)) or wide(m.group(2)) else ' ', s)
    return re.sub(r'[ \t]+', ' ', s).strip()


def blocks(text):
    """按空行和 Markdown 结构（表格行、标题、列表项）切块；引文可以在块里跨行，不能跨块。"""
    cur, start = [], 1
    for no, line in enumerate(text.split('\n'), 1):
        if not line.strip() or BLOCK_START.match(line):
            if cur:
                yield start, '\n'.join(cur)
            cur, start = ([line], no) if line.strip() else ([], no + 1)
        else:
            if not cur:
                start = no
            cur.append(line)
    if cur:
        yield start, '\n'.join(cur)


def extract(report):
    found, unclosed, stray = [], [], []
    for start, block in blocks(report):
        stack = []
        for i, ch in enumerate(block):
            if ch == '「':
                stack.append(i)
            elif ch == '」':
                if not stack:
                    stray.append(start + block.count('\n', 0, i))
                    continue
                a = stack.pop()
                if not stack:  # 最外层闭合：里面套的「」算原文的一部分
                    found.append((start + block.count('\n', 0, a), block[a + 1:i]))
        for a in stack:
            unclosed.append((start + block.count('\n', 0, a), block[a + 1:a + 21].replace('\n', ' ')))
    return found, unclosed, stray


def quotes(report, script):
    found, unclosed, stray = extract(read(report))
    flat = norm(read_script(script))
    bad = [(no, q) for no, q in found if not norm(q) or norm(q) not in flat]
    ok = True
    if not found:
        print('报告里一条「」引文都没提取到：校验没有完成。引文要用「」括起来；每条意见都应该引原文。')
        ok = False
    else:
        print(f'引文 {len(found)} 条，剧本里搜不到 {len(bad)} 条。')
    for no, q in bad:
        hint = '（中间有省略号，原文要整句照抄）' if '……' in q or '...' in q else ''
        print(f'  报告第 {no} 行：「{q}」{hint}')
    if bad:
        print('改成剧本里一字不差的原句；记不清原话就不引，改成描述位置。「」只用来括原文。')
        ok = False
    for no, head in unclosed:
        print(f'  报告第 {no} 行有没闭合的「：「{head}……')
        ok = False
    for no in stray:
        print(f'  报告第 {no} 行有多出来的」')
        ok = False
    sys.exit(0 if ok else 1)


def main():
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == 'stats':
        stats(args[1])
    elif len(args) == 3 and args[0] == 'quotes':
        quotes(args[1], args[2])
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
