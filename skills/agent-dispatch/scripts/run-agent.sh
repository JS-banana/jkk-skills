#!/usr/bin/env bash
# 把一份派活单交给另一个 Agent CLI 执行，阻塞到它退出。调用方自己决定是否放到后台。
#
# 用法：run-agent.sh <codex|pi|agy|claude> <工作目录> <派活单.md> [模型] [档位] [--continue <上一轮派活单.md>] [-- 透传参数...]
#   模型留空写 ""；--continue 续接上一轮同一 Agent 的会话（须在同一工作目录）。
# 产物与派活单同目录，前缀 = 派活单去掉 .md 再加 .<agent>：
#   .result.md 最终答复 | .log 过程日志 | .pid 进程号 | .exit 退出码（有它=已结束） | .session 会话 ID | .json agy 原始输出
# 派活单在 .dispatch/ 目录里时，自动写一个内容为 * 的 .gitignore，记录不进 git。
# 例：  run-agent.sh codex ../repo-wt/m5a .dispatch/m5a.md gpt-6.2-sol high
#       run-agent.sh codex ../repo-wt/m5a .dispatch/m5a-r2.md gpt-6.2-sol high --continue .dispatch/m5a.md
#       run-agent.sh claude /tmp/plan-x .dispatch/plan.md opus xhigh -- --add-dir /tmp/plan-x
# 冒烟：printf '只回复：ok\n' > /tmp/smoke.md && run-agent.sh <agent> /tmp /tmp/smoke.md [模型] low
# 退出码：Agent 自己的退出码；2 参数错误；5 在被派活的一方里调用；143 被停止。
set -uo pipefail

