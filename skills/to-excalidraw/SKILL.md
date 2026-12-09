---
name: to-excalidraw
description: Use when the user wants an Excalidraw diagram or one-page canvas (架构图、方案总览、泳道/链路图、源码对照画布、汇报白板) generated or edited as a `.excalidraw` file and rendered into a standalone offline HTML viewer or tight SVG. Covers code-first canvas generation via scripts/excal.py, flow layout containers, static binding/overlap checks, headless Chrome preview, zero-React Rough.js HTML rendering, sanitized SVG export, and safe incremental edits.
---

# To Excalidraw

把内容结构变成既能在 Excalidraw 继续编辑、又能直接离线打开浏览的白板成品。核心分工：**Agent 只负责想清内容结构、分区关系与视觉语义，再写精简生成脚本并调用 CLI；流式布局、自动折行、双向绑定、多端口错开、静态校验、SVG 导出和手绘 HTML 渲染全部交给代码完成**，不要让 Agent 手写原始 `.excalidraw` JSON、手算大段坐标公式或自写 HTML/SVG 渲染器。

## 何时用

- 需要一张高信息密度的白板图：多分区一页式总览、分层架构、泳道链路、源码/多项目对照画布，既希望交付即可离线浏览（单文件交互 HTML / 紧边界 SVG），又保留 `.excalidraw` 源文件后续微调。
- 只是简单几步流程图、接受自动布局：直接写 Mermaid 即可，不必动用本技能。

## 定位脚本目录

运行前以本 `SKILL.md` 所在目录作为 `SKILL_DIR`（不要硬编码某台机器的绝对路径），用 `python3 -B` 避免在技能目录留下 `__pycache__`：

```bash
SKILL_DIR="<本 SKILL.md 所在目录>"
EXCAL="python3 -B $SKILL_DIR/scripts/excal.py"
```

## 标准流程

1. **先定内容和分区，再写脚本**：确定分区阅读顺序、颜色语义、每区回答的问题以及大体列宽；约定见 [版面约定](references/layout.md)。
2. **用流式原语生成 `.excalidraw`**：复制 `examples/example_canvas.py` 到临时目录（不进目标项目源码）改写内容，优先使用 `Canvas` 高层原语：
   - **流式容器**：`with cv.zone_wrap(...) as z:`（自动包住子元素高度）、`cv.stack(...)`、`cv.row(...)`、`cv.grid(...)`
   - **元素与卡片**：`card(..., h=None, surface='tint'|'clean'|'muted', highlight=..., auto_wrap=True, link=...)`（默认浅彩底 + 2px 手绘框 + 深黑正文，适合透明/白底分区；放在 `SOFT_BG` 浅底大容器内时用 `surface='clean'` 形成明暗反差）、`rect` / `ellipse` / `diamond` / `label`（图形与箭头统一 `roughness=1, sw=2`）
   - **智能连线**：`connect(a, b, label=..., route='auto')`（自动算 4px 边缘锚点、按对端几何顺序错开多连线端口与折弯点、自动解析卡片文字到外层图形）
   - 新建画布用 `cv.save(out)`（自动记录交付快照至 `~/.cache/excalidraw/`；用户未修改时重跑脚本先备份再覆盖，用户改过后会拦截）；修改已有画布用 `Canvas.open(out)` + `cv.commit()` 或 `patch`。
3. **机械体检 + 真实产物目检**：
   - 跑 `$EXCAL check FILE`：检查重复 ID、双向绑定（含反向回指与误绑容器文字）、文字越界（含菱形/椭圆内接可用区）、文字间重叠，并对形状部分重叠、线上标签压节点、连线穿越与不支持元素给出告警（加 `--strict` 将告警升级为失败）。
   - 跑 `$EXCAL preview FILE`：优先调用本机无头 Chrome 直接截取真实 Rough.js HTML（与最终交付一致，stderr 输出 `preview: engine=chrome`；无 Chrome 或指定 `--region` 时回退 Quick Look / 静态 SVG），用读图工具检查版面。
4. **代码渲染成品（零 React、完全离线）**：
   - 独立交互白板 HTML：`$EXCAL render FILE -o OUT.html [--title "..."] [--padding 48] [--embed-fonts auto|always|none]`（内置 Rough.js 4.6.6 手绘引擎，支持滚轮/拖拽平移、捏合/⌘滚轮缩放、触屏双指缩放、**原样 / 草图 / 规整**三档风格切换、网格切换、导出带字体的 SVG 与下载 `.excalidraw` 源码，带 `<noscript>` 静态矢量兜底）。
   - 嵌入 Markdown / `to-html` 的紧边界消毒矢量图：`$EXCAL export-svg FILE -o OUT.svg [--embed-fonts none|auto|always]`（默认输出轻量规整矢量 + 系统字体；需手写字体可加 `--embed-fonts auto`）。
5. **交付**：给出 `.excalidraw`、`.html`（及按需 `.svg`）路径，说清已验证层级（`check`、预览截图引擎、渲染完成；未在 `excalidraw.com` 往返打开时如实说明），以及协同注意事项。

## CLI 速查

