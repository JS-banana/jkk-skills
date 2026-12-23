<div align="center">
  <img src="assets/logo.svg" width="120" alt="jkk-skills logo">
  <h1>jkk-skills</h1>
  <p><b>小帅的 Agent Skills 技能库</b></p>
</div>

## 📦 安装

```bash
# 交互选择要装的技能（CLI 会自动识别你装了哪些 agent）
npx skills add JS-banana/jkk-skills

# 装单个技能，并全局可用
npx skills add JS-banana/jkk-skills --skill deep-learn -g

# 只想看有哪些技能，不安装
npx skills add JS-banana/jkk-skills --list
```

技能遵循 [Agent Skills 规范](https://agentskills.io)，Claude Code、Cursor、Codex、Copilot 等均可使用。

指定目标 agent 用 `-a`，例如 `-a claude-code -a cursor`。

---

## ✨ 技能列表

- 🙋 仅用户点名时调用
- 🤖 模型可根据任务描述调用，用户也可点名调用

| 技能 | 调&#8288;用 | 功能 |
|------|:----:|------|
| **理解与研究** | | |
| [learn-project](skills/learn-project/) | 🙋 | 理解陌生项目：从全貌到核心实现，产出带源码依据的交互阅读页 |
| [deep-learn](skills/deep-learn/) | 🙋 | 深度研究：多路线探索与对抗验证，沉淀可迁移的知识模型 |
| [deep-analysis](skills/deep-analysis/) | 🙋 | 基于证据做有边界的分析，给出注明局限的暂定判断 |
| [local-wiki](skills/local-wiki/) | 🙋 | 搭建并维护本地 Markdown 知识库，服务调研、源码学习与架构决策 |
| **发现机会** | | |
| [find-bounty](skills/find-bounty/) | 🙋 | 发现、筛选并跟踪 AI/编程活动机会 |
| [find-gap](skills/find-gap/) | 🙋 | 采集并验证真实用户需求信号，整理成飞书多维表格记录 |
| **创作与表达** | | |
| [give-name](skills/give-name/) | 🙋 | 为品牌、项目、仓库等起名，并比较、验证候选 |
| [to-illustration](skills/to-illustration/) | 🙋 | 把文章或概念画成风格统一的铅笔插图与手绘解释图 |
| [to-excalidraw](skills/to-excalidraw/) | 🤖 | 按要求创建或编辑 Excalidraw 画布，校验后导出 HTML/SVG |
| [to-html](skills/to-html/) | 🙋 | 把 Markdown 报告排成可离线分享的 HTML 阅读页 |
| **产品与门面** | | |
| [design-taste](skills/design-taste/) | 🤖 | 评审和打磨产品界面，对照参考产品、精简操作、检查动效 |
| [write-readme](skills/write-readme/) | 🤖 | 面向读者优化 README，并同步仓库 About 与 Topics |
| [checkup](skills/checkup/) | 🙋 | 只读体检项目全貌，指出最值得先做的一件事 |
| **Agent 协作** | | |
| [agent-dispatch](skills/agent-dispatch/) | 🤖 | 把任务交给你点名的本机 Agent CLI（Codex、Claude Code 等），核验后带回结论 |
| [handoff](skills/handoff/) | 🤖 | 写交接文件让新会话接着做；接手时先核对现场 |
| [wrap-up](skills/wrap-up/) | 🙋 | 收尾：提交、合入、清理分支与 worktree，并核对 CI 与发版 |
| [write-agent-context](skills/write-agent-context/) | 🤖 | 编写、维护与审查 AGENTS.md、CLAUDE.md 等 agent 上下文文件 |
| [agent-retro](skills/agent-retro/) | 🙋 | 复盘你在各 Agent 里的输入，找出重复要求并建议沉淀到哪里 |

---

## 🚀 使用

使用 🙋 技能时，在请求里点名即可。例如在 Codex 里输入 `$to-html 把这份报告排成离线阅读页`，在 Claude Code 里输入 `/to-html 把这份报告排成离线阅读页`。

使用 🤖 技能时，可以直接描述任务。例如「用 Excalidraw 画架构图」或「修改 `flow.excalidraw` 的连线」都适合 `to-excalidraw`，只说「画张架构图」则不触发它。

同一个技能也可以按请求做不同深度的工作。以 [design-taste](skills/design-taste/SKILL.md) 为例。

- **只做评审**「对照截图和代码，看看侧栏的选中项和未读项为什么容易混淆。按优先级列出建议，先不改代码。」
- **先看方案**「对照我喜欢的应用，看看添加和刷新能否只留图标。用同一组示例数据展示详情展开、收起和切换时的效果，暂不改产品代码。」
- **直接改版**「把侧栏的选中态和未读标记区分开，复用现有组件，并检查浅色、深色主题下的对比度。」
