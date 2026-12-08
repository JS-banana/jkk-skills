# Excalidraw 文件格式要点

`scripts/excal.py` 已封装下面这些规则。只有需要手工排查第三方 `.excalidraw` 文件或调试渲染异常时才读本页。

## 顶层骨架

```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://excalidraw.com",
  "elements": [],
  "appState": { "gridSize": null, "viewBackgroundColor": "#ffffff" },
  "files": {}
}
```

## 通用字段

`id`、`type`（完整支持 `rectangle` / `ellipse` / `diamond` / `text` / `arrow` / `line` / `image` / `frame`；其余类型如 `freedraw` / `embeddable` 会告警并渲染透明底虚线占位框）、`x`、`y`、`width`、`height`、`angle`（弧度）、`strokeColor`、`backgroundColor`、`fillStyle`（`solid` / `hachure` / `cross-hatch` / `zigzag` / `dots`）、`strokeWidth`、`strokeStyle`（`solid` / `dashed` / `dotted`）、`roughness`（`0` 利落，`1` 手绘）、`opacity`（0–100）、`groupIds`、`frameId`、`roundness`（圆角矩形 `{"type": 3}` 采用自适应圆角 `min(shortSide*0.25, 32)`；椭圆/菱形/曲线 `{"type": 2}`；多点锐角折线为 `null`）、`seed`、`version`、`versionNonce`、`isDeleted`、`boundElements`、`updated`、`link`、`locked`。

## 文字

- 字段：`text`、`originalText`、`fontSize`、`fontFamily`、`textAlign`、`verticalAlign`、`containerId`、`autoResize`、`lineHeight`（默认 `1.25`）。
- `fontFamily`：`5`（Excalifont，本技能默认）、`1`（Virgil）、`7`（Lilita One）走手写栈；`2`（Helvetica）、`6`（Nunito）、`9`（Liberation Sans）、`10`（Assistant）走无衬线；`3`（Cascadia）、`8`（Comic Shanns）走等宽。
- Excalidraw 保存容器文字时可能对 `text` 插入软换行，但 `originalText` 保留原串；`patch_texts` 优先匹配 `originalText`。

## 双向绑定

- **容器内文字**：文字的 `containerId` 设为容器 `id`；容器的 `boundElements` 加入 `{"type": "text", "id": 文字 id}`；文字 `textAlign: "center"`、`verticalAlign: "middle"`，居中放置。
- **连接箭头**：`points` 相对箭头自身的 `(x, y)`（首点恒为 `[0, 0]`，后续点可为负偏移）。当前 `excal.py` 生成兼容的 v1 绑定 `{"elementId", "focus": 0, "gap": 4}`（Excalidraw 官方新版 `FixedPointBinding` 加载时会自动迁移 v1）；多点正交连线目前以普通折线（`elbowed: false`）写入，在 Excalidraw 拖动节点时仅端点跟随移动，如需保持正交可微调中段折点。被连接图形的 `boundElements` 须同时加入 `{"type": "arrow", "id": 箭头 id}`。
- **线上标签**：文字 `containerId` 指向箭头 `id`，箭头的 `boundElements` 加入 `{"type": "text", "id": 文字 id}`；`Canvas.connect(..., label=...)` 自动成对写入，且渲染器会给线上标签加背景底块防穿字。
- **编组**：同组元素的 `groupIds` 里放同一个 id，可在 Excalidraw 中整体拖动。
- 只写单边绑定时打开不会报错，但一拖动就会散；`excal.py check` 会双向核查并报错。

## 增量修改与交付快照

- 改元素时须递增 `version`、更换 `versionNonce`、刷新 `updated` 毫秒时间戳。
- 删除元素：置 `isDeleted: true`，或从数组移除并清理所有对端引用。
- `save()` / `commit()` / `append_to()` / `patch` 写入后会自动保存「交付快照」；`excal.py edits FILE` 默认对比该快照，避免被 Excalidraw 批量抬高 `version` 误导。
