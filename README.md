# FIlide Cursor

一套极简、圆润几何风格的跨平台双主题矢量光标套组（浅色 **Light** / 深色 **Dark** 各 **30** 款，共 **60** 个 SVG），覆盖 **Windows、macOS、Linux (Xcursor/Wayland) 与 Web CSS** 常用指针槽位。

![FIlide Cursor Light and Dark preview](preview/filide-cursor-gallery.png)

## 设计规范

- **画布与描边**：统一 `32×32` `viewBox`，`stroke-linecap="round"` / `stroke-linejoin="round"`，主体描边 `2.2–2.35`。
- **核心轮廓**：无尾直边倒角圆润主指针、单轮廓圆润手型、无横杠单胶囊文本光标，以及大倒角几何调整与移动箭头。
- **克制动效配色**：仅在加载（`wait`）与后台工作（`progress`）使用**极光绿**流光渐变（浅色 `#A7F3D0 → #34D399 → #059669`，深色 `#D1FAE5 → #6EE7B7 → #10B981`）；仅在不可用（`not-allowed`）保留红色（`#EF4444` / `#F87171`）。
- **统一叠加层规范**：
  - 基础指针叠加标（`help`、`not-allowed`、`copy`、`alias`、`context-menu`）：统一锚定右上 **`(23.2, 11.2)`**、约 **`10×10px`** 视觉框，统一外包边 **`5.2`**、内芯 **`2.4`**（`context-menu` 方框外框 `2.2`、内部三线 `1.8`）。
  - 手型指针叠加标（`location`、`person`）：统一锚定左下 **`(12.2, 22.4)`**，采用与手型同款的填充 + 粗描边反差样式（约 `13px` 高），确保 `24px / 32px` 小尺寸清晰可辨。

## 目录结构

```text
FIlide-Cursor/
├── .github/workflows/
│   └── build-release.yml      # GitHub Actions 自动校验、构建多平台包并发布 Release
├── preview/
│   └── filide-cursor-preview.html  # 可交互网页预览（悬停实测 / 热点 / 尺寸 / 壁纸切换）
├── scripts/
│   └── build_cursors.py       # SVG → Windows (.cur + install.inf) / Linux Xcursor 打包脚本
├── svg/
│   ├── light/                 # 30 个浅色主题 SVG
│   └── dark/                  # 30 个深色主题 SVG
├── manifest.json              # 热点坐标、跨系统槽位与叠加层规范清单
├── LICENSE
└── README.md
```

## 光标清单（30 款 × 双主题）

| 文件名 | 中文名称 | 跨系统槽位 | 热点 (`32×32`) | 分类 |
| --- | --- | --- | --- | --- |
| `normal` | 正常选择 | `normal` | `(10, 7)` | 基础 |
| `text` | 文本选择 | `ibeam` | `(16, 16)` | 输入 |
| `pointer` | 链接选择 | `hand` | `(14, 6)` | 交互 |
| `wait` | 忙 | `wait` | `(16, 16)` | 状态 |
| `ns-resize` | 垂直调整大小 | `sizens` | `(16, 16)` | 调整 |
| `ew-resize` | 水平调整大小 | `sizewe` | `(16, 16)` | 调整 |
| `nwse-resize` | 沿对角线调整大小 1 | `sizenwse` | `(16, 16)` | 调整 |
| `nesw-resize` | 沿对角线调整大小 2 | `sizenesw` | `(16, 16)` | 调整 |
| `move` | 移动 | `sizeall` | `(16, 16)` | 调整 |
| `help` | 帮助选择 | `help` | `(7, 8)` | 状态 |
| `not-allowed` | 不可用 | `no` | `(7, 8)` | 状态 |
| `progress` | 在后台工作 | `appstarting` | `(10, 7)` | 状态 |
| `alternate` | 备用选择 | `up` | `(16, 10)` | 基础 |
| `crosshair` | 精确选择 | `cross` | `(16, 16)` | 工具 |
| `pen` | 笔 | `nwpen` | `(7, 7)` | 工具 |
| `location` | 位置选择 | `pin` | `(14, 4)` | 交互 |
| `person` | 个人选择 | `person` | `(14, 4)` | 交互 |
| `grab` | 张开抓手 | `grab / openhand` | `(16, 16)` | 交互 |
| `grabbing` | 抓握状态 | `grabbing / closedhand` | `(16, 16)` | 交互 |
| `copy` | 复制 | `copy / dragcopy` | `(7, 8)` | 状态 |
| `alias` | 创建快捷方式 | `alias / draglink` | `(7, 8)` | 状态 |
| `context-menu` | 上下文菜单 | `context-menu` | `(7, 8)` | 状态 |
| `vertical-text` | 竖排文本 | `vertical-text` | `(16, 16)` | 输入 |
| `cell` | 单元格选择 | `cell` | `(16, 16)` | 工具 |
| `zoom-in` | 放大 | `zoom-in / zoomin` | `(14, 14)` | 工具 |
| `zoom-out` | 缩小 | `zoom-out / zoomout` | `(14, 14)` | 工具 |
| `col-resize` | 调整列宽 | `col-resize` | `(16, 16)` | 调整 |
| `row-resize` | 调整行高 | `row-resize` | `(16, 16)` | 调整 |
| `all-scroll` | 全向滚动 | `all-scroll` | `(16, 16)` | 调整 |
| `right-ptr` | 右向指针 | `right_ptr` | `(22, 7)` | 基础 |

## 本地预览

直接用浏览器打开 `preview/filide-cursor-preview.html`，即可切换双套对比 / 单套主题、`24–64px` 尺寸、五种壁纸背景和热点标记，并可在底部「实时手感测试区」体验真实光标切换与导出单个 SVG。

## 本地构建多平台安装包

需要 Python 3.10+ 以及 `cairosvg`、`Pillow`（Linux 构建 Xcursor 另需系统安装 `xcursorgen`）：

```bash
pip install cairosvg pillow
python3 scripts/build_cursors.py
```

构建产物会输出到 `dist/` 目录：

- `dist/FIlide-Cursor-SVG.zip`：全套 60 个 SVG 矢量源与 `manifest.json`
- `dist/FIlide-Cursor-Windows-Light.zip` / `Dark.zip`：Windows `.cur` 静态光标、`.ani` 动画光标（忙碌与后台工作）与右键安装 `install.inf`
- `dist/FIlide-Cursor-Linux-Xcursor.tar.gz`：Linux X11/Wayland 主题包（含 `index.theme` 与常用别名软链）

## 许可

本项目采用 [GPLv3 License](LICENSE) 开源。
