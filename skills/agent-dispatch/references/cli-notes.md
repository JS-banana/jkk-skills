# 各 CLI 调用要点（实测记录）

实测环境：macOS zsh，`codex-cli 0.173.0`、`agy 1.5.23`、`pi 1.7.0`、`claude 2.1.333`（2026-12-04）。
CLI 升级后先用 `--help` 复核本页。

## 通用规则

- **提示词作为参数传入时，stdin 必须接 `/dev/null`**。Codex 的 help 原文："If stdin is piped and a prompt is also provided, stdin is appended as a `<stdin>` block"；实战中 Codex / pi 因此空等了 4 小时。
- **完成以进程退出为准**。agy 边生成边写输出文件，文件非空不代表完成。
- zsh 里 `codex`、`agy` 可能被函数或 alias 包装，脚本里用 `command codex` / `command agy` 直接调二进制。
- 错误关键字：`usage limit`（pi Plus 额度，约 2～3 小时恢复）、`not supported when using Codex with a ChatGPT account`（账号无此模型）。

## 把派活单 / 文档交给 Agent 的方式

| 方式 | codex | pi | claude | agy |
| :-- | :-- | :-- | :-- | :-- |
| stdin 传整份 | `exec ... - < wo.md` ✅ | `-p < wo.md` ✅ | `-p < wo.md` ✅ | ❌ `-p` 必须带参数（不带直接 exit 2） |
| 参数传整份 | `"$(cat wo.md)" < /dev/null` ✅ | `"$(cat wo.md)" < /dev/null` ✅ | ✅ | `-p "$(cat wo.md)" < /dev/null` ✅ |
| 文件引用 | — | `@wo.md` ✅，可再跟一句话：`@wo.md "照做"` | — | — |
| 短提示 + 路径，让它自己读 | 路径须在 `-C` 或 `--add-dir` 下 | ✅ | 可加 `--add-dir` | 可加 `--add-dir` |
| 追加系统提示词（长期约束） | — | `--append-system-prompt <文本或文件>` | `--append-system-prompt-file` | — |

推荐：派活单整份从 stdin 传入（脚本即如此；agy 只能走参数）。argv 在 `ps` 里对本机其他进程可见，stdin 不会，也没有长度上限。
单内"先读"列出规范和代码的路径，由 Agent 自己读。

## Codex

```bash
command codex exec -m gpt-6.2-sol -c 'model_reasoning_effort="xhigh"' --skip-git-repo-check \
  -C <worktree> -o <out>.result.md - < wo.md > <out>.log 2>&1
```

- `-o` 只写最终答复；`--json` 输出事件流；`-i <图片>` 附图。
- 沙盒：默认沿用 config（曾见 `sandbox: danger-full-access`）；收紧用 `--sandbox workspace-write`，额外可写目录 `--add-dir`。
- 返工续接：`command codex exec resume <thread_id> - < rework.md`（thread_id 在日志开头）。
- 账号：`codex login status`；当前账号可用的模型看 `~/.codex/models_cache.json`。订阅到期时请求 sol 会报 `not supported when using Codex with a ChatGPT account`，改走 pi。terra 在 ChatGPT 账号的 Codex 上不可用，走 pi。

## pi

```bash
pi -p --no-session --no-extensions --no-skills \
  --model openai-codex/gpt-6.2-sol --thinking high < wo.md > <out>.result.md 2> <out>.log
```

- 档位：`off|minimal|low|medium|high|xhigh|max`；模型列表 `pi --list-models codex`。
- 输入：参数、stdin、`@文件` 都可用（2026-12-04 实测）。stdin 是管道又给了参数时，pi 会把 stdin 内容一并读入，所以参数传入时同样要 `< /dev/null`。
- 测试 CLI 机制本身（不是测模型）时，可用不占 ChatGPT 额度的模型，如 `zai-coding-cn/glm-5.3-flash`。
- `--no-extensions --no-skills`：避开用户扩展，也防止它再转派。纯问答再加 `--no-tools --no-context-files`。
- 返工续接：把 `--no-session` 换成 `--session-id <固定 id>`，在**同一目录**再跑（脚本检测到 `--session*` 会自动去掉 `--no-session`）。
- pi 没有系统沙盒：派活单必须写明不得写工作区以外、不推送、不碰 CLI 配置、不全局安装。

## agy（Antigravity）

```bash
cd <隔离目录> && command agy --dangerously-skip-permissions --model gemini-4-neon-high \
  -p "$(cat wo.md)" < /dev/null > <out>.result.md 2> <out>.log
```

- 模型名自带档位：`gemini-4-neon-{low,medium,high,xhigh}`、`gemini-4-carbon-{low,medium,high}`；列表 `command agy models`。
- 派活单只能作为 `-p` 的参数传入（在 `ps` 中可见），不要放密钥。
- 当前目录就是它的工作区；额外目录 `--add-dir`。结构化输出：`--output-format json`、`--json-schema <schema 或文件>`；超时 `--print-timeout`。
- **不要用 `--mode plan`**：只出计划并等待确认，非交互下会卡住。
- 盲评 / 独立咨询：材料复制到新空目录，单里写"只读本目录的 pack.md，不读其他文件，不联网"；只给中立事实，不给调用方的结论；调用方先封存自己的草案再看结果。

## claude（Claude Code）

```bash
claude -p --model opus --effort xhigh < wo.md > <out>.result.md 2> <out>.log
```

- 档位：`low|medium|high|xhigh|max`。`-p` 下需要授权的工具会被拒；只读方案 / 审查用默认即可，
  要它改文件加 `--permission-mode acceptEdits`（或明确授权下的 `--dangerously-skip-permissions`），额外目录 `--add-dir`。
- `--output-format json` 可拿到 session_id，返工用 `--resume <session_id>`。
- 在 Claude Code 里要的只是一个 Claude 子任务时，优先用内置的子代理，不必起 `claude -p`。
