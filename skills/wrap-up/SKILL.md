---
name: wrap-up
description: >-
  Manual-only wrap-up for finished work: commit by scope, push and open a PR or
  merge as the project allows, sync the local default branch, clean up
  branches, worktrees, temp files and processes, confirm CI passed and the
  release really came out, refresh AGENTS.md if the work outdated it, and
  report. Use only when the user explicitly invokes $wrap-up (or /wrap-up). Do
  not use for mid-task commits, session handoffs, or deployments.
license: MIT
disable-model-invocation: true
---

# wrap-up：收尾

把一块已经完成的工作收干净。按下面的顺序做，每一步看到结果再走下一步；任何一步失败就停下，报告卡在哪里。

## 授权

推送、开 PR、合入、发版都是对外操作，按项目 AGENTS.md 写明的授权来。没写明的，做到推送之前停下，列出接下来要执行的命令，等用户确认；用户调用时说了「合入」「发版」等，就按说的范围执行。不强推，不用 `--force` 删分支或 worktree，不跳过钩子和检查。没有远端或项目不走 PR 的，跳过对应步骤，在汇报里说明。

## 步骤

1. **盘点**：`git status`、当前分支、和远端的差距、worktree、stash、这次工作启动的进程（开发服务器、监听任务）和临时文件。不属于这次工作的改动不碰，分不清归属的先问。
2. **分范围提交**：按目的分组，一组一个提交，沿用仓库最近提交的格式（看 `git log`）。不提交密钥、本机配置和运行产物。提交前跑项目规定的格式化、lint 和测试，失败就停下报告，不绕过。
3. **推送、PR 或合入**：按授权执行。PR 写清做了什么、怎么验证的。
4. **同步本地**：合入后切回默认分支，`git pull --ff-only`，确认合入的提交已经在本地。
5. **清理**：删掉已合入的本地分支（`git branch -d`）和项目要求删除的远端分支；移除这次用过的 worktree（`git worktree remove`）；删掉这次产生的临时文件，停掉这次启动的进程。git 拒绝时报告原因，不加 `--force`。
6. **核对产出**：确认 CI 真的跑完并通过（如 `gh run list`、`gh run watch`）。项目合入后会发版的，确认版本真的出来了：tag、release 或包的新版本能查到（如 `gh release view`、包管理器查询），不能只看流水线被触发。发版要手动触发的，直接说明，并问是否现在发。
7. **同步上下文**：这次改动让 AGENTS.md 里的命令、目录、流程或规则过时了，就把相关部分按现状整体改写，并列出改了什么。
8. **汇报**：分三段：做了什么和验证证据；没做或没验证的；需要用户做或决定的。附上当前状态：分支、提交、是否已推送、合入和发版、CI 结果链接、还在运行的东西。
