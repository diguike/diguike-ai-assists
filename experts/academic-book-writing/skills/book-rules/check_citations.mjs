#!/usr/bin/env node
// 引文机检（书稿项目用）：扫描 manuscript/ 下所有 .md 的 Pandoc 引用 [@key] / [@key, 页码]，
// 对照 knowledge/references.bib，报告缺失的 key、未被引用的条目、没写页码的引用、
// [待核：…] 与 [需作者补充：…] 占位数量（以及是否登记到 plan/to-verify.md）、每章字数、book.yaml 章节与文件是否对得上。
// 结果以 JSON 输出到 stdout。只查“key 在不在、登记了没有”，查不了“原文撑不撑得住”，后者必须人工回原文核对。
//
// 用法：node check_citations.mjs <书根目录> [章节文件…]
//   给了章节文件（如 manuscript/ch03.md）时只扫这几章，unusedEntries 不再统计。
// 只用 Node 内置模块和同目录的 citecore.mjs（引用解析核心，来自 AuthorBuddy，打包生成，勿手改）。
// 退出码：0 = 检查完成（不论是否通过，看 JSON 的 pass 字段）；2 = 无法运行。

import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { parseBibliography, parseCitationOccurrences, maskNonProse } from './citecore.mjs';

const root = process.argv[2] || '.';
const only = process.argv.slice(3).map((f) => f.replace(/\\/g, '/').replace(/^\.\//, ''));

function rel(p) {
  return relative(root, p).split(sep).join('/');
}

function readText(p) {
  return readFileSync(p, 'utf8').replace(/^﻿/, '');
}

function lineOf(text, offset) {
  let n = 1;
  for (let i = 0; i < offset && i < text.length; i++) if (text.charCodeAt(i) === 10) n++;
  return n;
}

function listMarkdown(dir) {
  const out = [];
  if (!existsSync(dir)) return out;
  for (const name of readdirSync(dir).sort()) {
    if (name.startsWith('.')) continue;
    const p = join(dir, name);
    const st = statSync(p);
    if (st.isDirectory()) out.push(...listMarkdown(p));
    else if (name.toLowerCase().endsWith('.md')) out.push(p);
  }
  return out;
}

// ---------- 解析 book.yaml 中的章节（只做轻量读取，不依赖 YAML 库） ----------
function parseBookChapters(text) {
  const chapters = [];
  const lines = text.split(/\r?\n/);
  let inChapters = false;
  let cur = null;
  for (const line of lines) {
    if (/^chapters\s*:/.test(line)) {
      inChapters = true;
      continue;
    }
    if (inChapters && /^[A-Za-z_]/.test(line)) {
      inChapters = false;
    }
    if (!inChapters) continue;
    const idm = line.match(/^\s*-\s*id\s*:\s*["']?([^"'#\s]+)["']?/);
    if (idm) {
      cur = { id: idm[1], file: null, status: null };
      chapters.push(cur);
      continue;
    }
    if (!cur) continue;
    const fm = line.match(/^\s+file\s*:\s*["']?([^"'#]+?)["']?\s*(#.*)?$/);
    if (fm) cur.file = fm[1].trim();
    const sm = line.match(/^\s+status\s*:\s*["']?([A-Za-z_]+)/);
    if (sm && cur.status === null) cur.status = sm[1];
  }
  return chapters;
}

// ---------- 主流程 ----------
function main() {
  if (!existsSync(root) || !statSync(root).isDirectory()) {
    process.stdout.write(JSON.stringify({ ok: false, error: `书根目录不存在：${root}` }, null, 2) + '\n');
    process.exit(2);
  }

  const bibPath = join(root, 'knowledge', 'references.bib');
  const bibExists = existsSync(bibPath);
  const bib = parseBibliography(bibExists ? readText(bibPath) : '');
  const bibKeys = new Map();
  for (const e of bib.entries) if (!bibKeys.has(e.key)) bibKeys.set(e.key, e);
  // 与旧版字段一致：每个重复 key 的每一处重复都记一对行号（第一处, 这一处）
  const duplicateBibKeys = [];
  for (const d of bib.duplicateKeys) for (const l of d.lines.slice(1)) duplicateBibKeys.push({ key: d.key, lines: [d.lines[0], l] });
  const lowerKeys = new Map([...bibKeys.keys()].map((k) => [k.toLowerCase(), k]));

  const toVerifyPath = join(root, 'plan', 'to-verify.md');
  const toVerifyText = existsSync(toVerifyPath) ? readText(toVerifyPath) : null;

  const manuscriptDir = join(root, 'manuscript');
  const allFiles = listMarkdown(manuscriptDir);
  const files = only.length ? allFiles.filter((p) => only.some((o) => rel(p) === o || rel(p).endsWith(o))) : allFiles;

  const allCitations = [];
  const toVerify = [];
  const authorInput = [];
  const perFile = [];
  // 正文里只写了「某法第 N 条」、周围没有引用 key 也没有待核标记的地方：交稿前应改成 [@法规key, 第 N 条]
  const statuteMentions = [];
  // 图片：引用了但文件不存在的，没有题注的
  const missingImages = [];
  const uncaptionedImages = [];

  for (const p of files) {
    const raw = readText(p);
    const text = maskNonProse(raw);
    const file = rel(p);
    const parsed = parseCitationOccurrences(raw);
    let cCount = 0;

    // 1) 引用：方括号引用 [@a, 第 3 页; 转引自 @b, 第 5 页] 的每一项，以及正文内引用 @key
    for (const c of parsed.citations) {
      for (const it of c.items) {
        allCitations.push({
          key: it.key,
          file,
          line: lineOf(raw, it.start),
          locator: it.locator,
          locatorKind: it.loc ? it.loc.kind : null,
          via: it.via,
          kind: c.kind,
        });
        cCount++;
      }
    }

    // 2) 图片 ![题注](相对章节文件的路径)
    for (const im of text.matchAll(/!\[([^\]\n]*)\]\(([^)\s]+)/g)) {
      const src = im[2];
      if (/^[a-z][a-z0-9+.-]*:/i.test(src)) continue;
      const item = { file, line: lineOf(raw, im.index), src, caption: im[1].trim() };
      if (!existsSync(join(p, '..', src))) missingImages.push(item);
      else if (!item.caption) uncaptionedImages.push(item);
    }

    // 3) 占位
    let tv = 0;
    let ai = 0;
    for (const ph of parsed.placeholders) {
      const item = { file, line: ph.line, text: ph.text };
      if (ph.kind === 'to-verify') {
        let registered = null;
        if (toVerifyText !== null) {
          const probe = item.text.slice(0, 12);
          registered = probe.length > 0 && toVerifyText.includes(probe);
        }
        item.registered = registered;
        toVerify.push(item);
        tv++;
      } else {
        authorInput.push(item);
        ai++;
      }
    }

    // 字数：去掉标记后的非空白字符
    const plain = text
      .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
      .replace(/\[\^[^\]]+\]/g, '')
      .replace(/[#>*_|`\-\[\]()]/g, '')
      .replace(/\s+/g, '');
    const cjk = (plain.match(/[㐀-鿿豈-﫿]/g) || []).length;
    // 和应用界面（目录、编辑器、创作记录）同一口径的字数，见 src/shared/wordcount.ts
    // 要从原文算：text 已经把代码、网址等换成了空白，界面上这些是算字数的
    const fm = raw.match(/^---\n[\s\S]*?\n---\n?/);
    let visible = 0;
    for (const ch of (fm ? raw.slice(fm[0].length) : raw).replace(/<!--[\s\S]*?-->/g, '')) if (!/[\s#*>_`|~]/.test(ch)) visible += ch.length;

    // 按行判断：整行既没有任何引用 key、也没有待核标记，才提示补引用
    const lines = text.split('\n');
    lines.forEach((lineText, idx) => {
      for (const m of lineText.matchAll(/(?:《)?([\u4e00-\u9fa5]{2,20}?(?:法|条例|规定|办法|解释))(?:》)?\s*第([\u4e00-\u9fa5\d]{1,6})条/g)) {
        if (/@[\w:.-]+/.test(lineText) || /\[待核[:：]/.test(lineText)) continue;
        statuteMentions.push({ file, line: idx + 1, name: m[1], article: m[2], context: lineText.trim().slice(0, 120) });
      }
    });

    perFile.push({ file, chars: plain.length, cjkChars: cjk, visibleChars: visible, citations: cCount, missing: 0, toVerify: tv, authorInput: ai });
  }

  // 汇总
  const missingMap = new Map();
  const usedKeys = new Set();
  const withoutLocator = [];
  for (const c of allCitations) {
    usedKeys.add(c.key);
    if (!bibKeys.has(c.key)) {
      if (!missingMap.has(c.key)) {
        const hint = lowerKeys.get(c.key.toLowerCase());
        missingMap.set(c.key, { key: c.key, caseMismatchWith: hint || null, occurrences: [] });
      }
      missingMap.get(c.key).occurrences.push({ file: c.file, line: c.line, locator: c.locator });
      const pf = perFile.find((x) => x.file === c.file);
      if (pf) pf.missing++;
    } else if (!c.locator) {
      withoutLocator.push({ key: c.key, file: c.file, line: c.line, kind: c.kind });
    }
  }
  const missingKeys = [...missingMap.values()];
  const isStatute = (e) => String(e.fields.type || '').toLowerCase() === 'statute';
  const unusedEntries = only.length ? null : [...bibKeys.values()]
    .filter((e) => !usedKeys.has(e.key))
    .map((e) => ({ key: e.key, type: e.type, statute: isStatute(e), title: e.fields.title || '', year: e.fields.year || e.fields.date || '' }));

  // 法规与学术文献分开统计：交稿时法规单列一节
  const citedStatutes = [...usedKeys]
    .map((k) => bibKeys.get(k))
    .filter((e) => e && isStatute(e))
    .map((e) => ({ key: e.key, title: e.fields.title || '', year: e.fields.year || '' }));
  const citedWorks = [...usedKeys].filter((k) => {
    const e = bibKeys.get(k);
    return e && !isStatute(e);
  });


  // book.yaml 章节与文件对照
  const bookPath = join(root, 'book.yaml');
  let book = { found: false };
  if (existsSync(bookPath)) {
    const chapters = parseBookChapters(readText(bookPath));
    const listed = new Set(chapters.map((c) => c.file).filter(Boolean));
    book = {
      found: true,
      chapters: chapters.map((c) => ({ ...c, exists: c.file ? existsSync(join(root, c.file)) : false })),
      filesNotInBook: allFiles.map(rel).filter((f) => !listed.has(f)),
    };
  }

  // 清单文件不存在时，所有待核都算未登记
  const unregistered = toVerify.filter((x) => x.registered !== true).length;
  const pass = bibExists && missingKeys.length === 0 && duplicateBibKeys.length === 0;

  const summaryParts = [];
  summaryParts.push(`扫描 ${files.length} 个书稿文件，引用 ${allCitations.length} 处（${usedKeys.size} 个不同文献）`);
  if (!bibExists) summaryParts.push('未找到参考文献表 knowledge/references.bib');
  else summaryParts.push(`参考文献表 ${bibKeys.size} 条`);
  summaryParts.push(missingKeys.length ? `缺失 ${missingKeys.length} 个引用 key` : '所有引用 key 都在参考文献表中');
  if (duplicateBibKeys.length) summaryParts.push(`参考文献表有 ${duplicateBibKeys.length} 个重复 key`);
  if (withoutLocator.length) summaryParts.push(`${withoutLocator.length} 处引用未写页码`);
  summaryParts.push(`待核 ${toVerify.length} 处` + (toVerifyText === null ? '（plan/to-verify.md 不存在）' : unregistered ? `（其中 ${unregistered} 处疑似未登记到 plan/to-verify.md）` : ''));
  summaryParts.push(`需作者补充 ${authorInput.length} 处`);
  if (missingImages.length) summaryParts.push(`${missingImages.length} 张图找不到文件`);
  if (uncaptionedImages.length) summaryParts.push(`${uncaptionedImages.length} 张图没有题注`);

  const report = {
    ok: true,
    pass,
    root,
    summary: summaryParts.join('；') + '。',
    bib: {
      path: 'knowledge/references.bib',
      exists: bibExists,
      entries: bibKeys.size,
      duplicateKeys: duplicateBibKeys,
      // 解析时发现的问题（花括号没闭合、字段写了两次等），行号从 1 开始
      diagnostics: bib.diagnostics,
    },
    citations: {
      total: allCitations.length,
      uniqueKeys: usedKeys.size,
      withoutLocator: withoutLocator.length,
    },
    missingKeys,
    images: { missing: missingImages, uncaptioned: uncaptionedImages },
    unusedEntries,
    statutes: { cited: citedStatutes, mentionsWithoutKey: statuteMentions },
    citedWorks,
    withoutLocator,
    placeholders: {
      toVerify: { count: toVerify.length, unregistered, toVerifyFileExists: toVerifyText !== null, items: toVerify },
      authorInput: { count: authorInput.length, items: authorInput },
    },
    files: perFile,
    book,
  };
  process.stdout.write(JSON.stringify(report, null, 2) + '\n');
}

try {
  main();
} catch (err) {
  process.stdout.write(JSON.stringify({ ok: false, error: String(err && err.stack ? err.stack : err) }, null, 2) + '\n');
  process.exit(2);
}
