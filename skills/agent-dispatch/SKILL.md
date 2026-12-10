---
name: agent-dispatch
description: >
  把任务交给本机其他 Agent CLI（Codex、pi、agy/Antigravity 的 Neon 与 Carbon、Claude Code 的 claude -p / Opus）执行：
  开发、审查、独立出方案、咨询，并等待、收取、核验结果。仅在用户明确要求"交给 / 派给 / 让 codex|pi|neon|carbon|agy|claude|opus
  做、审、出方案、独立评审"时使用。
  Use when the user explicitly asks to delegate, dispatch or hand off work (dev, review, independent plan, consult) to another
  local agent CLI: codex, pi, agy (gemini neon / carbon), claude (opus). Not for in-process subagents.
  If you were yourself dispatched by another agent, do NOT use this skill.
license: MIT
---

# agent-dispatch：把活派给本机其他 Agent

你是主控：目标、取舍和最终结论归你。被派的 Agent 交回的是线索，核实后才用。

## 先判断：要不要派

- 要**别家模型**、用户点名的 Agent / 模型 / 档位，或要在**独立工作区**里干活：用本技能。只是同家模型的子任务（搜索、阅读、调研）用你的内置子代理。
- 写单加上对方冷启动读仓库比你自己做还贵的小活：自己做。
- 提示词开头有"[派活说明]"：你是执行方，自己完成，不再派（脚本也会拒绝）。

## 选人选档

依据的优先级：用户当轮说的 > 项目 AGENTS.md / CLAUDE.md 的分工 > 下表倾向。不派给你自己所在的 CLI，除非用户点名。

| 用途 | 倾向 |
| :-- | :-- |
| 开发、修复 | codex `gpt-6.2-sol` |
| 页面 / UI 开发 | agy `gemini-4-neon-high` |
| 代码审查、方案审查 | codex `gpt-6.2-astra` xhigh；要别家视角再加 agy Neon 或 claude `opus` |
| 独立出方案、咨询 | agy `gemini-4-carbon-high` / Neon，或 claude `opus` xhigh |
| 机械小改、文档同步 | `gpt-6.1-terra` |

- pi 是 GPT 的另一条通道（另一个账号）：Codex 不可用时同模型同档位顶上。
- 档位按任务定：机械改动、格式、文档同步用 low～medium；边界清楚、有测试兜底的常规功能用 high；并发、迁移、数据与安全、跨模块、根因不明用 xhigh；审查和方案默认用高档。不为省额度降档，也不给简单任务上贵档。
- 始终显式传模型和档位：各 CLI 不指定时的默认多是顶档（见 cli-notes）。
- 派出时用一句话告诉用户：派给谁、什么模型和档位、为什么。

## 四种派法

| 派法 | 对方权限 | 工作区 | 模板 |
| :-- | :-- | :-- | :-- |
| 开发 | 可改、本地提交 | 一单一个 `git worktree add -b <分支> <路径>` | 开发单 / 返工单 |
| 审查（代码或方案） | 只读 | 代码：`git worktree add --detach <路径> <sha>`；方案：项目目录 | 审查单 |
| 独立出方案 | 只读 | `/tmp` 下新建的空目录 | 方案单 |
| 快问 | 只读 | 当前目录 | 不用模板：问题和背景，要求标明"查过"还是"推测" |

### 独立出方案：对方的输入里不能有任何已有方案的痕迹

- 派活单只从用户的原始需求、核实过的事实和硬约束写，不出现已有方案的结论、术语和取舍；"已排除的做法"只写用户明确否决过的。派出前自检：只看这份单子，能猜出已有方案的方向吗？能就删。
- 最稳的做法：在任何方案出现之前写好一份单子，同时派给几家（脚本按 Agent 分开记录）；你自己也出的话，同时写好并封存。几家的输入逐字相同。
- 在 `/tmp` 新目录里跑：不加载项目的 AGENTS.md 和记忆，也看不到仓库里的方案文档。要看代码，导出方案出现之前的提交、不带 git 历史：
  `git -C <仓库> archive <sha> | tar -x -C <隔离目录>`，再删掉其中的方案文档。永远开新会话。
