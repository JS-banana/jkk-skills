---
name: agent-dispatch
description: >
  把任务交给本机其他 Agent CLI（Codex、pi、agy/Antigravity 的 Neon 与 Carbon、Claude Code 的 claude -p / Opus）执行，
  并等待、收取、复核结果。仅在用户明确要求"交给 / 派给 / 让 codex|pi|neon|carbon|agy|claude|opus 做、审、出方案、独立评审、盲评"时使用。
  Use when the user explicitly asks to delegate, dispatch or hand off work (dev, review, design, blind consult) to another
  local agent CLI: codex, pi, agy (gemini neon / carbon), claude (opus). Not for in-process subagents.
  If you were yourself dispatched by another agent, do NOT use this skill.
---

# agent-dispatch：把活派给本机其他 Agent

## 先判断：要不要跨 CLI

- 子任务用的是**你自己这家的模型、且不需要额外设置**（搜索、阅读、调研、同档位的子任务）：用你的内置子代理（Claude 的 Agent、Codex 的 spawn_agent），不起 CLI。
- 需要**另一家的模型**、**用户指定的模型或档位**（如 Opus xhigh、Neon、sol xhigh）、**独立的 worktree / 隔离目录**，或用户点名某个 Agent：用本 skill。
- 审查里发现的小问题，按项目分工处理（项目规定主控不写产品代码时，写成返工单），不为它单独再起一个审查。
- 你如果是被派活的一方（提示词开头有"[派活说明]"），自己完成任务，不再派活。

## 角色与默认路由（用户习惯）

| 用途 | 首选 | 模型 / 档位 | 备选 |
| :-- | :-- | :-- | :-- |
| 开发、修复 | Codex | `gpt-6.2-sol`，常规 `high`，并发 / 迁移 / 性能敏感用 `xhigh` | pi `openai-codex/gpt-6.2-sol` 同档位 |
| 机械小改、文档 | pi | `openai-codex/gpt-6.1-terra` `high` | — |
| 方案设计、代码 / PR 审查 | agy | `gemini-4-neon-high`（更难用 `gemini-4-neon-xhigh`） | pi sol `xhigh` 只读审查 |
| 复杂方案的独立提案、对抗式讨论 | agy | `gemini-4-carbon-high`（Carbon 最高 high） | — |
| 方案、审查要 Claude 视角 | claude | `opus` + `--effort xhigh` | — |

- 调用方把自己排除在外（在 agy 里就不派给 agy）。审查尽量换模型家族：GPT 写的给 Neon / Opus 审，反之亦然。
- 不用 `gpt-6.2-astra`（贵且与 sol 差距小），`gpt-6.1-luna` 基本不用。Codex 的 `config.toml` 默认是 astra，**必须显式传模型**。
- agy 自带的 `claude-opus-5-5-*` 最高只有 high；要 Opus xhigh 走 `claude -p`。
- 项目里如有 AGENTS.md / CLAUDE.md 规定了分工、worktree 命名、审查轮数，以项目为准。

## 流程

1. **冒烟**：每个会话里，每条路线第一次派活前跑一次；出错后再跑一次。不必每单都跑。
   `printf '只回复：ok\n' > /tmp/smoke.md && scripts/run-agent.sh <agent> /tmp /tmp/smoke.md /tmp/smoke-<agent> [模型] low`
2. **写派活单文件**（仓库外，如 `/tmp/wo/<slug>.md`），用 [templates.md](references/templates.md)：开发单、审查单、咨询单。
   多行内容一律先写文件再传路径，不在命令行里拼长文本。子 Agent 看不到你的对话：只给任务本身，写全目标、范围、交付物和完成证据；
   要它读的规范、代码入口在单里列**路径**；不放密钥。
3. **隔离工作区**：开发一单一个 `git worktree add -b <branch> <path>`；审查用 `git worktree add --detach <path> <sha>`；
   盲评 / 独立咨询把材料复制到一个新的空目录，结论与答案放在它读不到的地方。
4. **启动**：`scripts/run-agent.sh <agent> <工作目录> <派活单> <输出前缀> [模型] [档位] [-- 透传参数]`。
   脚本阻塞到 Agent 退出；调用方放到后台运行（Claude Code 用 Bash 的 run_in_background），**结束本轮等完成通知，不轮询、不写盯梢脚本**。
   脚本已处理：stdin、结果与日志分开、按进程退出判完成、错误关键字与 20 分钟停滞告警、开头注明"不得转派"；停掉脚本会一并停掉 Agent。
5. **复核**：读 `<前缀>.result.md`，逐条对照派活单；`git diff --stat` 看是否越界；按项目要求重跑测试 / lint，抽看关键 diff。
   Agent 报告里"跑出的失败"是结果，要逐条判断，不等于任务失败。
6. **返工与复审**：
   - 开发返工：写返工单，**沿用同一会话**（续接方式见 [cli-notes.md](references/cli-notes.md)），保留上下文。
   - 复审 / 复核：**开新会话**，带上原派活单、上一轮问题清单和你的异议，避免被上一轮结论带偏。
7. **收尾**：不再需要的派活（被替代、用户叫停）要停掉对应的 `run-agent.sh`，不另起一个替代；清理临时 worktree 与目录。
   推送、合并、部署等对外或不可逆动作由调用方执行，并按用户授权范围来。

## 失败与切换

- 账号、额度、模型不可用（`usage limit`、`not supported` 等）：**向用户报告，并提出换哪条备选，等用户确认再换**。
  项目文档已写明的分工（例如 AGENTS.md 规定开发走 pi）视为已授权，可直接按它来。
- 不原样重试：只有原因变了（额度恢复、改了参数或派活单）才重试；同一单连续失败 3 次就停下报告。
- 没有输出或超时不能证明进程已退出：先 `ps -p <pid>` 确认，再决定停掉还是继续等。

## 并行

- 互不依赖的派活可以并行，一次最多约 4 个；每个用自己的 worktree 或目录、自己的输出前缀。
- 改同一批文件的不要并行。同一账号（如 pi 的 Plus）上的多单串行，避免一起撞额度。
- 一次启动多个时，在同一条 shell 命令里各自 `&` 后 `wait`，逐个读结果与退出码。

## 手动调用 / 特殊需求

各 CLI 的参数、给文档的几种方式、续接会话、沙盒与权限、已知坑：见 [cli-notes.md](references/cli-notes.md)。
