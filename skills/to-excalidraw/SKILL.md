---
name: to-excalidraw
description: Use when the user wants an Excalidraw diagram or one-page canvas (架构图、方案总览、泳道/链路图、源码对照画布、汇报白板) generated or edited as a `.excalidraw` file and rendered into a standalone offline HTML viewer or tight SVG. Covers code-first canvas generation via scripts/excal.py, static binding/overflow checks, preview inspection, zero-React Rough.js HTML rendering, SVG export, and safe incremental edits.
---

# To Excalidraw

把内容结构变成既能在 Excalidraw 继续编辑、又能直接离线打开浏览的白板成品。核心分工：**Agent 只负责想清内容结构、分区关系与视觉语义，再写精简生成脚本并调用 CLI；坐标折行、双向绑定、校验、SVG 导出和手绘 HTML 渲染全部交给代码完成**，不要让 Agent 手写原始 `.excalidraw` JSON 或自写 HTML/SVG 渲染器。

## 何时用

- 需要一张高信息密度的白板图：多分区一页式总览、分层架构、泳道链路、源码/多项目对照画布，既希望交付即可浏览（离线单文件 HTML / 紧边界 SVG），又保留 `.excalidraw` 源文件后续微调。
- 只是简单几步流程图、接受自动布局：直接写 Mermaid 即可，不必动用本技能。

## 定位脚本目录

运行前以本 `SKILL.md` 所在目录作为 `SKILL_DIR`（不要硬编码某台机器的绝对路径），用 `python3 -B` 避免在技能目录留下 `__pycache__`：

```bash
SKILL_DIR="<本 SKILL.md 所在目录>"
EXCAL="python3 -B $SKILL_DIR/scripts/excal.py"
```

## 标准流程

1. **先定内容和网格，再写脚本**：确定分区阅读顺序、颜色语义、每区回答的问题以及大块网格坐标；约定见 [版面约定](references/layout.md)。
2. **用代码生成 `.excalidraw`**：复制 `examples/example_canvas.py` 到临时目录（不进目标项目源码）改写内容，优先使用 `Canvas` 的高层原语：
   - `zone` / `card`（默认按内宽 `wrap_text` 自动折行，`h=None` 可自动算高）
   - `rect` / `ellipse` / `diamond` / `label`（双向绑定容器文字）
   - `connect(a, b, label=...)`（自动算 4px 边缘锚点、建双向绑定、放居中线上标签）
   - `arrow` / `line` / `link=`（给节点或卡片挂文档/源码跳转链接）
   - 新文件用 `cv.save(out)`；已有文件只能 `cv.append_to(out)` 或 `patch`。
3. **机械体检 + 版面目检**：
   - 跑 `$EXCAL check FILE`，确保重复 ID、双向绑定、悬空引用、文字越界全部归零。
   - 跑 `$EXCAL preview FILE` 生成 PNG（macOS Quick Look；无 `qlmanage` 时输出 SVG），用读图工具检查重叠、留白与对齐；局部放大可用 `--region X Y SIZE`。
4. **代码渲染成品（零 React、完全离线）**：
   - 独立交互白板 HTML：`$EXCAL render FILE -o OUT.html [--title "..."]`（内置 Rough.js 4.6.6 手绘引擎，支持拖拽平移、滚轮缩放、适配/100%、手绘/规整切换、网格切换、导出手绘 SVG 与下载 `.excalidraw` 源码，且内置 `<noscript>` 静态矢量兜底）。
   - 嵌入 Markdown / `to-html` 的紧边界矢量图：`$EXCAL export-svg FILE -o OUT.svg`。
5. **交付**：给出 `.excalidraw`、`.html`（及按需 `.svg`）路径，说清已验证层级（`check`、预览目检、渲染完成；未在真实浏览器打开时如实说明），以及与 Excalidraw 协同的注意事项。

## CLI 速查

```bash
# 生成 .excalidraw（复制模板到临时目录修改后执行）
EXCAL_SKILL_ROOT="$SKILL_DIR" python3 -B /tmp/<task>/gen.py out.excalidraw

# 静态校验：重复 id、双向绑定、悬空引用、文字越界（有问题返回退出码 1）
python3 -B "$SKILL_DIR/scripts/excal.py" check out.excalidraw

# 版面预览 PNG（Quick Look 正方形取景，适合 Agent 读图自查）
python3 -B "$SKILL_DIR/scripts/excal.py" preview out.excalidraw [--region X Y SIZE] [--out DIR]

# 导出紧边界矢量 SVG（适合嵌入 Markdown / to-html）
python3 -B "$SKILL_DIR/scripts/excal.py" export-svg out.excalidraw -o out.svg [--padding 40]

# 渲染完全离线的单文件交互 HTML（Rough.js 手绘渲染，零 React，无外部请求）
python3 -B "$SKILL_DIR/scripts/excal.py" render out.excalidraw -o out.html [--title "标题"]

# 增量修改辅助
python3 -B "$SKILL_DIR/scripts/excal.py" backup out.excalidraw
python3 -B "$SKILL_DIR/scripts/excal.py" edits out.excalidraw --baseline LAST_BACKUP
python3 -B "$SKILL_DIR/scripts/excal.py" patch out.excalidraw changes.json
```

## 修改已有画布（防覆盖铁律）

- **先查用户改过什么**：用 `edits --baseline` 对比上次备份。不要只看 `version > 1`——用户在 Excalidraw 打开再保存会批量抬高版本号，未改动元素也会变高。
- **用户改过就不能整文件重生覆盖**：
  - 新增分区或卡片：参照现有 bbox 坐标，用 `cv.append_to(path)`（自动先备份再追加）。
  - 修改文字：准备 `[{"old": "...", "new": "...", "count": 1}]`，用 `patch` 原子替换（任一条命中次数不符则整批中止，先备份再原子写）。
- 改完后重新跑 `check`、`preview` 与 `render` / `export-svg` 同步成品。

## 与 excalidraw.com 协作提醒

- `excalidraw.com` 打开本地文件后内容驻留在浏览器内存里，**刷新页面不会重读磁盘**；Agent 改完后，让用户通过菜单「打开」重新载入文件。
- Chrome 会记住文件句柄：在旧标签页按保存会把旧画布写回磁盘，覆盖 Agent 改动；提醒用户重新打开前不要在旧页保存。
- 用户在浏览器改完要交给 Agent 续改时，先确认已落盘保存（Chrome `Cmd/Ctrl+S` 写回原文件；Safari/Firefox 会下载新文件需替换原文件）。

## 常见坑

- 自由文字在 Excalidraw 不会自动换行：优先使用 `card(..., auto_wrap=True)` 或 `wrap_text(s, max_w, fs)`，再配合 `check` 拦截估算越界。
- 容器内文字与连接箭头必须双向绑定，否则在 Excalidraw 拖动即散；用 `label()`、`connect()`、`arrow()` 自动成对写入，细节见 [文件格式要点](references/format.md)。
- 字体默认 `fontFamily: 5`（Excalifont）；HTML 渲染页会优先匹配本地手写体并平滑回退系统无衬线中文字体，保证离线可用且不越框。
- 涉及节点 `link` 跳转时只写相对路径或 `http(s)/mailto` 链接；脚本与前端渲染器会自动过滤不安全协议。
