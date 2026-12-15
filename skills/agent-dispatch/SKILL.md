---
name: agent-dispatch
description: >-
  Hand development, code or plan review, an independent proposal, or a quick
  question to another local agent CLI, then verify and report what comes back.
  Use only when the user, in the conversation or in project instructions,
  assigns the work to another agent: names codex or pi (GPT), agy (Gemini
  Neon/Carbon) or claude (Opus), or asks for "another model", e.g. "让 codex
  修这个 bug", "交给 pi 跑", "找 opus 和 carbon 独立出方案", "换个模型审一下".
  Never dispatch on your own initiative. Not for in-process subagents or for
  configuring these CLIs.
license: MIT
---

# agent-dispatch：把活派给本机其他 Agent

只在用户点名时派：在对话或项目规则里说出 codex、pi、agy、claude 或它们的模型（Sol、Astra、Neon、Carbon、Opus 等），或明确要"换个模型""找别家看看"。点名就是已经决定派活，不用再问要不要派；"需要的话也可以让 X 看看"这类可选说法也算，要么派，要么当轮说明为什么不派。没点名，就算你觉得别家更合适也不派。

你是主控：目标、取舍和最终结论归你；对方交回的是线索，核实后才用。推送、合并、部署等对外或不可逆的动作只由你执行，按用户授权范围来。提示词以 `[派活说明]` 开头时你是被派的执行方：不用本技能，自己完成任务。

## 选人选档

依据的优先级：用户当轮说的 > 项目 AGENTS.md / CLAUDE.md 的分工 > 下表。点名的正是你所在的 CLI 时，普通子任务用内置子代理，要隔离环境或指定模型档位（如独立出方案）才起它的 CLI。

| 用途 | 角色 | 当前推荐（2026-12-15） |
| :-- | :-- | :-- |
| 开发、修复 | GPT Sol（codex） | `gpt-6.2-sol` |
| 页面 / UI 开发 | Gemini Neon（agy） | `gemini-4-neon-high` |
| 代码审查、方案审查 | GPT Astra（codex）；要别家视角再加 Neon 或 Opus | `gpt-6.3-astra` xhigh |
| 独立出方案、咨询 | Gemini Carbon / Neon（agy），或 Claude Opus（claude） | `gemini-4-carbon-high`、`opus` xhigh |
| 机械小改、文档同步 | GPT Terra（codex） | `gpt-6.1-terra` |

- "当前推荐"会过时。对方报模型不存在、用户提到新版本，或表上的日期已过一个月，就按 cli-notes 列出可用模型，换成同一角色的最新版本。
- 审查方和开发者用不同的模型：Sol 开发由 Astra 审；开发者用了 Astra，就换 Sol 或别家。
- pi 是 GPT 的另一条通道（另一个账号）：Codex 不可用时同模型同档位顶上。
- 档位按任务定：机械改动、格式、文档同步用 low～medium；边界清楚、有测试兜底的常规功能用 high；并发、迁移、数据与安全、跨模块、根因不明用 xhigh；审查和方案默认用高档。不为省额度降档，也不给简单任务上贵档。
- 派出时用一句话告诉用户：派给谁、什么模型和档位、为什么。

## 四种派法

| 派法 | 对方权限 | 工作区 | 模板 |
| :-- | :-- | :-- | :-- |
| 开发 | 可改、本地提交 | 一单一个 `git worktree add -b <分支> <路径>` | 开发单 / 返工单 |
| 审查（代码或方案） | 只读 | `git worktree add --detach <路径> <sha>`；审方案时把方案和它引用的未提交文档复制进去 | 审查单 |
| 独立出方案 | 只读 | `/tmp` 下新建的空目录 | 方案单 |
| 快问 | 只读 | 当前目录 | 不用模板：问题和背景，要求标明"查过"还是"推测" |

审查不放在项目目录里跑：那里的 `.dispatch/` 有其他几家的答复，对方翻到就不再独立。

### 独立出方案：对方的输入里不能有任何已有方案的痕迹

- 派活单只从用户的原始需求、核实过的事实和硬约束写，不出现已有方案的结论、术语和取舍；"已排除的做法"只写用户明确否决过的。派出前自检：只看这份单子，能猜出已有方案的方向吗？能就删。
- 最稳的做法：在任何方案出现之前写好一份单子，同时派给几家（脚本按 Agent 分开记录）；你自己也出的话，同时写好并封存。几家的输入逐字相同。
- 在 `/tmp` 新目录里跑：不加载项目的 AGENTS.md 和记忆，也看不到仓库里的方案文档。要看代码，导出方案出现之前的提交、不带 git 历史：
  `git -C <仓库> archive <sha> | tar -x -C <隔离目录>`，再删掉其中的方案文档（包括写进了方案的 AGENTS.md / CLAUDE.md）。永远开新会话。
