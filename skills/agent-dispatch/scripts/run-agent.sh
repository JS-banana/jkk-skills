#!/usr/bin/env bash
# 把一份派活单交给另一个 Agent CLI 执行，阻塞到它退出。调用方自己决定是否放到后台。
#
# 用法：run-agent.sh <codex|pi|agy|claude> <工作目录> <派活单.md> <模型> <档位> [--continue <上一轮派活单.md>] [--timeout <分钟>] [-- 透传参数...]
#   模型和档位必填（各 CLI 的默认多是顶档）；agy 的模型名带档位（gemini-4-neon-high）时，档位参数被忽略。
#   --continue 续接上一轮同一 Agent 的会话，须在同一工作目录；--timeout 默认 180 分钟，到点停掉对方。会话与输出格式参数不要透传。
# 产物与派活单同目录，前缀 = 派活单去掉 .md 再加 .<agent>（重跑同一单会先清掉上一次的产物）：
#   .result.md 最终答复 | .log 过程日志 | .pid "脚本pid Agent的pid" | .exit 退出码（有它=已结束） | .session 会话 ID 与工作目录（成功才写）
# 派活单在 .dispatch/ 目录里时，自动写一个内容为 * 的 .gitignore，记录不进 git。
# 例：  run-agent.sh codex ../repo-wt/m5a .dispatch/m5a.md gpt-6.2-sol high
#       run-agent.sh codex ../repo-wt/m5a .dispatch/m5a-r2.md gpt-6.2-sol high --continue .dispatch/m5a.md
#       run-agent.sh claude /tmp/plan-x .dispatch/plan.md opus xhigh
# 退出码：Agent 的退出码（正常退出却没有答复时为 1）；2 参数错误；5 在被派活的一方里调用；124 超时被停；143 被停止。
#
# 维护：变量后面紧跟中文要写成 ${var}，macOS 的 bash 会把中文的字节当成变量名的一部分，set -u 下直接报错退出。
set -uo pipefail

die() { echo "$*" >&2; exit 2; }
usage() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
[[ -z ${AGENT_DISPATCH_ACTIVE:-} ]] || { echo "你是被派活的执行方，不能再派活：自己完成任务，做不了的写进最终答复。" >&2; exit 5; }
(( $# >= 5 )) || usage
agent=$1 dir=$2 brief=$3 model=$4 effort=$5; shift 5
[[ -n $model && -n $effort ]] || die "模型和档位都要显式给出：各 CLI 不指定时的默认多是顶档"
prev= limit=180 extra=()
while (( $# )); do
  case $1 in
    --continue) [[ -n ${2:-} ]] || die "--continue 后要跟上一轮的派活单"; prev=$2; shift 2 ;;
    --timeout) [[ ${2:-} =~ ^[1-9][0-9]*$ ]] || die "--timeout 后要跟分钟数"; limit=$2; shift 2 ;;
    --) shift; extra=("$@"); break ;;
    *) die "无法识别的参数：$1（透传给 CLI 的参数放在 -- 之后）" ;;
  esac
done
for a in ${extra[@]+"${extra[@]}"}; do
  [[ $a =~ ^--(session|no-session|resume|continue|conversation|json|output-format|mode)([-=].*)?$ ]] \
    && die "会话和输出格式由脚本管理，不要透传 $a"
done

[[ $agent =~ ^(codex|pi|agy|claude)$ ]] || die "未知 Agent：${agent}（可选 codex|pi|agy|claude）"
[[ -d $dir ]] || die "工作目录不存在：$dir"
[[ -f $brief && -r $brief && -s $brief ]] || die "派活单不存在、不可读或为空：$brief"
abspath() { echo "$(cd "$(dirname "$1")" && pwd -P)/$(basename "$1")"; }
dir=$(cd "$dir" && pwd -P) brief=$(abspath "$brief")
out=${brief%.md}.$agent records=$(dirname "$brief")
[[ $(basename "$records") == .dispatch && ! -e $records/.gitignore ]] && echo '*' > "$records/.gitignore"

# 上一次还没结束（脚本或 Agent 仍在，且命令行对得上）就拒绝。
if [[ ! -e $out.exit && -r $out.pid ]] && read -r old oldagent < "$out.pid"; then
  ps -o command= -p "$old" 2>/dev/null | grep -qF "$(basename "$brief")" \
    && die "这一单正在运行（脚本 pid=${old}），不要重复启动；要停就 kill $old"
  ps -o command= -p "${oldagent:-0}" 2>/dev/null | grep -qw -- "$agent" \
    && die "上一次的 ${agent}（pid=${oldagent}）还在运行而脚本已不在：确认是这一单就停掉它；不是就删掉 $out.pid 再重跑"
fi
# 先读出续接要用的会话，再清掉这一单上一次的产物（即使下面校验失败也要清，免得把旧结果当成这次的）。
session= sdir= sfile=
if [[ -n $prev ]]; then
  sfile=$(abspath "${prev%.md}").$agent.session
  [[ -r $sfile ]] && { read -r session; read -r sdir; } < "$sfile"
