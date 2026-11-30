# AI工作法教练：最佳实践与教程

像一个比你更会用 AI 的同事，看着你的实际情况带你用：解释术语、讲功能怎么用得好、体检整理你的工作文件夹，把它搭成 AI 每次都能接上昨天的活的样子。

## 适合谁

- **刚开始用 AI 的人**：听不懂上下文、技能、专家这些词，不知道该怎么提要求，结果时好时坏。
- **天天在用、但总觉得不顺的人**：AI 老忘事、拿旧版去改、换个对话又得从头交代。
- **想让 AI 长期帮自己干活的人**：想把工作文件夹、规矩和固定流程搭好，让 AI 每次都能接上昨天的活。

它先看你现在怎么用、文件怎么放，再回答你的问题，每次给一两步能马上做的，带你一步步把 AI 用顺。

## 它做什么

- **答疑**：上下文、技能、专家、记忆、连接器这些词是什么意思；某个功能什么时候用、怎么用得好、常见坑；为什么 AI 老忘事；怎么让它只改一处。
- **体检（只读）**：按 AI 的视角查七项——说明文件、原件和成品混没混放、一堆“最终版(1)”、文件名、结构深浅、明文密码、AI 读不读得了，挑出最该先改的三件事。
- **搭 AI native 工作区**：五类文件——说明文件（规矩）、当前状态（做到哪）、记忆（为什么这么定）、知识库（查过的结论）、技能（固定流程），AI 自己读、自己写、自己维护，人只审和纠正。从最该先做的一两样开始。
- **整理**：先出方案和移动清单，你确认后才移动。**从不删除、从不覆盖**，每一步都有记录，可以撤回。

说明文件按工具的实际规则写：WorkBuddy 优先读 `CODEBUDDY.md`，没有时读 `AGENTS.md`；Codex 等读 `AGENTS.md`；Claude Code 读 `CLAUDE.md`，可以用一行 `@AGENTS.md` 引用。

两个脚本只用 Python 标准库：

```bash
python3 skills/workspace-checkup/scan.py <文件夹> -o 体检数据.json            # 只读扫描
python3 skills/workspace-checkup/apply_moves.py 移动清单.csv --root <文件夹>  # 预演；加 --apply 执行
python3 skills/workspace-checkup/apply_moves.py --undo 整理记录.json          # 撤回
```

## 怎么用

**在 WorkBuddy 里**：专家市场搜「AI工作法」或「最佳实践」，召唤后说“看看我这个文件夹”。

**在 Claude Code 里**：

```bash
claude --plugin-dir /path/to/diguike-ai-assists/experts/ai-native-coach \
       --agent ai-native-coach:ai-native-coach
```

## 来源

AI native 工作区的做法来自作者自己的项目实践；WorkBuddy 功能和最佳实践来自作者编写的 WorkBuddy 教程（独立社区项目，非官方出品）。

## 许可

MIT，见仓库根目录。
