#!/usr/bin/env bash
# 把一份派活单交给另一个 Agent CLI 执行，阻塞到它退出。调用方自己决定是否放到后台。
#
# 用法：run-agent.sh <codex|pi|agy|claude> <工作目录> <派活单.md> [模型] [档位] [--continue <上一轮派活单.md>] [-- 透传参数...]
#   模型留空写 ""；--continue 续接上一轮同一 Agent 的会话（须在同一工作目录）；会话与输出格式由脚本管理，不要透传。
# 产物与派活单同目录，前缀 = 派活单去掉 .md 再加 .<agent>（重跑同一单会先清掉上一次的产物）：
#   .result.md 最终答复 | .log 过程日志 | .pid "脚本pid Agent的pid" | .exit 退出码（有它=已结束） | .session 会话 ID（成功才写）
# 派活单在 .dispatch/ 目录里时，自动写一个内容为 * 的 .gitignore，记录不进 git。
# 例：  run-agent.sh codex ../repo-wt/m5a .dispatch/m5a.md gpt-6.2-sol high
#       run-agent.sh codex ../repo-wt/m5a .dispatch/m5a-r2.md gpt-6.2-sol high --continue .dispatch/m5a.md
#       run-agent.sh claude /tmp/plan-x .dispatch/plan.md opus xhigh -- --add-dir /tmp/plan-x
# 冒烟：printf '只回复：ok\n' > /tmp/smoke.md && run-agent.sh <agent> /tmp /tmp/smoke.md <模型> low
# 退出码：Agent 的退出码（取不到答复时为 1）；2 参数错误；5 在被派活的一方里调用；143 被停止。
set -uo pipefail

