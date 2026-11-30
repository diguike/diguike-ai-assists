# diguike-ai-assists

递归客的 AI 工具箱：自己日常在用、整理成可以公开的 skill 和小工具。每个都尽量轻：装好就能用，Windows 和 Mac 都能跑，不依赖本地大模型。

## Skills

| 名字 | 做什么 |
|---|---|
| [video-studio-lite](skills/video-studio-lite/) | 用代码做中文视频：讲解/科普、宣传片、大字口播、原理动画、情感短片。Edge 在线配音，代码合成配乐音效，出 MP4、字幕、封面、口播稿 |

## Plugins

| 名字 | 做什么 |
|---|---|
| [dsh-xhs-cards](plugins/dsh-xhs-cards/) | DeepSeek Harness 插件：一句话做小红书 3:4 图文，还能串成竖屏小视频；标题超字数、开头是套话会被硬拦下，让 AI 自己改。一个文件，也是学写插件的例子 |

## Experts

专家是带人设和整套工作流程的插件：一个 agent，加上它按需读取的标准和脚本。同一个目录既能当 Claude Code 插件用，也按 WorkBuddy 专家的格式写好了。

| 名字 | 做什么 |
|---|---|
| [ai-native-coach](experts/ai-native-coach/) | AI 工作法教练：解释术语、讲功能和最佳实践，体检整理工作文件夹，搭好说明文件、当前状态、决策记录和技能，让 AI 每次都能接上昨天的活；整理只移动、不删除、可撤回 |
| [academic-book-writing](experts/academic-book-writing/) | 把自己的研究写成学术专著：建书稿项目、整理素材、定目录、按你的材料逐章写，引文逐条回原文核对、找不到就标待核；逐章审稿和复审，按意见最小改动精修，全书体检，写前言 |
| [stage-play-writing](experts/stage-play-writing/) | 话剧编剧：把一个想法写成能演的剧本（立意、人物小传、分场提纲、正文，附诚实的自评）；按剧院文学部读稿人的标准出评估报告，引原文指问题、判断能不能排；也能单项检查，或针对一条意见给几个改法 |

## 怎么装一个 skill

skill 是给 [Claude Code](https://claude.com/claude-code) 用的文件夹。把 `skills/` 下对应的文件夹复制到 `~/.claude/skills/`（Windows 是 `C:\Users\<你的用户名>\.claude\skills\`），再按它自己的 README 做一遍自检。

## 怎么用一个专家

```bash
claude --plugin-dir /path/to/diguike-ai-assists/experts/<名字> --agent <名字>:<agent 名>
```

agent 名在各专家的 README 里。

## 授权

代码按 [MIT](LICENSE)。各 skill 里随附的第三方素材（比如字体）按各自的许可证，许可证文件和素材放在一起。
