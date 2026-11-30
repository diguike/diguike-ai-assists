#!/usr/bin/env python3
"""把用户给的稿子或材料转成纯文本，方便逐段审读。只用 Python 标准库。

用法：python3 extract_text.py <文件> [-o 输出.md]

- .md / .txt：原样读出（UTF-8，读不了再试 GB18030）。
- .docx：按文档顺序读正文段落和表格（表格转成按行的 Markdown 表），文本框单独标出、不重复输出；
  脚注、尾注附在文末，正文里的脚注位置标成 [^N]。图片、公式提取不出文字，开头会注明有几处。
- .pdf：调用系统的 pdftotext，每页前加 <!-- page N -->（N 是文件里的第几页，不一定是书上印的页码）。
  没装 pdftotext 会报错退出。
其他格式报错退出，请用户另存为 Word 或直接粘贴正文。
"""
import shutil
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
MATH = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
MC = '{http://schemas.openxmlformats.org/markup-compatibility/2006}'


def read_plain(path):
    data = path.read_bytes()
    if data[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return data.decode('utf-16')
    for enc in ('utf-8-sig', 'gb18030'):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise SystemExit(f'读不出 {path.name} 的编码，请另存为 UTF-8 文本。')


def para_text(p, boxes, stats):
    """一个段落里的文字；文本框里的内容收进 boxes 另行输出，避免重复。"""
    parts = []

    def walk(node):
        for ch in node:
            tag = ch.tag
            if tag == MC + 'AlternateContent':  # 新写法和兼容写法各存一份，只取一份
                branch = ch.find(MC + 'Choice')
                if branch is None:
                    branch = ch.find(MC + 'Fallback')
                if branch is not None:
                    walk(branch)
                continue
            if tag == W + 'txbxContent':
                boxes.append(ch)
                continue
            if tag in (W + 'drawing', W + 'pict') and ch.find('.//' + W + 'txbxContent') is None:
                stats['图片'] += 1
            if tag == MATH + 'oMath':
                stats['公式'] += 1
            if tag == W + 't' and ch.text:
                parts.append(ch.text)
            elif tag == W + 'tab':
                parts.append('\t')
            elif tag in (W + 'br', W + 'cr'):
                parts.append('\n')
            elif tag in (W + 'footnoteReference', W + 'endnoteReference'):
                prefix = '' if tag == W + 'footnoteReference' else 'e'
                parts.append(f'[^{prefix}{ch.get(W + "id")}]')
            walk(ch)

    walk(p)
    return ''.join(parts)


def blocks(container, out, stats):
    """按文档顺序输出段落和表格。"""
    for ch in container:
        tag = ch.tag
        if tag == W + 'p':
            boxes = []
            text = para_text(ch, boxes, stats)
            if text.strip():
                out.append(text)
            for box in boxes:
                stats['文本框'] += 1
                sub = []
                blocks(box, sub, stats)
                if sub:
                    out.append('［文本框］' + ' / '.join(s.replace('\n', ' ') for s in sub))
        elif tag == W + 'tbl':
            stats['表格'] += 1
            rows = []
            for tr in ch.findall(W + 'tr'):
                cells = []
                for tc in tr.findall(W + 'tc'):
                    sub = []
                    blocks(tc, sub, stats)
                    cells.append(' '.join(s.replace('\n', ' ') for s in sub).replace('|', '｜'))
                    span = tc.find(f'{W}tcPr/{W}gridSpan')
                    if span is not None and (span.get(W + 'val') or '1').isdigit():
                        extra = int(span.get(W + 'val')) - 1
                        if extra > 0:
                            stats['合并单元格'] += 1
                            cells += ['〃'] * extra  # 横向合并：后面几格写〃，表示同左
                    if tc.find(f'{W}tcPr/{W}vMerge') is not None and not cells[-1]:
                        stats['合并单元格'] += 1
                        cells[-1] = '〃'  # 纵向合并的续格：同上
                rows.append(cells)
            if rows:
                ncol = max(len(r) for r in rows)
                lines = ['| ' + ' | '.join(r + [''] * (ncol - len(r))) + ' |' for r in rows]
                lines.insert(1, '|' + ' --- |' * ncol)
                out.append('\n'.join(lines))
        elif tag == W + 'sdt':
            content = ch.find(W + 'sdtContent')
            if content is not None:
                blocks(content, out, stats)
        elif tag in (W + 'customXml', W + 'ins', W + 'smartTag'):
            blocks(ch, out, stats)


def notes(z, name, tag, prefix, stats):
    if name not in z.namelist():
        return []
    root = ET.fromstring(z.read(name))
    out = []
    for note in root.iter(W + tag):
        nid = note.get(W + 'id')
        if nid is None or int(nid) < 1:  # 0 和负数是分隔符，不是真注释
            continue
        sub = []
        blocks(note, sub, stats)
        text = ' '.join(s.strip() for s in sub if s.strip())
        if text:
            out.append(f'[^{prefix}{nid}]: {text}')
    return out


def read_docx(path):
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise SystemExit(f'{path.name} 不是有效的 .docx（老版 .doc 请先另存为 .docx）。')
    stats = Counter()
    with z:
        doc = ET.fromstring(z.read('word/document.xml'))
        body = doc.find(W + 'body')
        out = []
        blocks(body if body is not None else doc, out, stats)
        text = '\n\n'.join(out)
        foot = notes(z, 'word/footnotes.xml', 'footnote', '', stats) + notes(z, 'word/endnotes.xml', 'endnote', 'e', stats)
        images, formulas = stats['图片'], stats['公式']
    if foot:
        text += '\n\n---\n\n## 脚注与尾注\n\n' + '\n'.join(foot)
    notes_line = []
    if images > 0:
        notes_line.append(f'{images} 处图片或图形没有提取成文字')
    if formulas:
        notes_line.append(f'{formulas} 处公式没有提取成文字')
    if stats['表格']:
        notes_line.append(f'{stats["表格"]} 个表格按行转成了表格')
    if stats['合并单元格']:
        notes_line.append(f'{stats["合并单元格"]} 处合并单元格，用〃表示同左或同上')
    if stats['文本框']:
        notes_line.append(f'{stats["文本框"]} 个文本框单独标为［文本框］')
    if notes_line:
        text = f'<!-- 提取说明：{"；".join(notes_line)} -->\n\n' + text
    return text


def read_pdf(path):
    if not shutil.which('pdftotext'):
        raise SystemExit('当前环境没有 pdftotext，读不了 PDF。请把 PDF 另存为 Word，或直接粘贴正文。')
    raw = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-layout', str(path), '-'],
                         capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    pages = raw.split('\f')
    if pages and not pages[-1].strip():
        pages.pop()
    if not any(p.strip() for p in pages):
        raise SystemExit(f'{path.name} 抽不出文字，可能是扫描件。请提供可复制文字的版本。')
    head = '<!-- 提取说明：page N 是文件里的第 N 页，不一定是书上印的页码 -->\n\n'
    return head + '\n\n'.join(f'<!-- page {i} -->\n{p.strip()}' for i, p in enumerate(pages, 1))


def main():
    args = sys.argv[1:]
    out = None
    if '-o' in args:
        i = args.index('-o')
        out = Path(args[i + 1])
        args = args[:i] + args[i + 2:]
    if len(args) != 1:
        raise SystemExit(__doc__)
    path = Path(args[0])
    if not path.is_file():
        raise SystemExit(f'找不到文件：{path}')
    suffix = path.suffix.lower()
    if suffix in ('.md', '.markdown', '.txt'):
        text = read_plain(path)
    elif suffix == '.docx':
        text = read_docx(path)
    elif suffix == '.pdf':
        text = read_pdf(path)
    else:
        raise SystemExit(f'不支持 {suffix} 格式，请另存为 .docx、.md 或 .txt。')
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding='utf-8')
        print(f'{out}：{len(text)} 字符，{text.count(chr(10)) + 1} 行')
    else:
        sys.stdout.write(text)


if __name__ == '__main__':
    main()
