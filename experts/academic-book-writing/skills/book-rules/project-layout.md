# 书稿项目的结构

作者在当前文件夹里写一本书时，这个文件夹就是书根。下面的结构让每一步（整理素材、写章、审稿、精修、体检）都知道去哪里找、往哪里写，中断了也能接着做。正文是 Markdown，元数据是 YAML，离开本专家也能用任何文本编辑器打开。

## 1. 原则

1. **原件不动。** 作者放进文件夹的 Word、PDF、文本留在原处，不移动、不改名、不修改。新材料放哪里由作者定（建议放进 `raw/`，不强制）。
2. **转写稿可以重建。** `sources/` 是原件转出的纯文本，删了能重新转。
3. **`manuscript/` 只放要出版的正文。** 调研、审稿、草稿、待核都放 `plan/`。
4. **知识和章节分开。** `knowledge/` 按主题组织，一张知识卡片可以被多章用到。
5. **章节文件名是稳定编号。** 改章名只改标题，不挪文件、不重新编号。所有路径都以书根为基准、用 `/` 分隔。
6. **`./output/` 放每次交付的副本。** 书稿本体在上面这些目录里；每个流程做完，把这一次的成品另存一份到 `./output/`，方便作者直接打开看。

## 2. 目录

```text
<书根>/
├── book.yaml              书的身份、读者、章节顺序与状态（必需）
├── AUTHOR.md              写书说明：读者、体例、偏好禁忌、文字样本、进度（必需）
├── sources/               原件的纯文本转写：原件 材料/某文.pdf → sources/材料/某文.pdf.md
├── knowledge/
│   ├── README.md          知识库索引
│   ├── references.bib     参考文献表（引文核对依据）
│   ├── glossary.md        术语表
│   └── <主题>/<卡片>.md    知识卡片
├── plan/
│   ├── research/          分批阅读笔记 materials-N.md、体检底账
│   ├── outline/           目录候选 draft-*.md 与对比 comparison.md
│   ├── reviews/           审稿报告 <章节id>-r<N>.md、引文核对表 <章节id>-cite.md、全书体检-<日期>.md
│   ├── history/           精修前的章节备份 <章节id>-<日期时间>.md
│   ├── to-verify.md       待核对清单（出处、数据、经历），全书一份
│   ├── recurring-issues.md   本书反复出现的问题，写章前必读
│   └── preface-questions.md  写前言前给作者的问题
├── manuscript/            干净书稿：preface.md、ch01.md … chNN.md、appendix-a.md …
└── output/                每次交付的副本和说明
```

转写：`python3 <规则目录>/extract_text.py <原件> -o sources/<原件相对路径>.md`。转不出文字的（扫描件、图片、录音）也建这份文件，只写一行：转写失败，原因是什么。PDF 的文件页和印刷页对应关系确定后（见 `citations.md` 第五节），在这份转写稿第一行前加一行 `<!-- page_offset: N -->`（文件页 = 印刷页 + N），以后不用再推。

## 3. `book.yaml`

```yaml
spec: authorbuddy/0.1
id: bk_20261130_x7k2q9          # 创建后不变：bk_ 加日期加 6 位随机字母数字
title: ""                       # 书名，作者没定就留空
subtitle: ""
authors:
  - name: ""
    affiliation: ""
type: academic-monograph        # academic-monograph | textbook | popular-nonfiction | technical
language: zh-CN
audience:
  fits: []                      # 适合的读者
  not_fits: []                  # 不适合的读者
background: ""                  # 为什么写这本书，只能来自作者本人的话
citation_style: gb-t-7714-2025-numeric
created_at: 2026-11-30T21:00:00+08:00
chapters:                       # 正文顺序就是这个数组的顺序
  - id: preface
    kind: front                 # front | chapter | back
    file: manuscript/preface.md
    title: 前言
    status: planned
  - id: ch01
    kind: chapter
    file: manuscript/ch01.md
    title: 第一章 ……
    summary: "本章承诺交付的要点（审稿时当合同核对）"
    status: planned             # planned | drafting | drafted | reviewed | approved
    review:
      rounds: 0
      score: null
      pass: null
      report: ""                # 最近一次审稿报告的路径
```

