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

技能遵循 [Agent Skills 规范](https://agentskills.io)，Claude Code、Cursor、Codex、
Copilot 等均可使用。

指定目标 agent 用 `-a`，例如 `-a claude-code -a cursor`。

安装后，标 👤 的技能需要手动调用；标 🤖 的技能可以直接描述任务来触发。例如，安装 [design-taste](skills/design-taste/SKILL.md) 后，可以这样区分评审和改版：

- **只做评审**：「对照截图和代码，看看侧栏的选中项和未读项为什么容易混淆。按优先级列出建议，先不改代码。」
- **直接改版**：「把侧栏的选中态和未读标记区分开，复用现有组件，并检查浅色、深色主题下的对比度。」

---

## ✨ 技能列表

👤 仅用户：需要手动调用　🤖 模型：描述任务即可自动触发，也可手动调用

| 技能 | 调&#8288;用 | 功能 |
|------|:----:|------|
| [learn-project](skills/learn-project/) | 👤 | 理解陌生项目：建立整体认识、按需深入核心实现，以自有交互阅读页串联总览、功能流程、实现原理与源码依据 |
| [deep-learn](skills/deep-learn/) | 👤 | 深度研究：多路线独立探索、一手证据与对抗验证，产出可迁移的知识模型 |
| [deep-analysis](skills/deep-analysis/) | 🤖 | 有边界的证据分析：默认检索、可选横纵镜头，并给出带限制的暂定判断 |
| [find-bounty](skills/find-bounty/) | 👤 | 发现、筛选、提醒并记录 AI/编程活动机会 |
| [find-gap](skills/find-gap/) | 👤 | 采集、筛选、验证真实用户需求信号，并准备飞书多维表格记录 |
| [give-name](skills/give-name/) | 🤖 | 为公司、品牌、项目、仓库、网站、社区等创作、比较并验证有品味的名称 |
| [local-wiki](skills/local-wiki/) | 🤖 | 搭建并维护用于调研、源码学习与架构决策的本地 Markdown 知识库：按信号初始化、按页面生命周期入库维护、按名检索与机械体检 |
| [article-visuals](skills/article-visuals/) | 🤖 | 为完整文章规划图位，采集真实素材，路由 AI 插图，稳定裁剪加工并生成多端预览与视觉资产台账 |
| [to-excalidraw](skills/to-excalidraw/) | 🤖 | 代码驱动生成、静态校验并离线渲染 Excalidraw 架构/总览画布（Rough.js 原生 JS 零 React 单文件 HTML + 紧边界 SVG） |
| [to-html](skills/to-html/) | 🤖 | 将 Markdown 研究、技术报告和实施指南编排为友好、可离线分享的 HTML 阅读预览页 |
| [to-illustration](skills/to-illustration/) | 🤖 | 将文章或概念设计成构图统一、角色一致的铅笔编辑插图、手写批注图与简单解释图 |
| [design-taste](skills/design-taste/) | 🤖 | 评审或改进产品界面：找出视觉与交互问题的根因，检查对比度和交互状态，记录项目设计决策 |
| [write-agent-context](skills/write-agent-context/) | 🤖 | 创建、演进维护与审查 AGENTS.md/CLAUDE.md 等 agent 上下文文件，并整合多工具规则 |
| [write-readme](skills/write-readme/) | 🤖 | 围绕读者优化 README：内容取舍、真实展示、阅读排版与事实核验，并让仓库 About 和 Topics 与之一致 |
| [agent-dispatch](skills/agent-dispatch/) | 🤖 | 把开发、审查、独立出方案交给你点名的本机 Agent CLI（Codex、pi、agy、Claude Code），隔离执行、续接返工，核验后把结论带回对话 |
| [handoff](skills/handoff/) | 🤖 | 会话交接：按现场整体重写交接文件，给新会话一段可直接粘贴的开场词；接手时先核对现场再继续 |
| [wrap-up](skills/wrap-up/) | 👤 | 收尾：分范围提交、按授权合入、同步本地、清理分支与 worktree，并核对 CI 和发版真的产出 |
| [checkup](skills/checkup/) | 👤 | 项目体检：以 owner 视角只读审视定位、架构、交互、工程基线、维护性与文档，给出最值得先做的一项 |
| [agent-retro](skills/agent-retro/) | 👤 | Agent 使用复盘：增量抽取你在 Claude Code、Codex、agy、pi 里亲手输入的内容，核对上轮改动的效果，找出新的重复要求，给出该进全局规则、项目规则、技能还是不沉淀；私有账本记录进度，分析过的不重读 |