usage() { sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
if [[ -n ${AGENT_DISPATCH_ACTIVE:-} ]]; then
  echo "你是被派活的执行方，不能再派活：自己完成任务，做不了的写进最终答复。" >&2; exit 5
fi
(( $# >= 3 )) || usage
agent=$1 dir=$2 brief=$3; shift 3
model= effort=high prev=
[[ $# -gt 0 && $1 != -* ]] && { model=$1; shift; }
[[ $# -gt 0 && $1 != -* ]] && { effort=$1; shift; }
[[ $# -gt 1 && $1 == --continue ]] && { prev=$2; shift 2; }
[[ $# -gt 0 && $1 == -- ]] && shift
extra=("$@")

[[ $agent =~ ^(codex|pi|agy|claude)$ ]] || { echo "未知 Agent：${agent}（可选 codex|pi|agy|claude）" >&2; exit 2; }
[[ -d $dir ]] || { echo "工作目录不存在：$dir" >&2; exit 2; }
[[ -s $brief ]] || { echo "派活单不存在或为空：$brief" >&2; exit 2; }
abspath() { echo "$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; }
dir=$(cd "$dir" && pwd -P) brief=$(abspath "$brief")
out=${brief%.md}.$agent
records=$(dirname "$brief")
[[ $(basename "$records") == .dispatch && ! -e $records/.gitignore ]] && echo '*' > "$records/.gitignore"

session=
if [[ -n $prev ]]; then
  session=$(cat "$(abspath "${prev%.md}").$agent.session" 2>/dev/null)
  [[ -n $session ]] || { echo "找不到上一轮的会话 ID：${prev%.md}.$agent.session" >&2; exit 2; }
fi

# 被派活的一方也可能装了本 skill（Codex 会自动加载 ~/.agents/skills）：提示词开头说清角色，环境变量让本脚本直接拒绝。
prompt=$(mktemp -t dispatch-prompt)
{ printf '%s\n\n' '[派活说明] 你是被派活的执行方。只完成下面的任务，不要再把任务转派给其他 Agent 或 CLI；所有回报写进最终答复。'
  cat "$brief"; } > "$prompt"
export AGENT_DISPATCH_ACTIVE=1
cd "$dir" || exit 2
head_before=$(git rev-parse HEAD 2>/dev/null) status_before=$(git status --porcelain 2>/dev/null)
orphans_before=$(pgrep -P 1 | sort)
rm -f "$out.exit"

# 提示词一律从 stdin 进（不出现在 ps 里，也没有长度上限）；只有 agy 必须作为参数传。
case $agent in
  codex)
    # exec resume 不接受 -C/--sandbox/--add-dir：工作目录靠 cd，沙盒设置用 -c 传。
    args=(exec); [[ -n $session ]] && args+=(resume "$session")
    command codex "${args[@]}" -m "${model:-gpt-6.2-sol}" -c "model_reasoning_effort=\"$effort\"" --skip-git-repo-check \
      -o "$out.result.md" ${extra[@]+"${extra[@]}"} - < "$prompt" > "$out.log" 2>&1 &
    ;;
  pi)
    # --session-id：当前目录有这个会话就续接，没有就新建；首轮就分配，返工才能接上。
    [[ -n $session ]] || session="$(basename "$out")-$(date +%m%d%H%M%S)"
    pi -p --session-id "$session" --no-extensions --no-skills --model "${model:-openai-codex/gpt-6.2-sol}" \
      --thinking "$effort" ${extra[@]+"${extra[@]}"} < "$prompt" > "$out.result.md" 2> "$out.log" &
    ;;
  claude)
    if [[ -n $session ]]; then resume=(--resume "$session"); else session=$(uuidgen | tr 'A-Z' 'a-z'); resume=(--session-id "$session"); fi
    claude -p --model "${model:-opus}" --effort "$effort" "${resume[@]}" ${extra[@]+"${extra[@]}"} \
      < "$prompt" > "$out.result.md" 2> "$out.log" &
    ;;
  agy)
    # 档位通常编码在模型名里（gemini-4-neon-high）；模型名不带档位时才传 --effort。JSON 输出里取答复和会话 ID。
    m=${model:-gemini-4-neon-high} conv=()
    [[ -n $session ]] && conv+=(--conversation "$session")
    [[ $m =~ -(low|medium|high|xhigh|max)$ ]] && effort="见模型名" || conv+=(--effort "$effort")
    command agy --dangerously-skip-permissions --model "$m" --output-format json ${conv[@]+"${conv[@]}"} \
      ${extra[@]+"${extra[@]}"} -p "$(cat "$prompt")" < /dev/null > "$out.json" 2> "$out.log" &
    ;;
esac
pid=$!
echo "$pid" > "$out.pid"
[[ -n $session ]] && echo "$session" > "$out.session"
spid=
# 停止时沿父子关系停掉整棵进程树：各家 CLI 跑工具命令时常另开进程组，按进程组杀会漏。
tree() { local c; for c in $(pgrep -P "$1"); do tree "$c"; done; echo "$1"; }
stop() {
  local pids; pids=$(tree "$pid")
  kill -TERM $pids 2>/dev/null; sleep 2; kill -KILL $pids 2>/dev/null
  [[ -n $spid ]] && kill "$spid" 2>/dev/null
  echo 143 > "$out.exit"; rm -f "$prompt"
  echo "已停止 ${agent}（pid=${pid}）及其子进程"; exit 143
}
trap stop TERM INT HUP
echo "已启动 ${agent}（pid=${pid}，模型 ${model:-默认}，档位 ${effort}${prev:+，续接 $session}），记录在 ${out}.*"

# 看门狗：只以进程退出判定完成（agy 边生成边写）；错误关键字报一次；工作区和各产物 20 分钟不动报停滞。
errs='usage limit|not supported|unauthorized|quota|rate limit|not logged in'
stamp() { { git status --porcelain; ls -l "$out".*; } 2>/dev/null | shasum; }
prev_stamp=$(stamp) idle=0 warned=0
while kill -0 "$pid" 2>/dev/null; do
  sleep 30 & spid=$!; wait "$spid"; spid=
  if (( !warned )) && grep -q -i -E "$errs" "$out.log" 2>/dev/null; then
    warned=1; echo "⚠ 日志出现错误关键字："; grep -i -m 3 -E "$errs" "$out.log"
  fi
  now=$(stamp)
  if [[ $now == "$prev_stamp" ]]; then idle=$((idle + 1)); else idle=0; prev_stamp=$now; fi
  (( idle == 40 )) && echo "⚠ 20 分钟无进展，检查是否卡住：$out.log"
done
wait "$pid"; code=$?
rm -f "$prompt"

# Agent 退出后，它留在后台的进程（忘关的 dev server 等）会被 launchd 收养。运行期间新出现的孤儿进程、
# 且工作目录在派活目录内的，就是它留下的：连同其子进程一起结束并列出。
for p in $(comm -13 <(echo "$orphans_before") <(pgrep -P 1 | sort)); do
  cwd=$(lsof -a -p "$p" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p')
  [[ $cwd == "$dir" || $cwd == "$dir"/* ]] || continue
  echo "⚠ Agent 留在后台的进程已结束：$(ps -o pid=,command= -p "$p" | cut -c1-100)"
  kill -TERM $(tree "$p") 2>/dev/null
done
case $agent in
  codex)
    s=$(sed -n 's/^session id: //p' "$out.log" | head -1); [[ -n $s ]] && session=$s
    # 显式传了模型和档位仍核对一次：config.toml 的默认值会变，日志头部是实际生效的。
    echo "Codex 实际：$(grep -m 2 -E '^(model|reasoning effort): ' "$out.log" | tr '\n' ' ')本轮 tokens：$(grep -A1 -i '^tokens used' "$out.log" | tail -1 | tr -d ' ,')"
    ;;
  agy)
    python3 -I - "$out.json" "$out.result.md" "$out.session" <<'PY'
import json, sys
src, res, ses = sys.argv[1:4]
raw = open(src, encoding="utf-8", errors="replace").read()
try:
    data = json.loads(raw[raw.index("{"):])
except ValueError:
    data = {}
answer = data.get("response") or data.get("error") or raw
open(res, "w", encoding="utf-8").write(str(answer))
if data.get("conversation_id"):
    open(ses, "w", encoding="utf-8").write(f"{data['conversation_id']}\n")
PY
    session=$(cat "$out.session" 2>/dev/null)
    ;;
esac
[[ -n $session ]] && echo "$session" > "$out.session"
echo "$code" > "$out.exit"

head_after=$(git rev-parse HEAD 2>/dev/null)
if [[ -n $head_before && $head_after != "$head_before" ]]; then
  echo "工作区有新提交：${head_before:0:8} → ${head_after:0:8}（$(git rev-list --count "$head_before..$head_after" 2>/dev/null) 个）"
fi
changed=$(comm -13 <(echo "$status_before" | sort) <(git status --porcelain 2>/dev/null | sort))
[[ -n $changed ]] && echo "工作区新增未提交变化（只读单不该有）：" && echo "$changed" | head -10

echo "结束，退出码 $code"
if [[ -s $out.result.md ]]; then tail -c 1200 "$out.result.md"; echo; else echo "⚠ 没有最终输出，日志末尾："; tail -n 20 "$out.log"; fi
exit "$code"