```bash
# 生成 .excalidraw（复制模板到临时目录修改后执行）
EXCAL_SKILL_ROOT="$SKILL_DIR" python3 -B /tmp/<task>/gen.py out.excalidraw

# 静态校验：绑定、越界、重叠、穿越与不支持元素（有错误返回 1；--strict 含告警）
python3 -B "$SKILL_DIR/scripts/excal.py" check out.excalidraw [--strict]

# 预览截图（默认优先无头 Chrome 截真实 HTML，支持 --engine auto|chrome|qlmanage|svg）
python3 -B "$SKILL_DIR/scripts/excal.py" preview out.excalidraw [--region X Y SIZE] [--out DIR]

# 导出紧边界消毒矢量 SVG（默认轻量系统字体；需内联手写字体加 --embed-fonts auto）
python3 -B "$SKILL_DIR/scripts/excal.py" export-svg out.excalidraw -o out.svg [--padding 40] [--embed-fonts none|auto|always]

# 渲染完全离线的单文件交互 HTML（Rough.js 手绘渲染，零 React，默认内联手写字体）
python3 -B "$SKILL_DIR/scripts/excal.py" render out.excalidraw -o out.html [--title "标题"] [--padding 48] [--embed-fonts auto|always|none]

# 增量修改辅助（edits 默认自动对比上次交付快照，也可用 --baseline 指定文件）
python3 -B "$SKILL_DIR/scripts/excal.py" edits out.excalidraw [--baseline OLD_FILE]
python3 -B "$SKILL_DIR/scripts/excal.py" patch out.excalidraw changes.json
python3 -B "$SKILL_DIR/scripts/excal.py" backup out.excalidraw
```

## 修改已有画布（防覆盖铁律）

- **先确认用户改过什么**：直接跑 `edits FILE`（会自动与上次交付后保存的快照对比；也可用 `--baseline` 指定基线）。不要仅凭 `version > 1` 判断——用户在 Excalidraw 打开再保存会批量抬高版本号。
- **用户改过就不能整文件重生覆盖**：
  - 追加节点或连到已有节点：用 `cv = Canvas.open(path)`（自动继承原画布主字体与 `roughness`，占位全部已有 ID 与 `groupIds`），通过 `cv.find_node(text=...)` 找到所属图形，直接 `cv.connect(existing, new)`，最后 `cv.commit()`（提交前校验磁盘文件未被中途改动，再备份、写回旧元素 `boundElements` 并刷新交付快照；严禁对 `open()` 打开的画布调用 `save()`）。
  - 修改文字：用 `patch` 按 `originalText` / `text` 原子替换（自动重新居中容器与线上标签，任一条命中次数不符则整批中止）。
- 改完后重新跑 `check`、`preview` 与 `render` / `export-svg` 同步成品。

## 支持元素子集与降级策略

- **完整支持**：`rectangle`、`ellipse`、`diamond`、`line`（含闭合填充折线）、`arrow`（多端头）、`text`（保留空白与缩进）、`image`（内嵌 `data:image/...;base64`）、`frame`（虚线边框与标题，不遮挡框内子元素）。
- **暂不支持完整还原**：`freedraw`、`embeddable`、`iframe` 等。遇到这类元素时，CLI 会向 stderr 告警，HTML 与 SVG 渲染器会绘制**透明底**虚线占位框与左上角提示徽章（绝不遮挡底层内容）；原始 `.excalidraw` 数据仍完整保留在 HTML 的「下载源码」中。

## 与 excalidraw.com 协作提醒

- `excalidraw.com` 打开本地文件后内容驻留在浏览器内存里，**刷新页面不会重读磁盘**；Agent 改完后，让用户通过菜单「打开」重新载入文件。
- Chrome 会记住文件句柄：在旧标签页按保存会把旧画布写回磁盘，覆盖 Agent 改动；提醒用户重新打开前不要在旧页保存。
- 用户在浏览器改完要交给 Agent 续改时，先确认已落盘保存（Chrome `Cmd/Ctrl+S` 写回原文件；Safari/Firefox 会下载新文件需替换原文件）。

## 常见坑

- 自由文字宽度基于 `east_asian_width` 估算，并非浏览器字体像素级测量：优先使用 `card(..., auto_wrap=True)`、`wrap_text()` 与 `check`，再以 `preview` 实际截图确认视觉不溢出、不拥挤。
- 容器内文字与连接箭头必须双向绑定，否则在 Excalidraw 拖动即散；用 `label()`、`connect()`、`arrow()` 自动成对写入，细节见 [文件格式要点](references/format.md)。
- 字体默认 `fontFamily: 5`（Excalifont）：HTML 渲染页默认内联开源 `Excalifont-Regular.woff2`（24 KB，拉丁/数字），若本机装有小赖字体（`brew install --cask font-xiaolai`）与 `pyftsubset`（`uv tool install 'fonttools[woff]'`），会自动按当前画布非 ASCII 字符动态子集化内联 `Xiaolai`（按字数估算约 **200 B/字**，200 字约 40 KB，stderr 会明确打印实际内联状态）；未安装时平滑回退 `Hannotate SC` / `PingFang SC`，工具栏切到「规整」模式时同步切回系统无衬线体。代码与缩进启用 `white-space: pre` 防止折叠空格。
- 涉及节点 `link` 跳转时只写相对路径或 `http(s)/mailto` 链接；脚本与前端渲染器会自动消毒颜色、数值与协议。
