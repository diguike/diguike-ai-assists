#!/usr/bin/env node
// 文风机检：扫描书稿正文段落，标出套话、可能冗长的说法、固定句式、重字重标点、长句。
// 只是提示，不判对错；每一处都要回到原句人工判断。结果以 JSON 输出到 stdout。
//
// 用法：node check_style.mjs <书稿.md|.txt> [更多文件…] [--max 200]
// 只用 Node 内置模块和同目录的 stylecore.mjs（规则引擎，来自 AuthorBuddy，内含 MIT 许可的 js-yaml）。
import { readFileSync } from 'node:fs';
import { basename } from 'node:path';
import { checkText, markdownParagraphs, parseStyleRules, KIND_LABEL } from './stylecore.mjs';

const args = process.argv.slice(2);
let max = 200;
const at = args.indexOf('--max');
if (at >= 0) {
  max = Number(args[at + 1]) || max;
  args.splice(at, 2);
}
if (!args.length) {
  console.error('用法：node check_style.mjs <书稿.md|.txt> [更多文件…] [--max 200]');
  process.exit(2);
}

const { style } = parseStyleRules('');
const files = [];
const totals = {};
for (const f of args) {
  const hits = [];
  for (const para of markdownParagraphs(readFileSync(f, 'utf8'))) {
    for (const h of checkText(para.text, style)) {
      const kind = KIND_LABEL[h.kind];
      totals[kind] = (totals[kind] ?? 0) + 1;
      hits.push({ line: para.line, kind, rule: h.rule, text: para.text.slice(h.from, h.to).slice(0, 60), message: h.message });
    }
  }
  files.push({ file: basename(f), count: hits.length, shown: Math.min(hits.length, max), hits: hits.slice(0, max) });
}
console.log(JSON.stringify({ totals, files }, null, 2));
