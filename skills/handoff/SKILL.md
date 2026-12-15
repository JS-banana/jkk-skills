---
name: handoff
description: >-
  Write a handoff file that a fresh session of any agent can resume from, or
  take over from one by checking the live state first. Use when the user asks
  to hand off or resume, e.g. "先做交接", "写个 handoff", "额度快用完了，交接一下",
  "换个会话继续", "接手", or when a new session is told to continue from a
  handoff file. Never start a handoff on your own initiative. Not for
  end-of-task reports, commit messages, or dispatching work to another agent.
license: MIT
---

# handoff：交接与接手

两种用法：用户要结束会话（上下文快满、额度快用完、换工具）时**交接**；新会话被要求按交接文件继续时**接手**。只在用户提出时做，不自行发起。

## 交接文件放哪

按顺序找：项目 AGENTS.md / CLAUDE.md 写明的位置 → 仓库里已有的交接文件（`HANDOFF.md`、`交接.md`、`handover/` 等）→ 都没有就问用户一次，并建议把位置写进 AGENTS.md，下次不用再问。交接文件常含进行中的状态和本机路径；项目约定它不入库时，确认它确实被 git 忽略。

## 交接

1. 先做完手上正在进行的那一步（一次编辑、一条命令），不留半截改动；做不完就退回上一个干净的状态，并写进交接。
2. 从现场取事实，不凭记忆：`git status`、当前分支和最新提交、是否已推送、worktree、运行中的进程和后台任务、这一轮改过的文件。
3. 整份重写交接文件，不在末尾追加。它描述现在的状态，不是流水账，过时的内容删掉。写给没看过这段对话的人：不用「上面」「刚才」这类指代，路径写全。包含：
   - **目标**：要做成什么，完成标准是什么。
   - **已定决策**：用户拍板的事项和理由，附出处（日期、原话或文档位置）。
   - **已完成**：每项附证据，如提交、验证命令和结果、文件路径。
   - **现场**：分支、未提交的改动、worktree、运行中的任务，以及怎么查看或停止它们。
   - **没做完的**，以及**已否决的路线和原因**，免得下一轮重走。
   - **下一步**：编号列出，第一步具体到能直接执行（哪个文件、哪条命令）。
   - **待用户决定的**：问题和可选做法。
4. 不写密钥和账号密码，只写它们放在哪里。没验证过的内容标明「未验证」。
5. 回给用户：交接文件的路径，加一段 3 行以内、可以直接粘贴到新会话的开场词，写明读哪个文件、从哪一步继续。

## 接手

1. 完整读交接文件，以及它列为必读的文档。
2. 核对现场：分支、提交、未提交的改动、运行中的任务是否和交接一致。不一致时以现场为准，向用户说明差异，再决定是否继续。
3. 现场一致、交接里也没有待用户决定的问题，就从「下一步」的第一步直接开始，不再问要不要继续。
4. 之后每完成一项就更新交接文件里的状态，让它随时能用于下一次接手。
