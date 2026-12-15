# 各 CLI 调用要点（实测记录）

实测环境：macOS zsh，`codex-cli 0.174.0`、`agy 1.5.27`、`pi 1.9.0`、`claude 2.1.337`（2026-12-10）。
2026-12-15 用 `--help` 复核到 `codex-cli 0.177.4`、`agy 1.5.31`、`pi 1.10.0`、`claude 2.1.346`，脚本用到的参数都还在。
CLI 升级后先用 `--help` 复核本页。`run-agent.sh` 已处理的不用手动做；本页用于手动调用、排错和接入新 Agent。

## 通用

- **提示词作为参数传入时，stdin 必须接 `/dev/null`**：Codex / pi 会把管道里的 stdin 追加进提示词，曾因此空等 4 小时。
- **完成以进程退出为准**：agy 边生成边写，输出文件非空不代表完成。
- zsh 里 `codex`、`agy` 可能被函数或 alias 包装，脚本里用 `command codex` / `command agy`。
- **续接按工作目录找会话**（pi、claude 尤其如此）：续接时在同一目录运行。
- 各家 CLI 跑工具命令时常另开进程组，所以停止要沿父子关系停整棵进程树（脚本已处理）。
- 会话和输出格式参数（`--session-id`、`--resume`、`--conversation`、`--json`、`--output-format` 等）由脚本管理，透传会被拒绝。
- 错误关键字：`usage limit`（pi 的 Plus 额度，约 2～3 小时恢复）、`not supported when using Codex with a ChatGPT account`（账号无此模型或订阅到期）。
- 不指定模型时的默认（2026-12-15）：codex 读 `~/.codex/config.toml`，当前是 `gpt-6.3-astra` + `xhigh`、沙盒 `danger-full-access`；
  pi `openai-codex/gpt-6.3-astra` + high；claude `opus` + high；agy 由模型名决定。都偏顶档，所以脚本要求显式传模型和档位。

## 冒烟

排查一条路线（登录、额度、模型名、参数）时跑，不必每次派活前都跑：真实派活遇到这类错误同样会很快失败。
用每次新建的临时目录，不要用 `/tmp` 本身：脚本会把运行期间工作目录里写过的文件都报出来。

```bash
d=$(mktemp -d) && printf '只回复：ok\n' > "$d/smoke.md" && scripts/run-agent.sh <agent> "$d" "$d/smoke.md" <模型> low
```

测脚本或 CLI 机制本身（不是测模型）时，pi 用不占 ChatGPT 额度的 `zai-coding-cn/glm-5.3-flash`。

## 接入新 Agent

回答下面 6 个问题，在 `run-agent.sh` 的 `case` 里加一个分支（并把名字加进开头的 Agent 校验），再冒烟两轮：
第一轮"只回复一个词"，第二轮 `--continue` 问"你上一轮回复的是什么"。

1. 提示词怎么进：stdin、参数还是文件？参数传入时 stdin 接 `/dev/null`。
2. 模型和档位怎么指定；列可用模型的命令。
3. 最终答复从哪取：输出文件、stdout，还是 JSON 字段。
4. 会话 ID 怎么拿到或预先指定；怎么续接。
5. 非交互下怎么给权限：只读、可写、能否联网；有没有系统沙盒。
6. 怎么关掉它自己的扩展和技能（防止转派、避开用户扩展）。

## Codex

```bash
cd <工作目录> && command codex exec -m gpt-6.2-sol -c 'model_reasoning_effort="xhigh"' --skip-git-repo-check \
  -o <out>.result.md - < wo.md > <out>.log 2>&1
cd <同一目录> && command codex exec resume <session_id> -m gpt-6.2-sol -c 'model_reasoning_effort="xhigh"' \
  --skip-git-repo-check -o <out>.result.md - < rework.md > <out>.log 2>&1
```

- 档位：`low|medium|high|xhigh|max|ultra`；各模型支持的档位和账号可用模型看 `~/.codex/models_cache.json`。
- 日志开头有 `session id:`、`model:`、`reasoning effort:`（实际生效的值），结尾有 `tokens used`；`-o` 只写最终答复；`-i <图片>` 附图。不要用 `--json`：日志变成事件流，脚本取不到会话 ID。
- 沙盒：默认沿用 config。收紧用 `--sandbox workspace-write`，额外可写目录 `--add-dir`，联网 `-c sandbox_workspace_write.network_access=true`。
  **`exec resume` 不接受 `-C`、`--sandbox`、`--add-dir`**：工作目录靠 cd，沙盒设置改用 `-c sandbox_mode="..."` 等。
- workspace-write 下装依赖、跑要联网的验证常失败（shenfo-atlas 曾额外加 `--add-dir ~/Library/pnpm --add-dir ~/Library/Caches`）；失败时由主控在沙盒外重跑。
- 账号：`codex login status`。订阅到期时报 `not supported when using Codex with a ChatGPT account`，改走 pi。

## pi

```bash
cd <工作目录> && pi -p --session-id <id> --no-extensions --no-skills \
  --model openai-codex/gpt-6.2-sol --thinking high < wo.md > <out>.result.md 2> <out>.log
```

- 档位：`off|minimal|low|medium|high|xhigh|max`；模型列表 `pi --list-models codex`。
- `--session-id <id>`：当前目录有这个会话就续接，没有就新建，所以脚本首轮就分配（只接受 ASCII，脚本用 UUID）。
  续接时找不到会话，日志里会有 `No project session found`，脚本会提示这一轮其实是新会话。
- `--no-extensions --no-skills`：避开用户扩展，也防止它转派。纯问答再加 `--no-tools --no-context-files`。
- pi 没有系统沙盒：派活单必须写明不写工作区以外、不推送、不碰 CLI 配置、不全局安装。

## agy（Antigravity）

```bash
cd <工作目录> && command agy --dangerously-skip-permissions --model gemini-4-neon-high --output-format json \
  -p "$(cat wo.md)" < /dev/null > <out>.json 2> <out>.log
# 续接：加 --conversation <conversation_id>
```

- 模型名自带档位：`gemini-4-neon-{low,medium,high,xhigh}`、`gemini-4-carbon-{low,medium,high}`、`gemini-4-hydrogen-*`；列表 `command agy models`。不带档位的模型才用 `--effort`。
- JSON 里 `response` 是答复、`conversation_id` 是会话 ID（脚本会拆成 `.result.md` 和 `.session`）。
- 派活单只能作为 `-p` 的参数传入（在 `ps` 中可见），不放密钥。
- 当前目录就是它的工作区；额外目录 `--add-dir`；超时 `--print-timeout`。
- **不要用 `--mode plan`**：只出计划并等确认，非交互下会卡住。
- agy 自带的 `claude-opus-5-5-*` 最高只有 high；要 Opus xhigh 走 `claude -p`。

## claude（Claude Code）

```bash
cd <工作目录> && claude -p --model opus --effort xhigh --session-id <uuid> < wo.md > <out>.result.md 2> <out>.log
# 续接：把 --session-id <uuid> 换成 --resume <uuid>
```

- 模型用别名（`opus`、`sonnet`）就指向最新版，不用跟版本号。档位：`low|medium|high|xhigh|max`。`--session-id` 须是 UUID，脚本用 `uuidgen` 生成。
- `-p` 下需要授权的工具会被拒：只读的方案和审查用默认即可；要它改文件加 `--permission-mode acceptEdits`（或在用户明确授权下用 `--dangerously-skip-permissions`）；工作目录外的材料用 `--add-dir`。