- 收回后先逐家核实，再对照；会诊纪要按流程第 4 步写。

## 流程

1. **写派活单**：按 [templates.md](references/templates.md) 写到 `<主仓库根>/.dispatch/<slug>.md`（项目另有约定从之；脚本会给 `.dispatch/` 加 `.gitignore`）。对方看不到你的对话，单子要自包含；规范、代码入口列路径让它自己读；不放密钥（agy 的单子会出现在进程参数里）。发出后不再改，返工另写 `<slug>-r2.md`。截图、抓取数据等产物不放 `.dispatch/`。
2. **准备工作区**：按派法表。
3. **启动**：`scripts/run-agent.sh <agent> <工作目录> <派活单> <模型> <档位> [--continue <上一轮派活单>] [--timeout <分钟>] [-- 透传参数]`
   - 模型和档位必填。超过 `--timeout`（默认 180 分钟）脚本就停掉对方，退出码 124。
   - Claude Code 里用 Bash 的 run_in_background，结束本轮等完成通知，不轮询。没有后台通知的主控（Codex、agy 等）前台运行；并行时在同一条命令里各自 `&` 再 `wait`。
   - 互不依赖的派活可以并行，一次最多约 4 个，各用自己的工作区和单子。改同一批文件的不并行；同一账号上的多单串行，避免一起撞额度。
   - 记录在单子旁边：`<slug>.<agent>.result.md / .log / .pid / .exit / .session`。
4. **核验与汇报**：脚本结束时报告退出码、新提交、工作区变化、运行期间写过的文件、疑似对方遗留的后台进程，以及答复末尾。
   - 读完整的 `.result.md`，逐条对照单子。只读单出现文件变化要先查清；疑似遗留进程确认是对方留下的就停掉。
   - 开发单看 `git diff --stat` 有没有越界，按项目要求重跑测试和 lint，抽看关键 diff。对方跑出的失败是要判断的结果，不等于任务失败。
   - 结论写回对话，附完整结果的路径，不能只留在文件里。说清哪些出自谁、哪些你核实过。
   - 多家会诊（独立出方案、多家审查）写成纪要：题面一句话；各家结论；分歧和各自理由；你核实了什么、排除了哪些误判；要用户拍板的。
5. **返工与复审**：同一件事的后续轮次用 `--continue` 接着原会话，在同一工作目录（脚本会检查）。续接最多两次；再往后、方向变了，或会话已经很大（Codex 会报本轮 tokens），就开新会话，按模板里的接手写法用文件交接，不靠长历史。
   - 开发返工：写返工单。
   - 审查第二轮：在原审查 worktree 里 `git checkout --detach <修复 sha>`，用审查单的"第二轮"续接，只核对修法和新改动；你写明不改的条目算结案。
   - 审查最多两轮。第二轮之后又有修复时由你判断：改动小、你自己能核实的，自己核实；否则同样切到新修复，用"定向复核"再续接一次，只看这次修复的差异，不用问用户。复核还报出高、中风险，就停下交用户决定，不再开新一轮。
6. **收尾**：
   - 不再需要的派活（被替代、用户叫停）：`kill` `.pid` 里的第一个进程号（脚本），会连同对方一起停；不另起替代。
   - 审查 worktree 到审查结案再删，开发 worktree 合入或放弃后删，`/tmp` 隔离目录收回结果后删。用 `git worktree remove`、`git branch -d`，不加 `--force`；git 拒绝就报告用户。
   - 会话中断或命令超时后接手：有 `.exit` 才算结束。没有 `.exit` 的单子，用 `ps -o command= -p <pid>` 看 `.pid` 里的两个进程还在不在、命令行对不对得上这一单：脚本还在就等或停它；只剩对方就停对方；都不在就重跑。

## 失败与切换

- 退出码：124 超时被停，143 被停止，1 多为正常退出却没有答复；失败时脚本会列出日志里的错误线索。
- 额度、账号或订阅不可用（`usage limit`、`not supported` 等）：向用户报告并提出换哪条备选，用户确认再换。项目文档写明的分工视为已授权。
- 不原样重试：原因变了（额度恢复、改了参数或单子）才重试；同一单连续失败 3 次就停下报告。
- 怀疑是路线本身的问题（登录、模型名、参数）时，先按 cli-notes 跑冒烟。

各 CLI 的参数、默认值、可用模型、续接、沙盒与已知坑，冒烟方法，以及接入新 Agent 的清单：见 [cli-notes.md](references/cli-notes.md)。
