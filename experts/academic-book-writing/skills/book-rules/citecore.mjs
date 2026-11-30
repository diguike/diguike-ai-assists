// 自动生成，请勿手改：源码在 src/shared/citations/，改完运行 npm run build:citecore 重新生成。

// src/shared/citations/bib.ts
function lineIndex(text) {
  const starts = [0];
  for (let i = 0; i < text.length; i++) if (text.charCodeAt(i) === 10) starts.push(i + 1);
  return (offset) => {
    let lo = 0;
    let hi = starts.length - 1;
    while (lo < hi) {
      const mid = lo + hi + 1 >> 1;
      if (starts[mid] <= offset) lo = mid;
      else hi = mid - 1;
    }
    return lo + 1;
  };
}
var ACCENTS = {
  '"': { a: "ä", o: "ö", u: "ü", A: "Ä", O: "Ö", U: "Ü", e: "ë", i: "ï" },
  "'": { a: "á", e: "é", i: "í", o: "ó", u: "ú", A: "Á", E: "É", O: "Ó", c: "ć", n: "ń", s: "ś", z: "ź" },
  "`": { a: "à", e: "è", i: "ì", o: "ò", u: "ù", A: "À", E: "È" },
  "^": { a: "â", e: "ê", i: "î", o: "ô", u: "û" },
  "~": { n: "ñ", a: "ã", o: "õ", N: "Ñ" },
  c: { c: "ç", C: "Ç" },
  v: { s: "š", c: "č", z: "ž", r: "ř", S: "Š", C: "Č", Z: "Ž" }
};
function cleanValue(raw) {
  return raw.replace(/\{?\\([`'"^~cv])\s*\{?([A-Za-z])\}?\}?/g, (m, acc, ch) => ACCENTS[acc]?.[ch] ?? m).replace(/\\([&%$#_{}])/g, "$1").replace(/\\ss\b/g, "ß").replace(/~/g, " ").replace(/[{}]/g, "").replace(/\s+/g, " ").trim();
}
function readValue(text, i, macros) {
  let out = "";
  let j = i;
  for (; ; ) {
    while (j < text.length && /\s/.test(text[j])) j++;
    const c = text[j];
    if (c === "{") {
      let depth = 1;
      const s = ++j;
      while (j < text.length && depth > 0) {
        if (text[j] === "\\") j++;
        else if (text[j] === "{") depth++;
        else if (text[j] === "}") depth--;
        j++;
      }
      if (depth > 0) return { raw: out + text.slice(s), end: text.length, error: "花括号没有闭合" };
      out += text.slice(s, j - 1);
    } else if (c === '"') {
      let depth = 0;
      const s = ++j;
      while (j < text.length && !(text[j] === '"' && depth === 0)) {
        if (text[j] === "\\") j++;
        else if (text[j] === "{") depth++;
        else if (text[j] === "}") depth--;
        j++;
      }
      if (j >= text.length) return { raw: out + text.slice(s), end: text.length, error: "引号没有闭合" };
      out += text.slice(s, j);
      j++;
    } else {
      const m = text.slice(j).match(/^[^\s,#}")]+/);
      if (!m) return { raw: out, end: j, error: "字段没有值" };
      const word = m[0];
      out += /^\d+$/.test(word) ? word : macros.get(word.toLowerCase()) ?? word;
      j += word.length;
    }
    let k = j;
    while (k < text.length && /\s/.test(text[k])) k++;
    if (text[k] === "#") {
      j = k + 1;
      continue;
    }
    return { raw: out, end: j };
  }
}
function splitTopLevel(value, sep) {
  const parts = [];
  let depth = 0;
  let cur = "";
  let i = 0;
  while (i < value.length) {
    const c = value[i];
    if (c === "{") depth++;
    else if (c === "}") depth--;
    if (depth === 0) {
      const m = value.slice(i).match(sep);
      if (m && m.index === 0) {
        parts.push(cur);
        cur = "";
        i += m[0].length;
        continue;
      }
    }
    cur += c;
    i++;
  }
  parts.push(cur);
  return parts.map((p) => p.trim()).filter(Boolean);
}
var CJK = /[\u3400-\u9FFF\uF900-\uFAFF]/;
var COMPOUND_SURNAMES = [
  "欧阳",
  "司马",
  "上官",
  "诸葛",
  "东方",
  "皇甫",
  "尉迟",
  "公孙",
  "慕容",
  "长孙",
  "宇文",
  "司徒",
  "夏侯",
  "轩辕",
  "令狐",
  "钟离",
  "端木",
  "独孤",
  "南宫",
  "西门"
];
var ORG_HINT = /(委员会|常务委员会|人民代表大会|国务院|政府|办公厅|办公室|部|局|院|署|会|中心|研究所|研究院|大学|学院|学会|协会|组织|公司|集团|出版社|编辑部|编委会|课题组|小组)$/;
var PARTICLES = /* @__PURE__ */ new Set(["von", "van", "der", "den", "de", "del", "della", "di", "da", "du", "la", "le", "dos", "das", "ter", "ten", "zu", "al", "el", "bin", "ibn"]);
function parseName(input) {
  const trimmed = input.trim();
  if (/^\{[^{}]*\}$/.test(trimmed) || /^\{.*\}$/.test(trimmed) && balanced(trimmed.slice(1, -1))) {
    const lit2 = cleanValue(trimmed);
    return { kind: "org", literal: lit2, family: lit2, given: "" };
  }
  const lit = cleanValue(trimmed);
  if (CJK.test(lit) && !/[A-Za-z]{2,}/.test(lit)) {
    const bare = lit.replace(/\s+/g, "");
    if (/[·・•]/.test(bare)) {
      const segs = bare.split(/[·・•]/);
      return { kind: "cjk", literal: bare, family: segs[segs.length - 1], given: segs.slice(0, -1).join("·") };
    }
    if (bare.length > 4 || bare.length >= 3 && ORG_HINT.test(bare)) return { kind: "org", literal: bare, family: bare, given: "" };
    const fl = COMPOUND_SURNAMES.find((s) => bare.startsWith(s) && bare.length > s.length)?.length ?? 1;
    return { kind: "cjk", literal: bare, family: bare.slice(0, fl), given: bare.slice(fl) };
  }
  const commaParts = splitTopLevel(trimmed, /^,/).map(cleanValue);
  if (commaParts.length >= 2) {
    const family = commaParts[0];
    const suffix = commaParts.length >= 3 ? commaParts[1] : void 0;
    const given = commaParts[commaParts.length - 1];
    return { kind: "western", literal: lit, family, given, suffix };
  }
  const words = splitTopLevel(trimmed, /^\s+/).map(cleanValue).filter(Boolean);
  if (words.length === 1) return { kind: "western", literal: lit, family: words[0], given: "" };
  const tailInitials = words.slice(1).every((w) => /^[A-Z]{1,2}\.?$|^[A-Z]\.?-[A-Z]\.?$/.test(w));
  if (tailInitials) return { kind: "western", literal: lit, family: words[0], given: words.slice(1).join(" ") };
  let cut = words.length - 1;
  for (let i = 1; i < words.length - 1; i++) {
    if (PARTICLES.has(words[i]) || /^[a-z]/.test(words[i])) {
      cut = i;
      break;
    }
  }
  return { kind: "western", literal: lit, family: words.slice(cut).join(" "), given: words.slice(0, cut).join(" ") };
}
function balanced(s) {
  let d = 0;
  for (const c of s) {
    if (c === "{") d++;
    else if (c === "}") {
      d--;
      if (d < 0) return false;
    }
  }
  return d === 0;
}
function parseNames(raw) {
  if (!raw || !raw.trim()) return { names: [], etAl: false };
  let parts = splitTopLevel(raw, /^\s+and\s+/i);
  if (parts.length === 1 && CJK.test(raw) && !/[A-Za-z]{2,}/.test(raw) && !/^\s*\{/.test(raw)) {
    parts = splitTopLevel(raw, /^\s*[，,、;；]\s*/);
  }
  let etAl = false;
  const names = [];
  for (const p of parts) {
    if (/^others$/i.test(p) || /^等$/.test(p)) etAl = true;
    else names.push(parseName(p));
  }
  return { names, etAl };
}
function parseBibliography(text) {
  const src = text.replace(/^﻿/, "");
  const lineAt = lineIndex(src);
  const entries = [];
  const diagnostics = [];
  const macros = /* @__PURE__ */ new Map();
  const seen = /* @__PURE__ */ new Map();
  const re = /@([A-Za-z]+)\s*([{(])/g;
  let m;
  while (m = re.exec(src)) {
    const lineStart = src.lastIndexOf("\n", m.index) + 1;
    if (/(^|[^\\])%/.test(src.slice(lineStart, m.index))) continue;
    const type = m[1].toLowerCase();
    const open = m[2];
    const close = open === "{" ? "}" : ")";
    let depth = 1;
    let i = re.lastIndex;
    const start = i;
    let inQuote = false;
    while (i < src.length && depth > 0) {
      const c = src[i];
      if (c === "\\") {
        i += 2;
        continue;
      }
      if (c === '"' && open === "{" && depth === 1) inQuote = !inQuote;
      else if (!inQuote && (c === "{" || open === "(" && c === "(")) depth++;
      else if (!inQuote && (c === "}" || open === "(" && c === ")")) depth--;
      if (depth > 0 && c === "\n" && /^@[A-Za-z]+\s*[{(]/.test(src.slice(i + 1, i + 40)) && depth === 1 && !inQuote) {
        diagnostics.push({ line: lineAt(m.index), message: `@${type} 条目缺少结尾的 ${close}` });
        break;
      }
      i++;
    }
    const closed = depth === 0;
    if (!closed && i >= src.length) diagnostics.push({ line: lineAt(m.index), message: `@${type} 条目缺少结尾的 ${close}` });
    const body = src.slice(start, closed ? i - 1 : i);
    re.lastIndex = i;
    if (type === "comment" || type === "preamble") continue;
    if (type === "string") {
      const sm = body.match(/^\s*([A-Za-z][\w-]*)\s*=\s*/);
      if (sm) macros.set(sm[1].toLowerCase(), readValue(body, sm[0].length, macros).raw);
      continue;
    }
    const comma = body.indexOf(",");
    const key = (comma >= 0 ? body.slice(0, comma) : body).trim();
    if (!key || /\s|=/.test(key)) {
      diagnostics.push({ line: lineAt(m.index), message: `@${type} 条目没有写引用名（key）` });
      continue;
    }
    const fields = {};
    const rawFields = {};
    const fieldsText = comma >= 0 ? body.slice(comma + 1) : "";
    const fieldsOffset = start + (comma >= 0 ? comma + 1 : body.length);
    let j = 0;
    while (j < fieldsText.length) {
      while (j < fieldsText.length && /[\s,]/.test(fieldsText[j])) j++;
      if (j >= fieldsText.length) break;
      const fm = fieldsText.slice(j).match(/^([A-Za-z][\w:+.-]*)\s*=\s*/);
      if (!fm) {
        const next = fieldsText.indexOf(",", j);
        diagnostics.push({ line: lineAt(fieldsOffset + j), message: `条目 ${key} 里有无法识别的内容`, key });
        j = next < 0 ? fieldsText.length : next + 1;
        continue;
      }
      const name = fm[1].toLowerCase();
      const v = readValue(fieldsText, j + fm[0].length, macros);
      if (v.error) diagnostics.push({ line: lineAt(fieldsOffset + j), message: `条目 ${key} 的 ${name} 字段${v.error}`, key });
      if (name in rawFields) diagnostics.push({ line: lineAt(fieldsOffset + j), message: `条目 ${key} 的 ${name} 字段写了两次，以后一处为准`, key });
      rawFields[name] = v.raw;
      fields[name] = cleanValue(v.raw);
      j = v.end;
    }
    const line = lineAt(m.index);
    const au = parseNames(rawFields.author);
    const entry = {
      key,
      type,
      fields,
      rawFields,
      line,
      endLine: lineAt(Math.max(start, i - 1)),
      authors: au.names,
      editors: parseNames(rawFields.editor).names,
      translators: parseNames(rawFields.translator).names,
      authorsEtAl: au.etAl
    };
    entries.push(entry);
    const lines = seen.get(key) ?? [];
    lines.push(line);
    seen.set(key, lines);
  }
  const duplicateKeys = [...seen.entries()].filter(([, ls]) => ls.length > 1).map(([key, lines]) => ({ key, lines }));
  return { entries, duplicateKeys, diagnostics };
}
function bibMap(bib) {
  const out = /* @__PURE__ */ new Map();
  for (const e of bib.entries) if (!out.has(e.key)) out.set(e.key, e);
  return out;
}
function isStatute(e) {
  return !!e && (e.fields.type ?? "").toLowerCase() === "statute";
}

// src/shared/citations/locator.ts
var CN_DIGIT = { 零: 0, "〇": 0, 一: 1, 二: 2, 两: 2, 三: 3, 四: 4, 五: 5, 六: 6, 七: 7, 八: 8, 九: 9 };
var CN_UNIT = { 十: 10, 百: 100, 千: 1e3 };
function chineseToNumber(s) {
  const t = s.trim();
  if (/^\d+$/.test(t)) return Number(t);
  if (!t || !/^[零〇一二两三四五六七八九十百千]+$/.test(t)) return NaN;
  let total = 0;
  let digit = -1;
  for (const c of t) {
    if (c in CN_DIGIT) digit = CN_DIGIT[c];
    else {
      const unit = CN_UNIT[c];
      total += (digit < 0 ? 1 : digit) * unit;
      digit = -1;
    }
  }
  if (digit > 0) total += digit;
  return total;
}
var ROMAN = { i: 1, v: 5, x: 10, l: 50, c: 100, d: 500, m: 1e3 };
function romanToNumber(s) {
  const t = s.toLowerCase();
  if (!/^[ivxlcdm]+$/.test(t)) return NaN;
  let n = 0;
  for (let i = 0; i < t.length; i++) {
    const v = ROMAN[t[i]];
    const next = ROMAN[t[i + 1]] ?? 0;
    n += v < next ? -v : v;
  }
  return n;
}
var DASH = String.raw`\s*(?:-{1,2}|[–—～~]|—{1,2}|至|到)\s*`;
var SEP = String.raw`\s*(?:[,，、;；]|和|及)\s*`;
var NUM_OR_ROMAN = String.raw`(?:\d+|[ivxlcdm]+|[IVXLCDM]+)`;
function pageNumber(label) {
  if (/^\d+$/.test(label)) return { n: Number(label), roman: false };
  return { n: romanToNumber(label), roman: true };
}
function parsePageList(list) {
  const parts = list.split(new RegExp(SEP)).map((x) => x.trim()).filter(Boolean);
  const out = [];
  for (const part of parts) {
    const m = part.match(new RegExp(String.raw`^(?:第\s*)?(${NUM_OR_ROMAN})(?:\s*页)?(?:${DASH}(?:第\s*)?(${NUM_OR_ROMAN})(?:\s*页)?)?$`));
    if (!m) return null;
    const a = pageNumber(m[1]);
    const b = m[2] ? pageNumber(m[2]) : a;
    if (Number.isNaN(a.n) || Number.isNaN(b.n) || a.roman !== b.roman) return null;
    let to = b.n;
    if (!a.roman && m[2] && to < a.n && m[2].length < m[1].length) to = Number(m[1].slice(0, m[1].length - m[2].length) + m[2]);
    if (to < a.n) return null;
    out.push({ from: a.n, to, fromLabel: m[1], toLabel: m[2] ?? m[1], roman: a.roman });
  }
  return out.length ? out : null;
}
var CN_NUM_CHARS = "零〇一二两三四五六七八九十百千";
var ART_NUM = String.raw`(?:\d+|[${CN_NUM_CHARS}]+)`;
function matchLocatorPrefix(text) {
  const t = text;
  let m = t.match(
    new RegExp(String.raw`^第\s*(${ART_NUM})\s*条(?:${DASH}第?\s*(${ART_NUM})\s*条|${DASH}(${ART_NUM})\s*条)?((?:\s*第\s*${ART_NUM}\s*[款项目])*)`)
  );
  if (!m) m = t.match(new RegExp(String.raw`^第\s*(${ART_NUM})${DASH}(${ART_NUM})\s*条()()`));
  if (m) {
    const from = chineseToNumber(m[1]);
    const toRaw2 = m[2] || m[3];
    const to = toRaw2 ? chineseToNumber(toRaw2) : from;
    if (!Number.isNaN(from) && !Number.isNaN(to)) {
      const raw = m[0].trim();
      const sub = (m[4] ?? "").replace(/\s+/g, "") || void 0;
      return { locator: { kind: "article", raw, from, to, label: raw.replace(/\s+/g, ""), sub }, length: m[0].length };
    }
  }
  m = t.match(/^第[\s\dIVXLCDMivxlcdm、，,；\-–—～~至到和及第页]*页/);
  if (m) {
    const ranges = parsePageList(m[0].replace(/^第\s*/, "").replace(/\s*页$/, ""));
    if (ranges) return { locator: { kind: "page", raw: m[0].trim(), ranges }, length: m[0].length };
  }
  m = t.match(new RegExp(String.raw`^(?:pp?\.?|pages?|页)\s*(${NUM_OR_ROMAN}(?:(?:${DASH}|${SEP})${NUM_OR_ROMAN})*)`, "i"));
  if (m) {
    const ranges = parsePageList(m[1]);
    if (ranges) return { locator: { kind: "page", raw: m[0].trim(), ranges }, length: m[0].length };
  }
  m = t.match(new RegExp(String.raw`^(?:第\s*${ART_NUM}\s*[节章编部分卷]|§+\s*[\d.]+|(?:sec|sect|chap|ch)\.?\s*[\dIVXivx.]+)`, "i"));
  if (m) return { locator: { kind: "section", raw: m[0].trim(), label: m[0].replace(/\s+/g, "") }, length: m[0].length };
  m = t.match(new RegExp(String.raw`^(?:第\s*${ART_NUM}\s*段|(?:para|paras|par)\.?\s*\d+(?:${DASH}\d+)?|¶\s*\d+)`, "i"));
  if (m) return { locator: { kind: "paragraph", raw: m[0].trim(), label: m[0].replace(/\s+/g, "") }, length: m[0].length };
  m = t.match(new RegExp(String.raw`^(\d+(?:(?:${DASH}|${SEP})\d+)*)(?![\d\p{L}])`, "u"));
  if (m) {
    const ranges = parsePageList(m[1]);
    if (ranges) return { locator: { kind: "page", raw: m[0].trim(), ranges }, length: m[0].length };
  }
  return null;
}
function parseLocator(text) {
  const raw = text.trim();
  if (!raw) return { kind: "unknown", raw };
  const hit = matchLocatorPrefix(raw);
  if (hit && !raw.slice(hit.length).trim()) return hit.locator;
  return { kind: "unknown", raw };
}
function pagesOf(loc) {
  if (loc.kind !== "page") return [];
  const out = [];
  for (const r of loc.ranges) {
    if (r.roman) continue;
    for (let p = r.from; p <= r.to && out.length < 200; p++) out.push(p);
  }
  return out;
}
function pageLabel(loc) {
  if (loc.kind !== "page") return loc.raw;
  return loc.ranges.map((r) => r.from === r.to ? r.fromLabel : `${r.fromLabel}-${r.toLabel}`).join(", ");
}

// src/shared/citations/occurrences.ts
function blank(s) {
  return s.replace(/[^\n]/g, " ");
}
function maskNonProse(text) {
  let t = text;
  const fm = t.match(/^---\r?\n[\s\S]*?\r?\n(---|\.\.\.)[ \t]*(\r?\n|$)/);
  if (fm) t = blank(fm[0]) + t.slice(fm[0].length);
  t = t.replace(/(^|\n)([ \t]*)(```+|~~~+)[^\n]*\n[\s\S]*?(?:\n[ \t]*\3[^\n]*(?=\n|$)|$)/g, (m) => blank(m));
  t = t.replace(/<!--[\s\S]*?(?:-->|$)/g, (m) => blank(m));
  t = t.replace(/(`+)[^`\n][\s\S]*?\1/g, (m) => m.includes("\n\n") ? m : blank(m));
  t = t.replace(/<(?:https?|ftp|mailto):[^>\s]*>/gi, (m) => blank(m));
  t = t.replace(/(https?|ftp):\/\/[^\s<>()（）\]]+|www\.[^\s<>()（）\]]+/gi, (m) => blank(m));
  return t;
}
var KEY_BODY = String.raw`[\p{L}\p{N}_](?:[\p{L}\p{N}_:.#$%&\-+?<>~/]*[\p{L}\p{N}_])?`;
var KEY_SRC = String.raw`(^|[^\p{L}\p{N}_.@])(-?)@(?:\{([^{}]+)\}|(${KEY_BODY}))`;
var PLACEHOLDER_RE = /\[(待核|需作者补充)\s*(?:[：:]\s*([^\]\n]*))?\]/g;
function parseItem(part, offset) {
  const re = new RegExp(KEY_SRC, "u");
  const km = re.exec(part);
  if (!km) return null;
  const key = km[3] || km[4];
  const keyStart = offset + km.index + km[1].length;
  const keyEnd = offset + km.index + km[0].length;
  const prefix = part.slice(0, km.index + km[1].length).trim();
  let after = part.slice(km.index + km[0].length);
  after = after.replace(/^\s*[,，]?\s*/, "");
  let locator = null;
  let loc = null;
  let suffix = "";
  if (after.trim()) {
    const hit = matchLocatorPrefix(after);
    if (hit) {
      loc = hit.locator;
      locator = after.slice(0, hit.length).trim();
      suffix = after.slice(hit.length).replace(/^\s*[,，]?\s*/, "").trim();
    } else {
      locator = after.trim();
      loc = { kind: "unknown", raw: locator };
    }
  }
  return {
    key,
    locator,
    loc,
    prefix,
    suffix,
    suppressAuthor: km[2] === "-",
    via: /转引自|转引|cited in|quoted in/i.test(prefix),
    start: keyStart,
    end: keyEnd
  };
}
function parseCitationOccurrences(markdown) {
  const raw = markdown.replace(/^﻿/, "");
  const text = maskNonProse(raw);
  const lineAt = lineIndex(text);
  const citations = [];
  const placeholders = [];
  const taken = [];
  for (const ph of text.matchAll(PLACEHOLDER_RE)) {
    const start = ph.index;
    placeholders.push({
      kind: ph[1] === "待核" ? "to-verify" : "author-input",
      start,
      end: start + ph[0].length,
      line: lineAt(start),
      text: (ph[2] || "").trim()
    });
    taken.push([start, start + ph[0].length]);
  }
  const isTaken = (i) => taken.some(([a, b]) => i >= a && i < b);
  const bracketRe = /\[([^[\]\n]*@[^[\]\n]*)\](?=([(\[])?)/g;
  const masked = text.split("");
  for (const b of text.matchAll(bracketRe)) {
    const start = b.index;
    const inner = b[1];
    if (b[2]) {
      for (let i = start; i < start + b[0].length; i++) masked[i] = " ";
      continue;
    }
    if (inner.startsWith("^") || isTaken(start)) continue;
    const items = [];
    let partOffset = start + 1;
    for (const part of inner.split(/[;；]/)) {
      const it = parseItem(part, partOffset);
      if (it) items.push(it);
      partOffset += part.length + 1;
    }
    if (!items.length) continue;
    const end = start + b[0].length;
    citations.push({ kind: "bracket", start, end, line: lineAt(start), text: raw.slice(start, end), items });
    for (let i = start; i < end; i++) masked[i] = " ";
  }
  const rest = masked.join("");
  const inRe = new RegExp(KEY_SRC, "gu");
  for (const k of rest.matchAll(inRe)) {
    const start = k.index + k[1].length;
    if (isTaken(start)) continue;
    let end = k.index + k[0].length;
    const key = k[3] || k[4];
    let locator = null;
    let loc = null;
    const lm = rest.slice(end).match(/^\s?\[([^[\]\n@]+)\]/);
    if (lm) {
      const hit = matchLocatorPrefix(lm[1].trim());
      if (hit) {
        locator = lm[1].trim();
        loc = hit.locator;
        end += lm[0].length;
      }
    }
    citations.push({
      kind: "in-text",
      start,
      end,
      line: lineAt(start),
      text: raw.slice(start, end),
      items: [{ key, locator, loc, prefix: "", suffix: "", suppressAuthor: k[2] === "-", via: false, start, end: k.index + k[0].length }]
    });
  }
  citations.sort((a, b) => a.start - b.start);
  return { citations, placeholders };
}
function citedKeys(parsed) {
  const out = [];
  const seen = /* @__PURE__ */ new Set();
  for (const p of parsed) for (const c of p.citations) for (const it of c.items) if (!seen.has(it.key)) {
    seen.add(it.key);
    out.push(it.key);
  }
  return out;
}

// src/shared/citations/normalize.ts
var RADICAL_SUPPLEMENT = {
  "⺠": "民",
  "⻛": "风",
  "⻓": "长",
  "⻔": "门",
  "⻚": "页",
  "⻢": "马",
  "⻜": "飞",
  "⻥": "鱼",
  "⻋": "车",
  "⻅": "见",
  "⻉": "贝",
  "⻩": "黄",
  "⻬": "齐",
  "⻆": "角",
  "⻰": "龙",
  "⻳": "龟",
  "⻄": "西",
  "⻘": "青",
  "⻝": "食",
  "⻤": "鬼",
  "⻨": "麦",
  "⻦": "鸟",
  "⻈": "讠",
  "⺁": "厂",
  "⺇": "几",
  "⺈": "⺈",
  "⺋": "㔾",
  "⺍": "⺍",
  "⺗": "心",
  "⺡": "氵",
  "⺢": "水",
  "⺣": "灬",
  "⺧": "牛",
  "⺩": "王",
  "⺪": "疋",
  "⺫": "罒",
  "⺬": "示",
  "⺮": "竹",
  "⺯": "糸",
  "⺶": "羊",
  "⺸": "羊",
  "⺻": "聿",
  "⺼": "肉",
  "⻊": "足",
  "⻌": "辶",
  "⻏": "阝",
  "⻖": "阝",
  "⻗": "雨",
  "⻙": "韦",
  "⻟": "饣",
  "⻣": "骨",
  "⻧": "卤",
  "⻪": "黾",
  "⻮": "齿"
};
function normalizeCjk(text) {
  return text.replace(/[\u2F00-\u2FDF\uF900-\uFAFF]/g, (c) => c.normalize("NFKC")).replace(/[\u2E80-\u2EFF]/g, (c) => RADICAL_SUPPLEMENT[c] ?? c);
}
var WIDE = /[\u2E80-\u9FFF\uF900-\uFAFF\uFF00-\uFFEF\u3000-\u303F\u2018-\u201F\u2026\uAC00-\uD7AF]/;
var LATIN = /[A-Za-zÀ-ɏ]/;
function mapChar(c) {
  const code = c.charCodeAt(0);
  if (code >= 12032 && code <= 12255) return c.normalize("NFKC");
  if (code >= 63744 && code <= 64255) return c.normalize("NFKC");
  if (code >= 11904 && code <= 12031) return RADICAL_SUPPLEMENT[c] ?? c;
  if (code >= 65281 && code <= 65374) return String.fromCharCode(code - 65248);
  if (code === 12288) return " ";
  if (/[“”„‟"「」『』‘’‚‛'〝〞]/.test(c)) return '"';
  if (/[‐‑‒–—―─]/.test(c)) return "-";
  if (/[·・•‧]/.test(c)) return "·";
  if (c === "、") return "、";
  return c;
}
function normalizeLayout(raw) {
  const out = [];
  const map = [];
  const n = raw.length;
  let lastWide = false;
  let i = 0;
  while (i < n) {
    const c = raw[i];
    if (/[\u200B-\u200D\uFEFF\u00AD]/.test(c)) {
      i++;
      continue;
    }
    if (/[-‐‑]/.test(c) && i > 0 && LATIN.test(raw[i - 1])) {
      let j = i + 1;
      while (j < n && /[ \t\r\n]/.test(raw[j])) j++;
      if (j < n && LATIN.test(raw[j]) && (j === i + 1 || /\n/.test(raw.slice(i + 1, j)))) {
        i = j;
        continue;
      }
    }
    if (/\s/.test(c)) {
      let j = i;
      while (j < n && /\s/.test(raw[j])) j++;
      if (out.length && j < n && !lastWide && !WIDE.test(raw[j])) {
        out.push(" ");
        map.push(i);
      }
      i = j;
      continue;
    }
    const m = mapChar(c);
    if (m === "-" && out[out.length - 1] === "-" && /[‐‑‒–—―─]/.test(c)) {
      i++;
      continue;
    }
    for (const ch of m) {
      out.push(ch);
      map.push(i);
    }
    lastWide = WIDE.test(c);
    i++;
  }
  return { text: out.join(""), map };
}
function trimPunct(s) {
  return s.replace(/^(?:[\s,;:!?，。；：！？、"']|[.\-](?!\d))+/, "").replace(/[\s,.;:!?，。；：！？、"'-]+$/, "");
}
function isCjkText(s) {
  const cjk = (s.match(/[\u3400-\u9FFF\uF900-\uFAFF]/g) ?? []).length;
  const latin = (s.match(/[A-Za-z]/g) ?? []).length;
  return cjk > 0 && cjk * 2 >= latin / 3;
}

// src/shared/citations/pages.ts
var MARK = /<!--\s*page\s+(\d+)\s*-->/gi;
function frontmatterEnd(text) {
  const m = text.match(/^---\r?\n[\s\S]*?\r?\n---[ \t]*(\r?\n|$)/);
  return m ? m[0].length : 0;
}
function frontmatterOffset(text) {
  const m = text.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!m) return null;
  const o = m[1].match(/^page_offset\s*:\s*(-?\d+)\s*$/m);
  return o ? Number(o[1]) : null;
}
function detectPrinted(text) {
  const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
  if (!lines.length) return void 0;
  const cands = [lines[0], lines[lines.length - 1]];
  for (const l of cands) {
    let m = l.match(/^[-–—·\s]*(\d{1,4})[-–—·\s]*$/) || l.match(/^第\s*(\d{1,4})\s*页$/);
    if (m) return Number(m[1]);
    m = l.match(/^(\d{1,4})\s{1,}\S.{0,30}$/) || l.match(/^.{1,30}\S\s{1,}(\d{1,4})$/);
    if (m && l.length <= 36) return Number(m[1]);
  }
  return void 0;
}
function splitSourcePages(text) {
  const body0 = frontmatterEnd(text);
  const marks = [...text.matchAll(MARK)].filter((m) => m.index >= body0);
  if (!marks.length) {
    return { hasMarks: false, pages: [{ n: 0, start: body0, end: text.length, text: text.slice(body0) }], offset: 0, offsetBasis: "assumed" };
  }
  const pages = marks.map((m, i) => {
    const start = m.index + m[0].length;
    const end = i + 1 < marks.length ? marks[i + 1].index : text.length;
    const t = text.slice(start, end);
    return { n: Number(m[1]), start, end, text: t, printed: detectPrinted(t) };
  });
  const fm = frontmatterOffset(text);
  if (fm !== null) return { hasMarks: true, pages, offset: fm, offsetBasis: "frontmatter" };
  const counts = /* @__PURE__ */ new Map();
  let detected = 0;
  for (const p of pages) {
    if (p.printed === void 0) continue;
    detected++;
    const d = p.n - p.printed;
    counts.set(d, (counts.get(d) ?? 0) + 1);
  }
  let best = null;
  for (const [d, c] of counts) if (!best || c > best[1]) best = [d, c];
  if (best && best[1] >= 3 && best[1] * 2 > detected) return { hasMarks: true, pages, offset: best[0], offsetBasis: "inferred" };
  return { hasMarks: true, pages, offset: 0, offsetBasis: "assumed" };
}
function pageByNumber(sp, n) {
  return sp.pages.find((p) => p.n === n);
}
function maxPage(sp) {
  return sp.pages.reduce((m, p) => Math.max(m, p.n), 0);
}

// src/shared/citations/quote.ts
var PAIRS = { "”": "“", "」": "「", "』": "『" };
var MAX_QUOTE = 1200;
function extractQuoteBefore(raw, citeStart) {
  let i = citeStart - 1;
  while (i >= 0 && /[ \t]/.test(raw[i])) i--;
  if (i >= 0 && /[，。；：,.;:]/.test(raw[i]) && i - 1 >= 0 && raw[i - 1] in PAIRS) i--;
  const close = raw[i];
  const open = PAIRS[close];
  if (!open) return { quote: null, skip: "none" };
  let depth = 1;
  let j = i - 1;
  const floor = Math.max(0, i - MAX_QUOTE);
  for (; j >= floor; j--) {
    const c = raw[j];
    if (c === "\n" && raw[j - 1] === "\n") return { quote: null, skip: "nested" };
    if (c === close) depth++;
    else if (c === open) {
      depth--;
      if (depth === 0) break;
    }
  }
  if (depth !== 0 || j < floor) return { quote: null, skip: "nested" };
  const text = raw.slice(j + 1, i);
  if (text.includes(open) || text.includes(close)) return { quote: null, skip: "nested" };
  for (const [c2, o2] of Object.entries(PAIRS)) {
    if (text.split(c2).length - 1 !== text.split(o2).length - 1) return { quote: null, skip: "nested" };
  }
  const core = trimPunct(normalizeLayout(text).text);
  const tooShort = isCjkText(core) ? core.replace(/[^\u3400-\u9FFF\uF900-\uFAFF\dA-Za-z]/g, "").length < 8 : core.split(/\s+/).filter(Boolean).length < 4;
  if (tooShort) return { quote: null, skip: "too-short" };
  return { quote: { text, start: j + 1, end: i } };
}
var ELLIPSIS = /……|…|⋯⋯|⋯|\.\s?\.\s?\.|\[\s*…\s*\]|\[\.\.\.\]/;
function blankPageNumbers(text) {
  const blankLine = (m) => m.replace(/[^\n]/g, " ");
  return text.replace(/^(\s*)[-–—·\s]*\d{1,4}[-–—·\s]*?(?=\n)/, (m) => blankLine(m)).replace(/(?<=\n)[ \t]*[-–—·]*[ \t]*\d{1,4}[ \t]*[-–—·]*[ \t]*\s*$/, (m) => blankLine(m));
}
function normPage(p) {
  return { n: p.n, raw: p.text, norm: normalizeLayout(blankPageNumbers(p.text)) };
}
function toRaw(np, from, to) {
  return { start: np.norm.map[from], end: np.norm.map[to - 1] + 1 };
}
function findExact(np, quote) {
  const i = np.raw.indexOf(quote);
  return i >= 0 ? [{ page: np.n, start: i, end: i + quote.length }] : null;
}
function findLayout(np, q) {
  if (!q) return null;
  const i = np.norm.text.indexOf(q);
  if (i < 0) return null;
  return [{ page: np.n, ...toRaw(np, i, i + q.length) }];
}
function findElided(np, fragments) {
  if (fragments.length < 2) return null;
  const spans = [];
  let from = 0;
  for (const f of fragments) {
    const i = np.norm.text.indexOf(f, from);
    if (i < 0) return null;
    spans.push({ page: np.n, ...toRaw(np, i, i + f.length) });
    from = i + f.length;
  }
  return spans;
}
function fragmentsOf(quote) {
  if (!ELLIPSIS.test(quote)) return null;
  const parts = quote.split(new RegExp(ELLIPSIS.source, "g")).map((p) => trimPunct(normalizeLayout(p).text));
  const kept = parts.filter((p) => p.length >= 2);
  if (kept.length !== parts.filter((p) => p.length > 0).length) return null;
  if (kept.join("").length < 6) return null;
  return kept;
}
function findIn(pages, quote, layoutQ, frags) {
  for (const p of pages) {
    const s = findExact(p, quote);
    if (s) return { via: "exact", spans: s };
  }
  for (const p of pages) {
    const s = findLayout(p, layoutQ);
    if (s) return { via: "layout", spans: s };
  }
  if (frags) {
    for (const p of pages) {
      const s = findElided(p, frags);
      if (s) return { via: "elided", spans: s };
    }
  }
  return null;
}
function findAcross(a, b, layoutQ, frags) {
  const joined = a.norm.text + b.norm.text;
  const cut = a.norm.text.length;
  const locate = (from, to) => {
    const out = [];
    if (from < cut) out.push({ page: a.n, ...toRaw(a, from, Math.min(to, cut)) });
    if (to > cut) out.push({ page: b.n, ...toRaw(b, Math.max(from, cut) - cut, to - cut) });
    return out;
  };
  if (layoutQ) {
    const i = joined.indexOf(layoutQ);
    if (i >= 0 && i < cut && i + layoutQ.length > cut) return locate(i, i + layoutQ.length);
  }
  if (frags) {
    let from = 0;
    const spans = [];
    for (const f of frags) {
      const i = joined.indexOf(f, from);
      if (i < 0) return null;
      spans.push(...locate(i, i + f.length));
      from = i + f.length;
    }
    if (spans.some((s) => s.page === a.n) && spans.some((s) => s.page === b.n)) return spans;
  }
  return null;
}
var NEGATIONS = ["不", "未", "非", "无", "没有", "否", "勿", "毋", "not", "no", "never", "without"];
function bigrams(s) {
  const m = /* @__PURE__ */ new Map();
  for (let i = 0; i < s.length - 1; i++) {
    const g = s.slice(i, i + 2);
    m.set(g, (m.get(g) ?? 0) + 1);
  }
  return m;
}
function dice(a, b, na, nb) {
  if (na + nb === 0) return 0;
  let inter = 0;
  for (const [g, c] of a) inter += Math.min(c, b.get(g) ?? 0);
  return 2 * inter / (na + nb);
}
function describeDifferences(quote, source) {
  const out = [];
  const nums = (s) => (s.match(/\d+(?:[.,]\d+)*|[零〇一二两三四五六七八九十百千万亿]+/g) ?? []).join("|");
  if (nums(quote) !== nums(source)) out.push("数字不同");
  const neg = (s) => NEGATIONS.map((w) => (s.match(new RegExp(/^[a-z]+$/.test(w) ? `\\b${w}\\b` : w, "gi")) ?? []).length).join(",");
  if (neg(quote) !== neg(source)) out.push("否定词不同");
  const unit = (s) => (s.match(/[%‰％万亿元美元公里千克吨年月日倍]/g) ?? []).join("");
  if (unit(quote) !== unit(source)) out.push("单位或量词不同");
  if (!out.length) out.push("字句不同");
  return out;
}
function nearest(pages, q) {
  if (!q || q.length < 4) return void 0;
  const qg = bigrams(q);
  const nq = Math.max(q.length - 1, 0);
  let best = null;
  for (const p of pages) {
    const t = p.norm.text;
    const L = q.length;
    const step = Math.max(1, Math.floor(L / 4));
    for (let i = 0; i + Math.min(L, t.length) <= t.length; i += step) {
      const w = t.slice(i, i + L);
      const score = dice(qg, bigrams(w), nq, Math.max(w.length - 1, 0));
      if (!best || score > best.score) best = { page: p, i, score };
      if (t.length < L) break;
    }
  }
  if (!best || best.score < 0.6) return void 0;
  const { start, end } = toRaw(best.page, best.i, Math.min(best.i + q.length, best.page.norm.text.length));
  const text = best.page.raw.slice(start, end);
  return { page: best.page.n, text, differences: describeDifferences(q, normalizeLayout(text).text) };
}
function matchQuote(quote, pages, targets) {
  const all = pages.map(normPage);
  const byN = new Map(all.map((p) => [p.n, p]));
  const layoutQ = trimPunct(normalizeLayout(quote).text);
  const frags = fragmentsOf(quote);
  const tset = [...new Set(targets)].filter((n) => byN.has(n)).sort((a, b) => a - b);
  const tp = tset.map((n) => byN.get(n));
  if (tp.length) {
    const hit = findIn(tp, quote, frags ? "" : layoutQ, frags);
    if (hit) return { level: hit.via, spans: hit.spans };
    for (const p of tp) {
      const next = byN.get(p.n + 1);
      if (next) {
        const s = findAcross(p, next, frags ? "" : layoutQ, frags);
        if (s) return { level: "cross-page", via: frags ? "elided" : "layout", spans: s };
      }
    }
    const adj = [...new Set(tset.flatMap((n) => [n - 1, n + 1]))].filter((n) => !tset.includes(n) && byN.has(n)).map((n) => byN.get(n));
    const ah = findIn(adj, quote, frags ? "" : layoutQ, frags);
    if (ah) return { level: "adjacent-page", via: ah.via, spans: ah.spans };
    const prev = byN.get(tset[0] - 1);
    if (prev) {
      const s = findAcross(prev, tp[0], frags ? "" : layoutQ, frags);
      if (s) return { level: "adjacent-page", via: frags ? "elided" : "layout", spans: s };
    }
  }
  const others = all.filter((p) => !tset.includes(p.n));
  const oh = findIn(others, quote, frags ? "" : layoutQ, frags);
  if (oh) return { level: "other-page", via: oh.via, spans: oh.spans };
  return { level: "not-found", spans: [], near: nearest(tp.length ? tp : all, layoutQ) };
}

// src/shared/citations/gbt7714.ts
var DEFAULT_CITATION_STYLE = "gb-t-7714-2025-numeric";
function normalizeStyle(s) {
  if (s === "gb-t-7714-2015-numeric") return "gb-t-7714-2015-numeric";
  if (s === "footnote") return "footnote";
  return "gb-t-7714-2025-numeric";
}
var isFootnoteStyle = (s) => s === "footnote";
var CJK2 = /[\u3400-\u9FFF\uF900-\uFAFF]/;
function detectLang(e) {
  const l = (e.fields.langid ?? e.fields.language ?? "").toLowerCase();
  if (/^(zh|chinese|cn|中文)/.test(l)) return "zh";
  if (/^(en|english|eng|de|german|fr|french|ja|japanese)/.test(l)) return l.startsWith("ja") ? "zh" : "en";
  return CJK2.test(e.fields.title ?? "") || CJK2.test(e.fields.author ?? "") ? "zh" : "en";
}
function normalizeDoi(raw, keepCase = false) {
  if (!raw) return void 0;
  const d = raw.trim().replace(/^(?:https?:\/\/)?(?:dx\.)?doi\.org\//i, "").replace(/^doi\s*[:：]\s*/i, "").replace(/[\s.,;。，；]+$/, "").trim();
  if (!/^10\.\d{4,9}\/\S+$/.test(d)) return void 0;
  return keepCase ? d : d.toLowerCase();
}
function isPreprint(e) {
  const f = e.fields;
  if (e.type === "preprint") return true;
  if ((f.type ?? "").toLowerCase() === "preprint" || (f.pubstate ?? "").toLowerCase() === "preprint") return true;
  if (/^(misc|online|unpublished|article)$/.test(e.type) && (f.eprint || f.archiveprefix || f.eprinttype)) return true;
  return /arxiv|chinaxiv|ssrn|biorxiv|medrxiv|preprint|预印本/i.test(`${f.howpublished ?? ""} ${f.journal ?? ""} ${f.publisher ?? ""}`);
}
function gbTypeOf(e) {
  if (isStatute(e)) return "statute";
  const f = e.fields;
  const explicit = (f.gbtype ?? "").toUpperCase();
  if (/^(M|C|N|J|D|R|S|P|EB|DS|PP|CP|DB|A|G|Z)$/.test(explicit)) return explicit;
  if (isPreprint(e)) return "PP";
  switch (e.type) {
    case "article":
    case "periodical":
      return /newspaper|报纸/i.test(`${f.entrysubtype ?? ""} ${f.type ?? ""}`) ? "N" : "J";
    case "book":
    case "mvbook":
    case "collection":
    case "mvcollection":
    case "inbook":
    case "incollection":
    case "inreference":
    case "reference":
      return "M";
    case "proceedings":
    case "inproceedings":
    case "conference":
      return "C";
    case "phdthesis":
    case "mastersthesis":
    case "thesis":
      return "D";
    case "techreport":
    case "report":
      return "R";
    case "standard":
      return "S";
    case "patent":
      return "P";
    case "online":
    case "www":
    case "electronic":
    case "webpage":
      return "EB";
    case "dataset":
      return "DS";
    case "software":
      return "CP";
    case "misc":
      return f.url ? "EB" : "Z";
    default:
      return "Z";
  }
}
function yearOf(e) {
  const y = e.fields.year ?? e.fields.date?.match(/^\d{4}/)?.[0];
  return y || void 0;
}
function structure(e) {
  const f = e.fields;
  const t = gbTypeOf(e);
  const contained = /^(inbook|incollection|inreference|inproceedings|conference)$/.test(e.type);
  return {
    key: e.key,
    lang: detectLang(e),
    gbType: t,
    contained,
    authors: e.authors,
    etAl: e.authorsEtAl,
    editors: e.editors,
    translators: e.translators,
    title: [f.title, f.subtitle].filter(Boolean).join("：") || "",
    host: f.journal ?? f.journaltitle ?? f.booktitle ?? f.maintitle,
    event: f.eventtitle ?? f.booktitle,
    eventYear: f.eventyear ?? f.eventdate?.match(/^\d{4}/)?.[0] ?? yearOf(e),
    edition: f.edition,
    place: f.address ?? f.location,
    publisher: f.publisher ?? f.school ?? f.institution ?? f.organization,
    year: yearOf(e),
    date: f.date && /^\d{4}-\d{2}/.test(f.date) ? f.date : void 0,
    urldate: f.urldate,
    volume: f.volume,
    issue: f.number ?? f.issue,
    pages: f.pages?.replace(/\s*(?:--?|–|—|～|~)\s*/g, "-"),
    number: f.number,
    version: f.version,
    url: f.url,
    doi: normalizeDoi(f.doi, true) ?? (f.doi ? f.doi.trim() : void 0),
    note: f.note,
    publishedProceedings: !!(f.publisher || e.editors.length)
  };
}
var ZH = { comma: "，", colon: "：", lp: "（", rp: "）", etAl: "等" };
var EN = { comma: ", ", colon: ": ", lp: "(", rp: ")", etAl: "et al." };
function initials(given) {
  return given.split(/\s+/).filter(Boolean).map(
    (w) => w.replace(/\./g, "").split("-").map((p) => p.charAt(0).toUpperCase()).join("-")
  ).join(" ");
}
function familyCase2025(family) {
  if (family.length > 1 && family === family.toUpperCase() && /[A-Z]/.test(family)) {
    return family.toLowerCase().replace(/(^|[\s-'’])([a-z])/g, (_m, a, b) => a + b.toUpperCase());
  }
  return family;
}
function formatName(n, style) {
  if (n.kind !== "western") return n.literal;
  const family = style === "gb-t-7714-2015-numeric" ? n.family.toUpperCase() : familyCase2025(n.family);
  const given = initials(n.given);
  return [family, given].filter(Boolean).join(" ");
}
function formatNames(names, etAl, style, p) {
  if (!names.length) return "";
  const shown = names.slice(0, 3).map((n) => formatName(n, style));
  if (names.length > 3 || etAl) shown.push(p.etAl);
  return shown.join(p.comma);
}
function joinItems(items) {
  let out = "";
  for (const raw of items) {
    if (!raw) continue;
    const s = raw.trim();
    if (!s) continue;
    const sep = /^[（［]/.test(s) ? "" : " ";
    if (!out) out = s;
    else out += /[.?!。？！]$/.test(out) ? `${sep}${s}` : `.${sep}${s}`;
  }
  return out;
}
function endWithPeriod(s) {
  return /[.?!。？！]$/.test(s) ? s : `${s}.`;
}
function ordinal(n) {
  const s = n % 100 >= 11 && n % 100 <= 13 ? "th" : { 1: "st", 2: "nd", 3: "rd" }[n % 10] ?? "th";
  return `${n}${s}`;
}
function editionText(ed, lang) {
  if (!ed || ed === "1") return void 0;
  if (/^\d+$/.test(ed)) return lang === "zh" ? `${ed}版` : `${ordinal(Number(ed))} ed`;
  return ed;
}
function publication(r, p, withPages) {
  const zh = r.lang === "zh";
  let place = r.place;
  let pub = r.publisher;
  if (place && !pub) pub = zh ? "[出版者不详]" : "[s.n.]";
  if (pub && !place) place = zh ? "[出版地不详]" : "[S.l.]";
  let s = place && pub ? `${place}${p.colon}${pub}` : "";
  if (r.year) s += s ? `${p.comma}${r.year}` : r.year;
  if (withPages && r.pages) s += s ? `${p.colon}${r.pages}` : r.pages;
  return s || void 0;
}
function typeMark(t, online) {
  if (t === "EB") return "[EB/OL]";
  return online ? `[${t}/OL]` : `[${t}]`;
}
function doiInUrl(r) {
  return !!(r.url && r.doi && r.url.toLowerCase().includes(r.doi.toLowerCase()));
}
function formatStatute(e, key) {
  if (!e) return `${key}（参考文献库中缺少此条目）`;
  const f = e.fields;
  const note = (f.note ?? "").split(/(?<=[。；;])/).filter((s) => s.trim() && !/素材|sources\/|待核|取自|转写/.test(s)).join("").trim();
  return `${f.title ?? key}${f.year ? `（${f.year}）` : ""}${note ? `　${note}` : ""}`;
}
function formatReference(e, key, style) {
  if (!e) return `${key}（参考文献库中缺少此条目）`;
  if (isStatute(e)) return formatStatute(e, key);
  const r = structure(e);
  const v2025 = style === "gb-t-7714-2025-numeric";
  const p = r.lang === "zh" ? ZH : EN;
  let t = r.gbType;
  if (t === "PP" && !v2025) t = "EB";
  const online = !!r.url;
  const au = formatNames(r.authors, r.etAl, style, p);
  const tr = r.translators.length ? `${formatNames(r.translators, false, style, p)}${r.lang === "zh" ? "，译" : ", trans"}` : "";
  const mark = typeMark(t, online);
  const title = `${r.title || (r.lang === "zh" ? "（无题名）" : "(untitled)")}${mark}`;
  const needUrldate = v2025 ? t === "EB" || t === "DS" || t === "PP" : online;
  const items = [];
  let body;
  switch (t) {
    case "J": {
      items.push(au, title);
      if (tr) items.push(tr);
      let s = r.host ?? "";
      if (r.year) s += s ? `${p.comma}${r.year}` : r.year;
      if (r.volume) s += `${p.comma}${r.volume}`;
      if (r.issue) s += `${p.lp}${r.issue}${p.rp}`;
      if (r.pages) s += `${p.colon}${r.pages}`;
      body = s;
      break;
    }
    case "N": {
      items.push(au, title);
      let s = r.host ?? "";
      const d = r.date ?? r.year;
      if (d) s += s ? `${p.comma}${d}` : d;
      if (r.number) s += `${p.lp}${r.number}${p.rp}`;
      body = s;
      break;
    }
    case "M":
    case "G":
    case "C": {
      if (r.contained && (t !== "C" || r.publishedProceedings || !v2025)) {
        const host = joinItems([formatNames(r.editors, false, style, p), r.host]);
        items.push(au, `${title}${tr ? `. ${tr}` : ""}//${host}`);
        body = publication(r, p, true);
      } else if (t === "C" && r.contained) {
        let s = `${title}//${r.event ?? r.host ?? ""}`;
        if (r.eventYear) s += `${p.comma}${r.eventYear}`;
        if (r.pages) s += `${p.colon}${r.pages}`;
        items.push(au, s);
      } else {
        items.push(au, title);
        if (tr) items.push(tr);
        items.push(editionText(r.edition, r.lang));
        body = publication(r, p, true);
      }
      break;
    }
    case "D": {
      items.push(au, title);
      body = publication(r, p, true);
      break;
    }
    case "R": {
      items.push(au, r.number ? `${r.title}${p.colon}${r.number}${mark}` : title);
      if (v2025 && online && !r.place) body = r.date ?? r.year;
      else body = publication(r, p, true);
      break;
    }
    case "S": {
      if (v2025) items.push(`${r.number ? `${r.number}　` : ""}${r.title}${mark}`);
      else {
        items.push(au, `${r.title}${r.number ? `${p.colon}${r.number}` : ""}${mark}`);
        body = publication(r, p, false);
      }
      break;
    }
    case "P": {
      items.push(au, `${r.title}${r.number ? `${p.colon}${r.number}` : ""}${mark}`);
      body = r.date ?? r.year;
      break;
    }
    case "EB": {
      items.push(au, title);
      const d = r.date ?? r.year;
      body = d ? `${p.lp}${d}${p.rp}` : void 0;
      break;
    }
    case "PP": {
      items.push(au, title);
      const platform = e.fields.howpublished ?? e.fields.eprinttype ?? e.fields.archiveprefix ?? r.publisher;
      const d = r.date ?? r.year;
      body = `${platform ?? ""}${d ? `${p.lp}${d}${p.rp}` : ""}` || void 0;
      break;
    }
    case "DS": {
      items.push(au, title, r.version);
      const d = r.date ?? r.year;
      body = `${r.publisher ?? ""}${d ? `${p.lp}${d}${p.rp}` : ""}` || void 0;
      break;
    }
    default: {
      items.push(au, title);
      if (tr) items.push(tr);
      body = publication(r, p, true);
    }
  }
  if (needUrldate && r.urldate) {
    const d = `[${r.urldate}]`;
    if (body) body += d;
    else items.push(d);
  }
  items.push(body);
  if (r.url) items.push(r.url);
  if (r.doi && !doiInUrl(r)) items.push(`DOI:${r.doi}`);
  return endWithPeriod(joinItems(items));
}

// src/shared/citations/notes.ts
var CJK3 = /[㐀-鿿豈-﫿]/;
function isChinese(e) {
  const l = (e.fields.langid ?? e.fields.language ?? "").toLowerCase();
  if (/^(zh|chinese|cn|中文)/.test(l)) return true;
  if (/^(en|english|eng|de|german|fr|french)/.test(l)) return false;
  return CJK3.test(e.fields.title ?? "") || CJK3.test(e.fields.author ?? "");
}
function noteName(n) {
  if (n.kind === "org") return n.literal;
  if (n.kind === "cjk") return n.literal.replace(/\s+/g, "");
  const given = (n.given ?? "").replace(/\./g, " ").trim();
  return given ? `${n.family} ${given}` : n.family;
}
function noteAuthors(e) {
  const names = (e.authors.length ? e.authors : e.editors).map(noteName);
  if (!names.length) return "";
  const etAl = e.authorsEtAl || names.length > 3;
  const shown = etAl ? names.slice(0, 3) : names;
  const sep = isChinese(e) ? "、" : ", ";
  const tail = etAl ? isChinese(e) ? "等" : " et al." : "";
  return shown.join(sep) + tail;
}
function noteLocator(loc, lang = "zh") {
  if (!loc) return "";
  if (loc.kind === "page") {
    const pages = pageLabel(loc).replace(/, /g, "、");
    if (lang === "en") return `p${pages.includes("-") ? "p" : ""}. ${pages}`;
    return `第 ${pages.replace(/-/g, "—")} 页`;
  }
  return loc.raw.trim();
}
function noteSource(e) {
  const f = e.fields;
  const type = gbTypeOf(e);
  const zh = isChinese(e);
  const authors = noteAuthors(e);
  const title = (f.title ?? e.key).trim();
  const year = f.year ?? f.date?.match(/^\d{4}/)?.[0] ?? "";
  const place = (f.address ?? "").trim();
  const publisher = (f.publisher ?? f.school ?? f.institution ?? "").trim();
  if (type === "J" || type === "N") {
    const host = (f.journal ?? f.journaltitle ?? "").trim();
    const issue = (f.number ?? f.issue ?? "").trim();
    if (zh) {
      const bits = [year && `${year} 年`, issue && `第 ${issue} 期`].filter(Boolean).join("");
      return `${authors}：《${title}》，${host ? `《${host}》，` : ""}${bits}`.replace(/，$/, "");
    }
    const vol = (f.volume ?? "").trim();
    const vi = [vol && `Vol. ${vol}`, issue && `No. ${issue}`].filter(Boolean).join(", ");
    return `${authors}, "${title}", ${host}${vi ? `, ${vi}` : ""}${year ? ` (${year})` : ""}`;
  }
  if (e.type === "incollection" || e.type === "inbook" || e.type === "inreference") {
    const host = (f.booktitle ?? f.maintitle ?? "").trim();
    const editors = e.editors.map(noteName).join(zh ? "、" : ", ");
    if (zh) return `${authors}：《${title}》，载${editors ? `${editors}编：` : ""}《${host}》，${publisher}${year ? `${year}年版` : ""}`;
    return `${authors}, "${title}", in ${editors ? `${editors} (ed.), ` : ""}${host}, ${publisher}${year ? `, ${year}` : ""}`;
  }
  if (type === "D") {
    const school = (f.school ?? f.institution ?? "").trim();
    if (zh) return `${authors}：《${title}》，${school}${year ? `${year}年` : ""}${/博士|doctor/i.test(`${f.type ?? ""} ${f.note ?? ""}`) ? "博士学位论文" : "硕士学位论文"}`;
    return `${authors}, "${title}", ${school}${year ? `, ${year}` : ""}`;
  }
  if (zh) {
    const pub2 = publisher && year ? `${publisher}${year}年版` : publisher || year;
    return `${authors}${authors ? "：" : ""}《${title}》${pub2 ? `，${pub2}` : ""}`;
  }
  const pub = [place, publisher, year].filter(Boolean).join(", ");
  return `${authors}${authors ? ", " : ""}${title}${pub ? `, ${pub}` : ""}`;
}
function noteText(e, key, loc, opts = {}) {
  if (!e) return `${key}（参考文献库中缺少此条目）`;
  const zh = isChinese(e);
  const page = noteLocator(loc, zh ? "zh" : "en");
  if (opts.previousNote) {
    const tail2 = page ? `，${page}` : "";
    return `同前注〔${opts.previousNote}〕${tail2}`;
  }
  const src = noteSource(e);
  const body = page && !zh ? src.replace(/[.,]$/, "") : src;
  const tail = page ? `${zh ? "，" : ", "}${page}` : "";
  const end = `${body}${tail}`;
  const dot = /[。.！?？]$/.test(end) ? "" : zh ? "。" : ".";
  return `${end}${dot}`;
}
function statuteNoteText(e, key, articleLabel) {
  if (!e) return `${key}（参考文献库中缺少此条目）`;
  const name = (e.fields.title ?? key).trim();
  if (!isChinese(e)) return `${name}${articleLabel ? `, ${articleLabel}` : ""}.`;
  const label = (articleLabel ?? "").replace(/\s+/g, "");
  return `《${name.replace(/^《|》$/g, "")}》${label}。`;
}
function joinNotes(parts) {
  if (!parts.length) return "";
  const last = parts[parts.length - 1];
  const end = last.endsWith(".") ? "." : "。";
  return `${parts.map((p) => p.replace(/[。.]$/, "")).join("；")}${end}`;
}
export {
  DEFAULT_CITATION_STYLE,
  bibMap,
  chineseToNumber,
  citedKeys,
  cleanValue,
  describeDifferences,
  extractQuoteBefore,
  formatName,
  formatReference,
  formatStatute,
  gbTypeOf,
  isCjkText,
  isFootnoteStyle,
  isStatute,
  joinNotes,
  lineIndex,
  maskNonProse,
  matchLocatorPrefix,
  matchQuote,
  maxPage,
  normalizeCjk,
  normalizeDoi,
  normalizeLayout,
  normalizeStyle,
  noteLocator,
  noteSource,
  noteText,
  pageByNumber,
  pageLabel,
  pagesOf,
  parseBibliography,
  parseCitationOccurrences,
  parseLocator,
  parseName,
  parseNames,
  romanToNumber,
  splitSourcePages,
  statuteNoteText,
  structure,
  trimPunct
};
