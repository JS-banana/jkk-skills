#!/usr/bin/env bash
# 把一份派活单交给另一个 Agent CLI 执行，阻塞到它退出。调用方自己决定是否放到后台。
#
# 用法：run-agent.sh <codex|pi|agy|claude> <工作目录> <派活单.md> <输出前缀> [模型] [思考档位] [-- 透传参数...]
# 产物：<输出前缀>.result.md（最终答复）、<输出前缀>.log（过程日志 / stderr）
# 例：  run-agent.sh pi ../repo-wt/wo-a /tmp/wo/a.md /tmp/wo/a openai-codex/gpt-6.2-sol xhigh
#       run-agent.sh agy /tmp/review-wt /tmp/wo/r.md /tmp/wo/r gemini-4-neon-high
#       run-agent.sh claude "$PWD" /tmp/wo/p.md /tmp/wo/p opus xhigh -- --add-dir /tmp/wo
#       run-agent.sh codex ../repo-wt/wo-b /tmp/wo/b.md /tmp/wo/b gpt-6.2-sol high -- --sandbox workspace-write
# 冒烟：printf '只回复：ok\n' > /tmp/smoke.md && run-agent.sh <agent> /tmp /tmp/smoke.md /tmp/smoke-<agent> [模型] low
set -uo pipefail

usage() { sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
(( $# >= 4 )) || usage
agent=$1 dir=$2 brief=$3 out=$4; shift 4
model= effort=high
[[ $# -gt 0 && $1 != -- ]] && { model=$1; shift; }
[[ $# -gt 0 && $1 != -- ]] && { effort=$1; shift; }
[[ $# -gt 0 && $1 == -- ]] && shift
extra=("$@")

[[ -d "$dir" ]] || { echo "工作目录不存在：$dir" >&2; exit 2; }
[[ -s "$brief" ]] || { echo "派活单不存在或为空：$brief" >&2; exit 2; }
mkdir -p "$(dirname "$out")"
brief=$(cd "$(dirname "$brief")" && pwd)/$(basename "$brief")
cd "$dir" || exit 2

# 被派活的一方也可能装了本 skill（Codex 会自动加载 ~/.agents/skills），在提示词开头说清楚角色，防止层层转派。
header='[派活说明] 你是被派活的执行方。只完成下面的任务，不要再把任务转派给其他 Agent 或 CLI；所有回报写进最终答复。'
prompt="$header

$(cat "$brief")"

# 能走 stdin 的都走 stdin：派活单不出现在 argv（ps 可见），也没有长度上限。
# 只有 agy 必须作为参数传；参数传入时 stdin 一律接 /dev/null，否则 CLI 会一直等 stdin。
case "$agent" in
  codex)
    printf '%s\n' "$prompt" | command codex exec -m "${model:-gpt-6.2-sol}" \
      -c "model_reasoning_effort=\"$effort\"" --skip-git-repo-check -C "$dir" \
      -o "$out.result.md" ${extra[@]+"${extra[@]}"} - > "$out.log" 2>&1 &
    ;;
  pi)
    session=(--no-session)
    for a in ${extra[@]+"${extra[@]}"}; do [[ $a == --session* || $a == -c || $a == --continue ]] && session=(); done
    printf '%s\n' "$prompt" | pi -p ${session[@]+"${session[@]}"} --no-extensions --no-skills \
      --model "${model:-openai-codex/gpt-6.2-sol}" --thinking "$effort" ${extra[@]+"${extra[@]}"} \
      > "$out.result.md" 2> "$out.log" &
    ;;
  agy)
    # agy 的 -p 必须带参数（stdin 不会被当作提示词），派活单因此在 ps 中可见，不要放密钥。
    # 思考档位编码在模型名里，如 gemini-4-neon-high。
    command agy --dangerously-skip-permissions --model "${model:-gemini-4-neon-high}" ${extra[@]+"${extra[@]}"} \
      -p "$prompt" < /dev/null > "$out.result.md" 2> "$out.log" &
    ;;
  claude)
    printf '%s\n' "$prompt" | claude -p --model "${model:-opus}" --effort "$effort" ${extra[@]+"${extra[@]}"} \
      > "$out.result.md" 2> "$out.log" &
    ;;
  *) echo "未知 Agent：${agent}（可选 codex|pi|agy|claude）" >&2; exit 2 ;;
esac
pid=$!
# 调用方停掉本脚本（不再需要这次派活）时，一并停掉 Agent 进程。
trap 'kill "$pid" 2>/dev/null; echo "已停止 ${agent}（pid=${pid}）"; exit 143' TERM INT HUP
echo "已启动 ${agent}（pid=${pid}，模型 ${model:-默认}，档位 ${effort}），输出 $out.result.md / $out.log"

# 看门狗：只以进程退出判定完成（agy 边生成边写文件）；错误关键字报一次；工作区、结果、日志都 20 分钟不动报停滞。
errs='usage limit|not supported|unauthorized|quota|rate limit|not logged in'
stamp() { { git -C "$dir" status --porcelain 2>/dev/null; wc -c < "$out.log"; wc -c < "$out.result.md"; } 2>/dev/null | shasum; }
prev=$(stamp) idle=0 warned=0
while kill -0 "$pid" 2>/dev/null; do
  sleep 30 & wait $!   # 可被 trap 立即打断
  if (( !warned )) && grep -q -i -E "$errs" "$out.log" 2>/dev/null; then
    warned=1; echo "⚠ 日志出现错误关键字："; grep -i -m 3 -E "$errs" "$out.log"
  fi
  now=$(stamp)
  if [[ $now == "$prev" ]]; then idle=$((idle + 1)); else idle=0; prev=$now; fi
  (( idle == 40 )) && echo "⚠ 20 分钟无进展，检查是否卡住：$out.log"
done
wait "$pid"; code=$?
echo "结束，退出码 $code"
if [[ -s "$out.result.md" ]]; then tail -c 1200 "$out.result.md"; else echo "⚠ 没有最终输出，日志末尾："; tail -n 20 "$out.log"; fi
exit "$code"
