---
name: book-rules
description: 学术专著写作和审稿共用的规则与工具：引文与待核（找不到出处就标待核，绝不编造）、文风与体例、底线与教训、书稿项目的目录结构，以及把 Word 和 PDF 转成纯文本、文风机检、引文机检三个脚本。写书和审稿的各个流程开工前按需读取其中的文件。
---

# 共用规则与工具

本目录（下文叫“规则目录”）里的文件：

| 文件 | 内容 | 什么时候读 |
|---|---|---|
| `citations.md` | 出处、页码、转引、待核、参考文献表、引文核对表 | 写、审、改涉及出处时 |
| `house-style.md` | 文风与体例；第 9 节是自检清单 | 写、审、改时；审稿至少读第 9 节 |
| `lessons.md` | 底线与教训；和作者说话的方式 | 写章、精修、写前言前必读 |
| `project-layout.md` | 书稿项目的目录、`book.yaml`、写书说明、章节文件、知识卡片的格式 | 书稿项目里做任何事之前 |
| `extract_text.py` | 把 .docx、.pdf、.txt、.md 转成纯文本（Python 标准库；PDF 需要系统有 pdftotext） | 要读作者的 Word、PDF 时 |
| `check_style.mjs`、`stylecore.mjs` | 文风机检：`node <规则目录>/check_style.mjs <文件…>` | 写完、改完、审稿时 |
| `check_citations.mjs`、`citecore.mjs` | 书稿项目的引文机检：`node <规则目录>/check_citations.mjs . [manuscript/chNN.md]` | 书稿项目里写完、改完、审稿时 |

不知道本目录在哪就用 Glob 搜 `**/book-rules/citations.md`，不要猜路径。只读当前这件事需要的文件。

## 两种工作方式

先看当前文件夹（作者在 WorkBuddy 里打开的任务文件夹）：

- **书稿项目**：有 `book.yaml`。按 `project-layout.md` 的结构读写：材料的转写在 `sources/`，正文在 `manuscript/`，报告、待核、核对表在 `plan/`；每次做完再把成品复制一份到 `./output/`。
- **单篇**：没有 `book.yaml`。作者丢来一章要审、要改，或者给了材料要写一节、一章，就直接对这些文件做：转写稿等中间文件放 `./.manuscript-review/`，交付物写进 `./output/`。不建项目结构。

作者说要写一本书、立项、出全书目录、整理全部材料时，才在当前文件夹建书稿项目（技能 `book-writing` 的 `start.md`）。

## 脚本跑不了的时候

- 没有 `python3`：读不了 Word 和 PDF，请作者把正文粘贴进来或另存为文本；.md、.txt 直接用 Read 读。
- PDF 转不出来（没有 pdftotext、扫描件）：如实说明是哪份，请作者换成 Word 或可复制文字的版本，其余照做。
- 没有 `node`：跳过机检，按 `house-style.md` 第 9 节和 `citations.md` 第十节用 Grep 人工查，汇报里写一句“机检未运行”。

不为装环境、读脚本源码耗时间。
