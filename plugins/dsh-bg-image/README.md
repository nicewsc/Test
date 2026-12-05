# dsh-bg-image

给 DeepSeek Harness 的**会话列**铺一张背景图的客户端插件。原生主题、文字、输入框、侧栏都不动，只在会话列底下透出一层模糊的人像。

![深色 / 浅色主题下的实际不透明度](docs/preview.png)

## 效果与取舍

| 项 | 值 | 原因 |
| --- | --- | --- |
| 图片占比 | 深色 **22%** / 浅色 **34%** | 第一版 14%/12% 在浅色主题下几乎看不见，按实拍截图调高 |
| 图片预处理 | 1920×1080、高斯模糊 8px、饱和度 ×1.28、对比 ×1.10、亮度 ×0.96、JPEG q84 | 加饱和度与对比让它在白色遮罩下仍能透出颜色，模糊仍然够重、不和文字抢焦点 |
| 作用范围 | `_centerCol`（会话列） | 侧栏、菜单、弹窗保持完全不透明，导航永远清晰 |
| 主题适配 | `body[data-ds-dark-theme]` 分别给深/浅两套遮罩 | 跟着 DSH 原生明暗切换，不写死颜色 |

## 实现

`client.js` 注册一段样式，没有别的逻辑：

1. 把 `--dsh-bg-image` 设为内联的 data URL（不发请求、不依赖静态路由）。
2. 在 `[class*="_centerCol"]` 上把 `--dsw-alias-bg-base` 置为 `transparent`，让会话列内部那些用画布色的容器透出底图。
3. 同一元素上画 `遮罩渐变 + 图片`，`background-attachment: fixed` 保证不随滚动跑。
4. 把原本用画布色遮挡滚动内容的 sticky 行（`[data-disclosure-header]`、`_compactionButton`）补回实色。

## 设置里的滑杆

![设置 → 通用 → 背景图](docs/settings-row.png)

**设置 → 通用 → 背景图**（注册进 `settings.general.item`，order 12，排在「外观」「字号」之后）：

- 滑杆 0–60%，右侧实时显示百分比，默认 **34%**，旁边「重置」回到默认；
- 拖动即时生效：只改 `body` 上的 `--dsh-bg-s`，样式表用 `calc()` 现算遮罩 alpha，不需要重载；
- 记住在本机（`localStorage: dsh-bg-image:strength`），刷新、重启都在；
- 深色主题按 **65%** 折算：同一个 alpha 在白底上是「隔着毛玻璃的照片」，在 `#151517` 上就是灰泥，所以两套明暗不共用一个数。

## 调参

改 `client.js` 顶部的 CSS 常量即可，整条链路是 link 安装，改完**重启 DSH** 生效：

- **更明显 / 更淡**：优先用设置里的滑杆（即时生效）；想改默认值就动 `DEFAULT_STRENGTH`（0.34）；
- **深色折算比例**：`DARK_RATIO`（0.65），调大 = 深色主题更明显；
- **整窗背景**（含侧栏）：把 `[class*="_centerCol"]` 选择器换成 `[class*="_frame"]`，并把侧栏的 `--dsw-specific-sidebar-fill` 一并调透明；
- **换图**：替换 `assets/bg.jpg` 后重跑生成脚本，或直接把新图的 base64 换进 `--dsh-bg-image`。

## 实现边界

- 滑杆值只存在浏览器 `localStorage`，不进 DSH 的用户设置文档：换机器/换浏览器会回到默认，但也不会污染 profile。
- 未引入 `@deepseek-ai/dsh-client-ui-primitives` 的控件（宿主不允许 Client 插件直接 import 那些包），滑杆用原生 `input[type=range]` + `accent-color`，颜色仍走 `--dsw-alias-*` 令牌。
- 若宿主某版本没有 `settings.general.item` 这个 slot，滑杆不渲染、背景照常生效（`ctx.slots.inject` 等到 owner 出现才注册）。

## 卸载

Desktop 的 `desktop` profile 由 Electron 应用独占管理，`dsh plugin --profile desktop remove` 会被拒绝（`profile "desktop" is managed exclusively by the Electron application`）。用这两种之一：

- 设置 → 插件 里停用 / 卸载 `dsh-bg-image`；
- 或让 agent 调 `plugin_manager` 的 `remove_bundle`。

卸载后重启，界面恢复原样（没有任何残留样式，插件从不改主题令牌的持久值）。
