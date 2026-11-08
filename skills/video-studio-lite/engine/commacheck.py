"""Commas the script itself put in the wrong place, found before any voice is made.

The author (2026-11-08, S05-12): 「有时候句子本身它的那个逗号放的位置就不太对，要纠错」. A comma
right after 越容易 / 就 / 把 / 可以 cuts a phrase from the verb or object it leads into
(「它越容易，漏看前面的东西」); a person reads straight through, and the voice, made to pause
there, sounds read off a page. These words never end a phrase, so a comma after one is flagged.
A comma after 的 is left alone: 「值得的，画成图讲给你」 reads fine as topic + comment.
"""
import re

import jieba

# words that lead into what follows: degree and time adverbs, modals, prepositions, conjunctions
# joining two nouns, the adverbial and complement particles 地 / 得
LEADS = set('越 就 才 也 都 很 更 最 太 还 再 又 却 把 被 让 给 向 从 跟 和 与 及 或 地 得 往 朝 比 '
            '容易 难以 可以 能够 应该 需要 必须 正在 已经 不会 没法 无法 愿意 开始 继续 越来越 能 会 要 敢'.split())
SPLIT = re.compile(r'[，,]')


def scan(items):
    """items: [(slide id, narration)]. Returns (lines for poly.txt, count)."""
    jieba.setLogLevel(60)
    lines = []
    for sid, text in items:
        for m in SPLIT.finditer(text):
            head = re.split(r'[。！？；：、，,!?;:]', text[:m.start()])[-1]
            words = [w for w in jieba.lcut(head) if w.strip()]
            if words and words[-1] in LEADS:
                tail = text[m.end():m.end() + 8]
                lines.append(f'{sid:5s} 「{words[-1]}」后面的逗号把它和后面的词拆开了：{head[-10:]}，{tail}  '
                             f'（去掉逗号连着读，或改写）')
    head = ['', '# 逗号可能放错了（配音前改稿子：逗号只留在真人换气的地方，不要照着念）'] + (lines or ['（无）'])
    return head, len(lines)
