---
name: agent-retro
description: >-
  Manual-only periodic retrospective over the user's own agent history in
  Claude Code, Codex, Antigravity CLI and pi: extract only what the user typed
  since the last run, check whether last round's changes reduced the repeated
  asks, find new repeated asks and friction, and propose where each lesson
  belongs (global rules, project rules, skills, memory, or nowhere). A private
  ledger keeps the watermark, findings and decisions, so analyzed history is
  never re-read or re-judged. Use only when the user explicitly invokes
  $agent-retro (or /agent-retro). Do not use for reviewing a single task,
  article or skill iteration, or for memory lookups.
license: MIT
disable-model-invocation: true
---

# agent-retro：Agent 使用复盘

定期回看用户亲手给 agent 的输入，回答三件事：上轮改的有没有用；又在反复交代什么、哪里卡住；每条经验该放到哪里。分析过的输入不重读，下过的结论不重判，靠工作目录里的一本账。

## 工作目录

默认 `~/.agents/retro/`，用户指定别处就用别处，下面的脚本都把它作为参数。这里有用户原话和项目路径，脱敏也可能漏掉凭据，所以只放本机：不放进任何会推到远端的仓库，目录权限 700，语料 600。

- `ledger.md`：账本。历次复盘、每条结论的状态、不沉淀清单、给下一轮的提醒。状态只在这里维护。
- `config.json`：哪些工作目录属于哪条线（如公司、个人），以及每项指标的正则。
- `<日期>/`：每轮一个目录，只放这一轮新增的内容：`meta.json`（窗口与覆盖）、`corpus.jsonl`、`corpus.md`、`shards/`、`coded/`、`independent/`、`metrics.md`、`report.md`。

第一次用：按 [references/templates.md](references/templates.md) 建 `ledger.md` 和 `config.json`，问用户哪些目录属于需要隔离的线（如公司工作区）。第一轮默认回看 60 天。

## 规则

1. **先出报告，后改东西。** 复盘期间只写工作目录。规则、技能、项目文件和 memory 的改动，等用户拍板后再做；改动多就另开会话按清单落地。
2. **线不串。** 公司等隔离线的经验只落在那条线自己的位置；公开仓库只放去掉业务痕迹的通用做法。
3. **语料出本机先问。** 交给其他厂商的模型前，说清发给谁、发哪几条线，等用户同意；发之前再扫一遍凭据和账号，命中就先处理。派活用的隔离目录，收回结果后删掉。
4. **证据分级。** 脚本或逐条数过的写「查过」，语义归类写「约」，没有直接证据写「推测」。引用原话写 `轮次/U####`。
5. **正式规则优先。** 已写进全局规则、项目规则或技能的，不再建议进 memory；memory 里已被覆盖或过时的条目，列入建议删改。

## 流程

### 1. 对账

读 `ledger.md` 和它链接的上一轮报告。对每条「已落地」「待做」的结论，到现场确认：改动还在不在，待办做了没有（看对应文件、提交、安装状态）。再看上轮以来别处发生的变化：技能仓库的提交、全局规则和常用项目规则的改动，免得把已经改过的再提一遍。

### 2. 抽取

```bash
python3 scripts/extract.py [工作目录]   # 从上一轮的截止时间抽到现在；第一轮或要改窗口时加 --since
python3 scripts/render.py <本轮目录>   # 按线和项目分组渲染全文，切成约 6 万字的分片
python3 scripts/metrics.py [工作目录]   # 用 config.json 的指标逐轮重算，并列出本轮技能使用
```

- extract 只要用户亲手打的字：排除系统注入、派活单、子代理、非交互会话、临时目录和 worktree，以及调用过本技能或跑过这个脚本的会话（复盘本身）。看它打印的覆盖：某个工具有更新的记录文件却抽出 0 条，多半是记录格式变了，先修脚本再往下走。
- 抽查十来条。发现 agent 写的内容（转贴的回复、派活单），把编号加进本轮 `meta.json` 的 `exclude_ids`，重跑 metrics。
- 技能使用是启发式统计：读过安装目录下的 SKILL.md 或显式调用过就算一次。下结论前打开几个会话看看，是真在用还是在维护它。

### 3. 效果核对

对每条已落地的结论，看它针对的指标比上轮降了没有，再从语料里找两三条原话佐证或反证。新增量不到一周时比例波动大，只看方向，不下结论。0 次使用的技能，分清是没装到、装了想不起来，还是确实不需要。

### 4. 找新问题

按新增量定深浅：

- 一个分片以内（大约一周的量）：自己读 `corpus.md`。
- 更多：每个分片交给一个子代理，用 templates.md 的分片编码单，结果写到 `coded/`。子代理只摘证据，不下结论。没有子代理能力，就分批自己读，每批先写下编码再读下一批。
- 外部模型独立分析：只在新增很多、结论有分歧或用户要求时做，先过规则 3。用独立分析单，不给它你的结论，结果放到 `independent/`。它回来之前先写好你自己的初稿，回来后只做对照和修订。

要找的：反复交代的要求和固定套路；纠正和摩擦（做多了、抢跑、停下来等、看不到进度）；思考和规划类请求怎么写、效果如何；逐字重复的段落。用户调用时提到的猜测，逐条用数据检验，不预设成立。账本里否决过的、不沉淀清单里的，没有新证据就不再提。

### 5. 综合与核实

每条要提的建议，先到现场确认它还没做、规则里确实没写。已经写了还在重复的，找原因：该工具没加载这份规则、规则互相冲突、写得太抽象，还是 agent 收尾不交代状态。每条写清落点：

| 落点 | 放什么 |
|---|---|
| 全局规则 | 跨项目、跨工具都适用的协作偏好 |
| 项目规则 | 这个项目的约定、环境、流程 |
| 技能 | 多步骤、要脚本或模板的固定流程 |
| memory | 正式规则装不下的：本机环境事实、进行中的状态 |
| 不沉淀 | 一次性的、会反转的、还在探索的 |

### 6. 报告

写 `report.md`，在对话里给摘要和路径：

1. 上轮效果：每条已落地结论的指标变化和原话；
2. 新发现：按「频率 × 每次的代价」排序；
3. 建议：按落点分组，每条写依据、代价、怎么验证；
4. 本轮新增的不沉淀；
5. 要用户拍板的。

结论可以是「这轮没什么要改」。

### 7. 记账

用户拍板后更新 `ledger.md`：历次复盘加一行；每条结论写上状态，已落地的写位置和提交，否决的写理由，暂缓的写触发条件；补进新的不沉淀；重复输入类的新结论在 `config.json` 加一条指标，下一轮自动统计。另开会话落地时，在交接里写明每完成一项就回账本改状态。

## 完成标准

本轮目录里有 meta、语料、指标和报告；账本记下了本轮和每条结论的状态；对话里给出了摘要和要拍板的事项。