- 状态：`planned` 只有标题和要点；`drafting` 写到一半；`drafted` 初稿写完（审稿没通过也停在这里）；`reviewed` 审稿通过；`approved` 作者定稿。`approved` 只在作者当次对话里明确说“这一章定稿了”时写，任何流程都不自己写。
- 状态缺失或还是 `planned`、文件里却已有正文的，按 `drafting` 看。
- 需要分编时加 `parts:`（`id`、`title`），章节条目加 `part:`。
- 改 `book.yaml` 用 Edit 只动和任务有关的字段，保留其余内容和注释；含半角冒号、井号或以引号开头的值用双引号括起来。改完 Read 一遍确认缩进没乱。
- 目录没定时也可以先试写一章：在 `chapters` 里加一条最小条目（`id`、`kind`、`file`、`title`、`summary`、`status: planned`）并建章节文件；以后定目录时保留这一章的 id 和文件。

## 4. `AUTHOR.md`

作者能看懂、能自己改的写书说明，每次开工先读。小节名固定（流程按小节名找内容）：

| 小节 | 写什么 |
|---|---|
| 这本书写给谁 | 适合的读者（学科、层次）；不适合的读者；读者默认已经具备哪些知识 |
| 为什么写这本书 | 作者的真实动因，只能来自作者本人的话 |
| 这本书要说清的事 | 全书的核心问题与作者的基本主张；研究积累从哪一年、哪项研究开始 |
| 体例 | 自称；章节编号方式；法条条号写法；年代与数字；引文格式；外文术语与外国人名；是否设章末小结；已发表论文复用时是否注明原载处 |
| 我的偏好与禁忌 | 喜欢和讨厌的说法、不想出现的词、必须坚持的学术立场、不愿涉及的话题或人物 |
| 已锁定、不要改动的部分 | 作者已经写好、不许改动的内容（章节、段落、既有译名） |
| 我的文字样本 | 最能代表作者文风的已发表文字在哪个文件、取哪一部分 |
| 进度备忘 | 计划交稿时间、出版社要求（字数、体例）、合作者 |

开头一行：这是我这本书的写书说明，写作助手每次开工前都会先读它。我可以随时修改。

用作者的口吻（“我”），条目式，每条一句话，作者的原话尽量保留。没说的写“（待补充）”，不替作者编。老书里叫“本书写给谁”“已定稿、不要改动的部分”“定稿的部分”的，就是对应的小节。

## 5. 章节文件 `manuscript/chNN.md`

```markdown
---
id: ch01
title: 第一章 ……
---

## 第一节 ……

正文……引用写 [@zhou2019, 第 12 页]，脚注写 [^1]。

[^1]: 脚注内容。
```

- 正文从 `##`（节）开始，`###` 是小节；不写一级标题，章标题只在开头信息里。
- 引用写 `[@key]` 或 `[@key, 第 N 页]`，`key` 必须在 `knowledge/references.bib` 里；法规同样建条目再引（`citations.md` 第六节）。
- 没找到出处的写 `[待核：缺什么]`；需要作者本人经历、数据、日期的写 `[需作者补充：缺什么]`。两种都登记到 `plan/to-verify.md`。
- 图单独成段：`![图 1-1 题注](figures/<文件名>)`，图片文件由作者放进 `manuscript/figures/`。不造图片文件、不改图片路径。
- 脚注内容放在本章末尾，一条一段。

## 6. `knowledge/` 知识卡片

```yaml
---
title: 卡片标题
type: concept           # concept | case | statute | claim | person | note
sources: [sources/材料/某文.pdf.md#page=3]
refs: [zhou2019]        # references.bib 里的 key
status: draft           # draft：整理时建的草稿；confirmed：作者确认过
---
```

正文写：要点；原文摘录（`>` 引用块，逐字，每段后注页码）；与其他卡片的关系；疑点。只新建 `draft` 卡片；作者说某几张确认了，才改成 `confirmed`；`confirmed` 的卡片作者没点名不改。

`knowledge/README.md` 是索引：开头一段说明（多少份材料、多少张卡片、多少条文献、整理日期），然后按主题分节，每张卡片一行：`- [标题](相对路径)：一句话说明（draft）`；最后一节列出没能读取的材料。

`knowledge/glossary.md` 是一张表：术语 ｜ 本书用法与简短定义 ｜ 外文原文 ｜ 出处（sources 路径与页码）｜ 备注（异名、旧译、需统一处）。