fi
rm -f "$out".{result.md,json,log,pid,exit,session}
[[ -z $prev || -n $session ]] || die "找不到上一轮的会话 ID：${sfile}（上一轮没成功，或不是同一个 Agent）"
# 各 CLI 按工作目录找会话：换了目录续接，pi 会悄悄开新会话、claude 会找不到，所以在这里就拒绝。
[[ -z $sdir || $sdir == "$dir" ]] || die "上一轮在 ${sdir} 运行，续接要在同一工作目录"

# 被派活的一方也可能装了本 skill：提示词开头说清角色，环境变量让本脚本直接拒绝。
# 提示词文件同时是"运行开始"的时间标记，收尾时用它找运行期间写过的文件。
prompt=$(mktemp -t dispatch-prompt) || die "无法创建临时文件"
{ printf '%s\n\n' '[派活说明] 你是被派活的执行方。只完成下面的任务，不要再把任务转派给其他 Agent 或 CLI；所有回报写进最终答复。'
  cat "$brief"; } > "$prompt" || { rm -f "$prompt"; die "读取派活单失败：$brief"; }
export AGENT_DISPATCH_ACTIVE=1
cd "$dir" || die "进不去工作目录：$dir"
head_before=$(git rev-parse HEAD 2>/dev/null)
dhash() { { git diff; git diff --cached; } 2>/dev/null | shasum; }
status_before=$(git status --porcelain -uall 2>/dev/null) diff_before=$(dhash)
orphans_before=$(pgrep -P 1 | sort)

errs='usage limit|not supported|unauthorized|quota|rate limit|not logged in'
pid= spid= stopped=
tree() { local c; for c in $(pgrep -P "$1"); do tree "$c"; done; echo "$1"; }

