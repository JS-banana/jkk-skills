---
name: checkup
description: >-
  Manual-only, read-only owner-view checkup of a software project: confirm
  what the project is from the repo itself, then review positioning,
  architecture, product and interaction, engineering baseline, code
  maintainability, docs and agent context, and security basics; report
  prioritized findings with evidence, cost and a way to verify, plus the one
  thing worth doing first ("change nothing" is a valid result). Also used at
  new-project kickoff with the same checklist. Use only when the user
  explicitly invokes $checkup (or /checkup). Do not use for PR review, bug
  hunting, or applying fixes.
license: MIT
disable-model-invocation: true
---

# checkup：项目体检

以项目 owner 的视角做一次只读体检。不改任何文件；用户看完结果说「落地」或点名某几项，才按优先级动手。

## 先确认对象

从仓库本身读出这是什么项目：README、AGENTS.md、清单文件（package.json、Cargo.toml 等）、目录结构和最近的提交。用户请求里的背景和仓库对不上时（比如沿用了别的项目的提示词），先指出来，按仓库的实际情况做。

## 清单

每项先看现状、拿到依据，再判断有没有问题。项目小、阶段早时，很多项的结论可以是「现在不需要」。

1. **定位**：解决什么问题、给谁用、处在什么阶段；README 说的和代码实际做的是否一致。
2. **架构**：模块边界、数据从哪来到哪去、依赖方向、对外集成和部署方式；有没有职责混在一起或拆得过散的地方。
3. **产品与交互**：把核心路径走一遍，看是否顺畅；空、加载、错误状态是否齐全。界面要深入评审时，装了 design-taste 就用它。
4. **工程基线**：格式化、lint、类型检查、测试、CI、提交规范、依赖和锁文件、构建与发布。不只看配置在不在，能低成本跑的就跑一遍，看是否真的通过。
5. **代码维护性**：先追踪相关调用、状态归属、生命周期和错误处理，再判断要不要调整。文件行数只是线索，不设拆分数量或行数目标。优先考虑删除冗余、局部整理和按独立职责拆分；特别检查拆分后会不会增加参数传递、跨文件跳转或状态同步，并说明哪些部分应该保留在一起。
6. **文档与上下文**：README、AGENTS.md 等是否和现状一致，写的命令能不能跑通，有没有过时的路径和规则。
7. **安全底线**：仓库和提交历史里有没有密钥，权限和对外暴露面是否合理。

## 回报

- 先用三五句给出整体判断。
- 问题按优先级排序，每条写：现状和依据（文件:行号、命令输出）、带来的具体困难、建议怎么改、代价、怎么验证改好了。
- 最后给出**最值得先做的一项**和理由。允许结论是不改。
- 没查到或没法验证的，单独列出。

## 新项目起手

空仓库或刚起步的项目用同一份清单：逐项说明这个项目现在值不值得建立、做到什么程度，不套固定的技术栈模板。用户说「落地」后再动手。
