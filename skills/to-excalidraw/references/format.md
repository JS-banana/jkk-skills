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

`id`、`type`（`rectangle` / `ellipse` / `diamond` / `text` / `arrow` / `line`）、`x`、`y`、`width`、`height`、`angle`（弧度）、`strokeColor`、`backgroundColor`、`fillStyle`（`solid` / `hachure` / `cross-hatch` / `zigzag` / `dots`）、`strokeWidth`、`strokeStyle`（`solid` / `dashed` / `dotted`）、`roughness`（`0` 规整，`1` 手绘）、`opacity`（0–100）、`groupIds`、`frameId`、`roundness`（圆角矩形 `{"type": 3}`，椭圆/菱形/线/箭头 `{"type": 2}`）、`seed`、`version`、`versionNonce`、`isDeleted`、`boundElements`、`updated`、`link`、`locked`。

## 文字

- 字段：`text`、`originalText`、`fontSize`、`fontFamily`、`textAlign`、`verticalAlign`、`containerId`、`autoResize`、`lineHeight`（默认 `1.25`）。
- `fontFamily`：`5`（Excalifont，本技能默认）、`1`（Virgil）、`2`（Helvetica）、`3`（Cascadia 等宽）。
- 自由文字不会自动换行，宽高按估算写入；用 `wrap_text()` 控制每行宽度，再通过 `excal.py check` 兜底检查越界。

## 双向绑定

- **容器内文字**：文字的 `containerId` 设为容器 `id`；容器的 `boundElements` 加入 `{"type": "text", "id": 文字 id}`；文字 `textAlign: "center"`、`verticalAlign: "middle"`，居中放置。
- **连接箭头**：`points` 相对箭头自身的 `(x, y)`（首点恒为 `[0, 0]`，后续点可为负偏移）；`startBinding` / `endBinding` 为 `{"elementId", "focus": 0, "gap": 4}`；被连接图形的 `boundElements` 加入 `{"type": "arrow", "id": 箭头 id}`。
- **线上标签**：文字 `containerId` 指向箭头 `id`，箭头的 `boundElements` 加入 `{"type": "text", "id": 文字 id}`；`Canvas.connect(..., label=...)` 自动成对写入，且渲染器会给线上标签加背景底块防穿字。
- **编组**：同组元素在 `groupIds` 里放同一个 id，可在 Excalidraw 中整体拖动。
- 只写单边绑定时打开不会报错，但一拖动就会散；`excal.py check` 会精准报出。

## 增量修改

- 改元素时须递增 `version`、更换 `versionNonce`、刷新 `updated` 毫秒时间戳。
- 删除元素：置 `isDeleted: true`，或从数组移除并清理所有对端引用。
- `version` 不能单独作为“用户改过”的依据：在 Excalidraw 打开再保存会批量抬高版本号。判断改动必须用 `excal.py edits --baseline`。