die() { echo "$*" >&2; exit 2; }
usage() { sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
[[ -z ${AGENT_DISPATCH_ACTIVE:-} ]] || { echo "你是被派活的执行方，不能再派活：自己完成任务，做不了的写进最终答复。" >&2; exit 5; }
(( $# >= 3 )) || usage
agent=$1 dir=$2 brief=$3; shift 3
model= effort=high prev= extra=()
[[ $# -gt 0 && $1 != -* ]] && { model=$1; shift; }
[[ $# -gt 0 && $1 != -* ]] && { effort=$1; shift; }
while (( $# )); do
  case $1 in
    --continue) [[ -n ${2:-} ]] || die "--continue 后要跟上一轮的派活单"; prev=$2; shift 2 ;;
    --) shift; extra=("$@"); break ;;
    *) die "无法识别的参数：$1（透传给 CLI 的参数放在 -- 之后）" ;;
  esac
done
for a in ${extra[@]+"${extra[@]}"}; do
  [[ $a =~ ^--(session-id|session|no-session|resume|continue|conversation|json|output-format)$ ]] && die "会话和输出格式由脚本管理，不要透传 $a"
done

[[ $agent =~ ^(codex|pi|agy|claude)$ ]] || die "未知 Agent：${agent}（可选 codex|pi|agy|claude）"
[[ -d $dir ]] || die "工作目录不存在：$dir"
[[ -f $brief && -r $brief && -s $brief ]] || die "派活单不存在、不可读或为空：$brief"
abspath() { echo "$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; }
dir=$(cd "$dir" && pwd -P) brief=$(abspath "$brief")
out=${brief%.md}.$agent records=$(dirname "$brief")
[[ $(basename "$records") == .dispatch && ! -e $records/.gitignore ]] && echo '*' > "$records/.gitignore"

if read -r old _ < "$out.pid" 2>/dev/null && [[ ! -e $out.exit ]] && ps -o command= -p "$old" 2>/dev/null | grep -q run-agent.sh; then
  die "这一单正在运行（脚本 pid=${old}），不要重复启动；要停就 kill $old"
fi
session=
if [[ -n $prev ]]; then
  session=$(cat "$(abspath "${prev%.md}").$agent.session" 2>/dev/null)
  [[ -n $session ]] || die "找不到上一轮的会话 ID：${prev%.md}.$agent.session（上一轮没成功，或不是同一个 Agent）"
fi
rm -f "$out".{result.md,json,log,pid,exit,session}

# 被派活的一方也可能装了本 skill（Codex 会自动加载 ~/.agents/skills）：提示词开头说清角色，环境变量让本脚本直接拒绝。
prompt=$(mktemp -t dispatch-prompt) || die "无法创建临时文件"
{ printf '%s\n\n' '[派活说明] 你是被派活的执行方。只完成下面的任务，不要再把任务转派给其他 Agent 或 CLI；所有回报写进最终答复。'
  cat "$brief"; } > "$prompt" || { rm -f "$prompt"; die "读取派活单失败：$brief"; }
export AGENT_DISPATCH_ACTIVE=1
cd "$dir" || die "进不去工作目录：$dir"
is_git=$(git rev-parse --is-inside-work-tree 2>/dev/null)
head_before=$(git rev-parse HEAD 2>/dev/null)
status_before=$(git status --porcelain -uall 2>/dev/null) diff_before=$(git diff HEAD 2>/dev/null | shasum)
orphans_before=$(pgrep -P 1 | sort)

pid= spid=
tree() { local c; for c in $(pgrep -P "$1"); do tree "$c"; done; echo "$1"; }

# 停止与正常结束共用的收尾：取会话 ID 与答复、报告遗留进程和工作区变化，最后写 .exit。
finish() {
  local code=$1 s
  rm -f "$prompt"
  case $agent in
    pi)
      [[ -n $prev ]] && grep -q 'No project session found' "$out.log" 2>/dev/null \
        && echo "⚠ pi 没找到上一轮的会话，这一轮是新会话，缺少上一轮的上下文"
      ;;
    codex)
      s=$(sed -n 's/^session id: //p' "$out.log" 2>/dev/null | head -1); [[ -n $s ]] && session=$s
      # 显式传了模型和档位仍核对：config.toml 的默认值会变，日志头部是实际生效的。
      echo "Codex 实际：$(grep -m 2 -E '^(model|reasoning effort): ' "$out.log" 2>/dev/null | tr '\n' ' ')本轮 tokens：$(grep -A1 -i '^tokens used' "$out.log" 2>/dev/null | tail -1 | tr -d ' ,')"
      ;;
    agy)
      if (( code != 143 )); then
        s=$(python3 -I - "$out.json" "$out.result.md" <<'PY'
import json, sys
src, res = sys.argv[1:3]
try:
    raw = open(src, encoding="utf-8", errors="replace").read()
except OSError:
    sys.exit("agy 没有输出")
data, i = None, raw.find("{")
while i != -1 and data is None:
    try:
        data, _ = json.JSONDecoder().raw_decode(raw, i)
    except ValueError:
        i = raw.find("{", i + 1)
if not isinstance(data, dict) or not str(data.get("response") or "").strip():
    sys.exit("agy 没给出答复：" + str((data or {}).get("error") or raw[-300:]).strip())
open(res, "w", encoding="utf-8").write(str(data["response"]))
print(data.get("conversation_id") or "")
PY
        ) || { (( code == 0 )) && code=1; }
        [[ -n $s ]] && session=$s
      fi
      ;;
  esac
  [[ $code == 0 && -n $session ]] && echo "$session" > "$out.session"

  # 对方留在后台的进程（忘关的 dev server 等）会被 launchd 收养。运行期间新出现、工作目录在派活目录内的只能算嫌疑：
  # 并行派活、用户自己的进程也可能符合，所以只报告，由主控确认后再停。
  for p in $(comm -13 <(echo "$orphans_before") <(pgrep -P 1 | sort)); do
    s=$(lsof -a -p "$p" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p')
    [[ $s == "$dir" || $s == "$dir"/* ]] && echo "⚠ 可能是对方留在后台的进程，确认后再停：$(ps -o pid=,command= -p "$p" | cut -c1-100)"
  done

  if [[ -n $is_git ]]; then
    local head_after status_after
    head_after=$(git rev-parse HEAD 2>/dev/null) status_after=$(git status --porcelain -uall 2>/dev/null)
    [[ $head_after != "$head_before" ]] && echo "工作区有新提交：${head_before:0:8} → ${head_after:0:8}（$(git rev-list --count "$head_before..$head_after" 2>/dev/null) 个）"
    if [[ $status_after != "$status_before" || $(git diff HEAD 2>/dev/null | shasum) != "$diff_before" ]]; then
      echo "工作区有未提交的变化（只读单不该有）："
      comm -3 <(echo "$status_before" | sort) <(echo "$status_after" | sort) | head -10
      [[ $status_after == "$status_before" ]] && echo "  （已有改动的文件内容又被改过）"
    fi
  else
    echo "工作目录不是 git 仓库，没有检查文件变化"
  fi

  echo "$code" > "$out.exit"
  echo "结束，退出码 $code"
  if [[ -s $out.result.md ]]; then tail -c 1200 "$out.result.md"; echo; else echo "⚠ 没有最终输出，日志末尾："; tail -n 20 "$out.log" 2>/dev/null; fi
  return "$code"
}

# 停止时沿父子关系停掉整棵进程树：各家 CLI 跑工具命令时常另开进程组，按进程组停会漏。
stop() {
  trap '' TERM INT HUP
  local pids
  if [[ -n $pid ]]; then pids=$(tree "$pid"); kill -TERM $pids 2>/dev/null; sleep 2; kill -KILL $pids 2>/dev/null; fi
  [[ -n $spid ]] && kill "$spid" 2>/dev/null
  echo "已停止 ${agent}${pid:+（pid=${pid}）}及其子进程"
  finish 143; exit 143
}
trap stop TERM INT HUP

# 提示词一律从 stdin 进（不出现在 ps 里，也没有长度上限）；只有 agy 必须作为参数传。
case $agent in
  codex)
    # exec resume 不接受 -C/--sandbox/--add-dir：工作目录靠 cd，沙盒设置用 -c 传。
    args=(exec); [[ -n $session ]] && args+=(resume "$session")
    command codex "${args[@]}" -m "${model:-gpt-6.2-sol}" -c "model_reasoning_effort=\"$effort\"" --skip-git-repo-check \
      -o "$out.result.md" ${extra[@]+"${extra[@]}"} - < "$prompt" > "$out.log" 2>&1 &
    ;;
  pi)
    # --session-id：当前目录有这个会话就续接，没有就新建，所以首轮就分配；ID 只能是 ASCII，用 UUID。
    [[ -n $session ]] || session=$(uuidgen | tr 'A-Z' 'a-z')
    pi -p --session-id "$session" --no-extensions --no-skills --model "${model:-openai-codex/gpt-6.2-sol}" \
      --thinking "$effort" ${extra[@]+"${extra[@]}"} < "$prompt" > "$out.result.md" 2> "$out.log" &
    ;;
  claude)
    if [[ -n $session ]]; then resume=(--resume "$session"); else session=$(uuidgen | tr 'A-Z' 'a-z'); resume=(--session-id "$session"); fi
    claude -p --model "${model:-opus}" --effort "$effort" "${resume[@]}" ${extra[@]+"${extra[@]}"} \
      < "$prompt" > "$out.result.md" 2> "$out.log" &
    ;;
  agy)
    # 档位通常编码在模型名里（gemini-4-neon-high）；模型名不带档位时才传 --effort。答复和会话 ID 从 JSON 里取。
    m=${model:-gemini-4-neon-high} conv=()
    [[ -n $session ]] && conv+=(--conversation "$session")
    [[ $m =~ -(low|medium|high|xhigh|max)$ ]] && effort="见模型名" || conv+=(--effort "$effort")
    command agy --dangerously-skip-permissions --model "$m" --output-format json ${conv[@]+"${conv[@]}"} \
      ${extra[@]+"${extra[@]}"} -p "$(cat "$prompt")" < /dev/null > "$out.json" 2> "$out.log" &
    ;;
esac
pid=$!
echo "$$ $pid" > "$out.pid"
echo "已启动 ${agent}（脚本 pid=$$，Agent pid=${pid}，模型 ${model:-默认}，档位 ${effort}${prev:+，续接 $session}），记录在 ${out}.*"

# 看门狗：只以进程退出判定完成（agy 边生成边写）；错误关键字报一次；工作区和各产物 20 分钟不动报停滞。
errs='usage limit|not supported|unauthorized|quota|rate limit|not logged in'
stamp() { { git status --porcelain; ls -l "$out".*; } 2>/dev/null | shasum; }
prev_stamp=$(stamp) idle=0 warned=0
while kill -0 "$pid" 2>/dev/null; do
  sleep 30 & spid=$!; wait "$spid"; spid=
  if (( !warned )) && grep -q -i -E "$errs" "$out.log" 2>/dev/null; then
    warned=1; echo "⚠ 日志出现错误关键字（也可能只是对方读到的内容）："; grep -i -m 3 -E "$errs" "$out.log" | cut -c1-160
  fi
  now=$(stamp)
  if [[ $now == "$prev_stamp" ]]; then idle=$((idle + 1)); else idle=0; prev_stamp=$now; fi
  (( idle == 40 )) && echo "⚠ 20 分钟无进展，检查是否卡住：$out.log"
done
wait "$pid"
finish $?