# 停止与正常结束共用的收尾：取会话 ID 与答复、报告工作区变化和遗留进程，最后写 .exit。
finish() {
  local code=$1 s written
  trap '' TERM INT HUP
  case $agent in
    pi)
      [[ -n $prev ]] && grep -q 'No project session found' "$out.log" 2>/dev/null \
        && echo "⚠ pi 没找到上一轮的会话，这一轮是新会话，缺少上一轮的上下文"
      ;;
    codex)
      s=$(sed -n 's/^session id: //p' "$out.log" 2>/dev/null | head -1); [[ -n $s ]] && session=$s
      # 显式传了模型和档位仍核对：日志头部是实际生效的值。
      echo "Codex 实际：$(grep -m 2 -E '^(model|reasoning effort): ' "$out.log" 2>/dev/null | tr '\n' ' ')本轮 tokens：$(grep -A1 -i '^tokens used' "$out.log" 2>/dev/null | tail -1 | tr -d ' ,')"
      ;;
    agy)
      # 答复和会话 ID 在 stdout 的 JSON 里；被停掉时 JSON 不完整，不解析。
      if [[ -z $stopped ]]; then
        s=$(python3 -I - "$out.json" "$out.result.md" <<'PY'
import json, sys
src, res = sys.argv[1:3]
try:
    raw = open(src, encoding="utf-8", errors="replace").read()
except OSError:
    sys.exit("agy 没有输出")
try:
    data = json.loads(raw)
except ValueError:
    sys.exit("agy 的输出不是完整的 JSON，原样保留在 .json 里：" + raw[-300:].strip())
if not isinstance(data, dict) or not str(data.get("response") or "").strip():
    sys.exit("agy 没给出答复：" + str(data.get("error") if isinstance(data, dict) else data)[:300])
open(res, "w", encoding="utf-8").write(str(data["response"]))
print(data.get("conversation_id") or "")
PY
        )
        [[ -n $s ]] && session=$s
      fi
      ;;
  esac
  [[ $code == 0 && ! -s $out.result.md ]] && { echo "⚠ 对方正常退出，但没有给出答复"; code=1; }
  [[ $code == 0 && -n $session ]] && printf '%s\n%s\n' "$session" "$dir" > "$out.session"
  [[ $code != 0 && -z $stopped ]] && grep -i -m 3 -E "$errs" "$out.log" 2>/dev/null | cut -c1-160 | sed 's/^/⚠ 日志里的错误线索：/'

  local head_after status_after
  head_after=$(git rev-parse HEAD 2>/dev/null) status_after=$(git status --porcelain -uall 2>/dev/null)
  [[ $head_after != "$head_before" ]] && echo "工作区有新提交：${head_before:0:8} → ${head_after:0:8}（$(git rev-list --count "$head_before..$head_after" 2>/dev/null) 个）"
  if [[ $status_after != "$status_before" || $(dhash) != "$diff_before" ]]; then
    echo "工作区有未提交的变化（只读单不该有）："
    comm -3 <(echo "$status_before" | sort) <(echo "$status_after" | sort) | head -10
    [[ $status_after == "$status_before" ]] && echo "  （已有改动的文件内容或暂存区又被改过）"
  fi
  # git 看不到被忽略的文件，也看不到非 git 目录：按修改时间再找一遍（暂存区的变化靠上面的 dhash）。
  written=$(find "$dir" \( -name .git -o -name node_modules -o -path "$records" \) -prune -o -type f -newer "$prompt" -print 2>/dev/null)
  if [[ -n $written ]]; then
    echo "运行期间写过的文件 $(grep -c . <<< "$written") 个（只读单应为 0）："; sed "s|^$dir/||" <<< "$written" | head -10
  fi
  rm -f "$prompt"

  # 对方留在后台的进程（忘关的 dev server 等）会被 launchd 收养。运行期间新出现、工作目录在派活目录内的只能算嫌疑：
  # 并行派活、用户自己的进程也可能符合，所以只报告，由主控确认后再停。
  for p in $(comm -13 <(echo "$orphans_before") <(pgrep -P 1 | sort)); do
    s=$(lsof -a -p "$p" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p')
    [[ $s == "$dir" || $s == "$dir"/* ]] && echo "⚠ 可能是对方留在后台的进程，确认后再停：$(ps -o pid=,command= -p "$p" | cut -c1-100)"
  done

  echo "$code" > "$out.exit"
  echo "结束，退出码 $code"
  if [[ -s $out.result.md ]]; then tail -c 1200 "$out.result.md"; echo; else echo "日志末尾："; tail -n 20 "$out.log" 2>/dev/null; fi
  return "$code"
}

# 停止时沿父子关系停掉整棵进程树：各家 CLI 跑工具命令时常另开进程组，按进程组停会漏。
stop() {
  local code=${1:-143} pids
  trap '' TERM INT HUP
  stopped=1
  if [[ -n $pid ]]; then pids=$(tree "$pid"); kill -TERM $pids 2>/dev/null; sleep 2; kill -KILL $pids 2>/dev/null; fi
  [[ -n $spid ]] && kill "$spid" 2>/dev/null
  echo "已停止 ${agent}${pid:+（pid=${pid}）}及其子进程"
  finish "$code"; exit "$code"
}
trap stop TERM INT HUP

# 提示词一律从 stdin 进（不出现在 ps 里，也没有长度上限）；只有 agy 必须作为参数传。
case $agent in
  codex)
    # exec resume 不接受 -C/--sandbox/--add-dir：工作目录靠 cd，沙盒设置用 -c 传。
    args=(exec); [[ -n $session ]] && args+=(resume "$session")
    command codex "${args[@]}" -m "$model" -c "model_reasoning_effort=\"$effort\"" --skip-git-repo-check \
      -o "$out.result.md" ${extra[@]+"${extra[@]}"} - < "$prompt" > "$out.log" 2>&1 &
    ;;
  pi)
    # --session-id：当前目录有这个会话就续接，没有就新建，所以首轮就分配；ID 只能是 ASCII，用 UUID。
    [[ -n $session ]] || session=$(uuidgen | tr 'A-Z' 'a-z')
    pi -p --session-id "$session" --no-extensions --no-skills --model "$model" \
      --thinking "$effort" ${extra[@]+"${extra[@]}"} < "$prompt" > "$out.result.md" 2> "$out.log" &
    ;;
  claude)
    if [[ -n $session ]]; then resume=(--resume "$session"); else session=$(uuidgen | tr 'A-Z' 'a-z'); resume=(--session-id "$session"); fi
    claude -p --model "$model" --effort "$effort" "${resume[@]}" ${extra[@]+"${extra[@]}"} \
      < "$prompt" > "$out.result.md" 2> "$out.log" &
    ;;
  agy)
    # 档位通常编码在模型名里（gemini-4-neon-high）；模型名不带档位时才传 --effort。
    conv=()
    [[ -n $session ]] && conv+=(--conversation "$session")
    [[ $model =~ -(low|medium|high|xhigh|max)$ ]] && effort="见模型名" || conv+=(--effort "$effort")
    command agy --dangerously-skip-permissions --model "$model" --output-format json ${conv[@]+"${conv[@]}"} \
      ${extra[@]+"${extra[@]}"} -p "$(cat "$prompt")" < /dev/null > "$out.json" 2> "$out.log" &
    ;;
esac
pid=$!
echo "$$ $pid" > "$out.pid"
echo "已启动 ${agent}（脚本 pid=$$，Agent pid=${pid}，模型 ${model}，档位 ${effort}${prev:+，续接 $session}，上限 ${limit} 分钟），记录在 ${out}.*"

# 只以进程退出判定完成（agy 边生成边写）。主控在后台等待时看不到中途输出，所以卡住只能靠总时长上限收场。
deadline=$((SECONDS + limit * 60))
while kill -0 "$pid" 2>/dev/null; do
  (( SECONDS < deadline )) || { echo "⚠ 超过 ${limit} 分钟仍未结束，按卡住处理"; stop 124; }
  sleep 5 & spid=$!; wait "$spid"; spid=
done
wait "$pid"
finish $?