- 收回后各自核实再对照，分歧写明各自理由，交用户拍板。

## 流程

1. **冒烟**：每个会话里每条路线第一次派活前跑一次，出错后再跑：
   `printf '只回复：ok\n' > /tmp/smoke.md && scripts/run-agent.sh <agent> /tmp /tmp/smoke.md <模型> low`
2. **写派活单**：按 [templates.md](references/templates.md) 写到 `<主仓库根>/.dispatch/<slug>.md`（项目另有约定从之）。对方看不到你的对话，单子要自包含；规范、代码入口列路径让它自己读；不放密钥。发出后不再改，返工另写 `<slug>-r2.md`。
3. **准备工作区**：按派法表。
4. **启动**：`scripts/run-agent.sh <agent> <工作目录> <派活单> <模型> <档位> [--continue <上一轮派活单>] [-- 透传参数]`，放到后台（Claude Code 用 Bash 的 run_in_background），结束本轮等完成通知，不轮询。
   脚本负责：提示词走 stdin、按进程退出判完成、错误关键字与 20 分钟停滞告警、防转派、会话 ID（会话参数不要透传）；停掉脚本会连同对方的子进程一起停；结束时列出疑似对方遗留的后台进程，并报告工作区的新提交和未提交变化。记录在单子旁边：`<slug>.<agent>.result.md / .log / .pid（脚本和对方的进程号）/ .exit / .session`。
5. **核验**：读 `.result.md`，逐条对照单子；只读单出现工作区变化要先查清；脚本列出的疑似遗留进程，确认是对方留下的就停掉。开发单看 `git diff --stat` 有没有越界，按项目要求重跑测试和 lint，抽看关键 diff。对方跑出的失败是要判断的结果，不等于任务失败。向用户汇报时说清哪些出自谁、哪些你核实过。
6. **返工与复审**：同一件事的后续轮次接着原会话（`--continue`，同一工作目录）。
   - 开发返工：写返工单。
   - 审查第二轮：在原审查 worktree 里 `git checkout --detach <修复 sha>`，用审查单的"第二轮"续接，只核对修法和新改动；你写明不改的条目算结案。审查最多两轮。
   - 续接最多两次。再往后、方向变了，或会话已经很大（Codex 会报本轮 tokens）：开新会话，单子里写清原单路径、已完成的提交、还剩什么，用文件交接，不靠长历史。
7. **收尾**：
   - 不再需要的派活（被替代、用户叫停）：`kill` `.pid` 里的脚本进程号（会连同对方一起停），不另起替代。
   - 审查 worktree 到审查结案再删，开发 worktree 合入或放弃后删，`/tmp` 隔离目录收回结果后删。用 `git worktree remove`、`git branch -d`，不加 `--force`；git 拒绝就报告用户。
   - `.dispatch/` 的记录保留；截图、抓取数据等产物不放这里。
   - 推送、合并、部署等对外或不可逆的动作由你执行，按用户授权范围来。
   - 会话中断后接手：`.dispatch/` 里有 `.pid` 没有 `.exit` 的，看 `.pid` 里的进程：脚本还在就等或停它；脚本不在而对方还在，直接停对方。

## 失败与切换

- 额度、账号、模型不可用（`usage limit`、`not supported` 等）：向用户报告并提出换哪条备选，用户确认再换。项目文档写明的分工视为已授权。
- 不原样重试：原因变了（额度恢复、改了参数或单子）才重试；同一单连续失败 3 次就停下报告。
- 没有输出或超时不代表进程已退出：先看 `.exit`，没有再看 `.pid` 里的进程还在不在。

## 并行

互不依赖的派活可以并行，一次最多约 4 个，各用自己的工作区和单子。改同一批文件的不并行；同一账号上的多单串行，避免一起撞额度。

## 手动调用与接入新 Agent

各 CLI 的参数、默认值、续接、沙盒与已知坑，以及接入新 Agent 的清单：见 [cli-notes.md](references/cli-notes.md)。
