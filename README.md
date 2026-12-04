<p align="center">
  <img src="specimen/poster.png" alt="文格等宽 WenGrid Mono 宣传图：9 个字重的正体与斜体，编辑器和终端中的效果，表格对齐与中文标点" width="820">
</p>

<h1 align="center">文格等宽 WenGrid Mono</h1>

<p align="center">OpenMono 的西文与符号 × 文渊黑体的中文，中英文严格 2:1 的等宽字体，用于编辑器和终端。</p>

<p align="center">
  <a href="https://github.com/GoldBro233/WenGrid-Mono/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/GoldBro233/WenGrid-Mono"></a>
  <a href="https://github.com/GoldBro233/WenGrid-Mono/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/GoldBro233/WenGrid-Mono/total"></a>
  <a href="https://github.com/GoldBro233/WenGrid-Mono/actions/workflows/build.yml"><img alt="Build" src="https://img.shields.io/github/actions/workflow/status/GoldBro233/WenGrid-Mono/build.yml?branch=main"></a>
  <a href="OFL.txt"><img alt="License: OFL-1.1" src="https://img.shields.io/badge/license-OFL--1.1-blue"></a>
</p>

<p align="center">
  <a href="https://github.com/GoldBro233/WenGrid-Mono/releases/latest">下载</a> ·
  <a href="#安装">安装</a> ·
  <a href="#在编辑器和终端中使用">使用</a> ·
  <a href="#字体族与样式">样式</a> ·
  <a href="#opentype-特性">特性</a> ·
  <a href="#网页字体">网页</a> ·
  <a href="#从源码构建">构建</a>
</p>

“Wen” 取自文渊黑体 WenYuan，“Grid” 指终端和编辑器里的字符网格。

文格等宽把三套开源字体放到同一张字符网格上：西文和符号来自 [OpenMono](https://github.com/anomalyco/openmono)，中文来自 [文渊黑体 WenYuan Sans SC](https://github.com/takushun-wu/WenYuanFonts)，emoji 来自 [Noto Emoji](https://github.com/googlefonts/noto-emoji)。每个汉字的宽度正好是两个西文字符：常规宽度下西文占 600 单位，中文占 1200。中英文混排的代码注释、Markdown 表格和终端输出都能按列对齐。

## 特点

- **严格 2:1**：汉字、全角标点、假名占两格，西文占一格，换行、表格、注释都不会错位。
- **9 个字重，正体和斜体**：Thin 到 Black。斜体只倾斜西文，汉字保持直立。
- **按灰度配平的中文字重**：每个字重的中文按着墨量和西文配平，而不是直接沿用相同的字重值。
- **5 种宽度和圆体**：字符格宽从 600 到 450；窄宽度用文渊黑体 Flex 的宽度轴收窄汉字，留白比例不变。圆体的中文来自文渊圆体。
- **编辑器版和终端版**：WenGrid Mono 保留 OpenMono 的双格箭头；WenGrid Mono NF 除汉字和宽 emoji 外一律占一格，并带 Nerd Font 图标。
- **代码连字和可选字母**：沿用 OpenMono 的 `calt` 连字和 `cv01`–`cv04` 可选字母，连字仍占原来的格数。
- **中文标点可调**：`ss01` 改用全角弯引号，`ss02` 把标点居中。
- **单色 emoji**：来自 Noto Emoji，宽 emoji 占两格；ZWJ 组合、旗帜、键帽序列合成一个字形。
- **27,584 个汉字**：CJK 统一汉字基本区和扩展 A 区，另有假名、注音、部首等区块。
- **网页字体**：按 `unicode-range` 切分的 WOFF2，普通中文页面约需下载 840 KB。
- **SIL OFL 1.1**：可以免费用于任何用途，包括商业用途。

## 安装

从 [最新 Release](https://github.com/GoldBro233/WenGrid-Mono/releases/latest) 下载：

| 文件 | 内容 | 大小 |
|---|---|---|
| `WenGridMono-<版本>.zip` | 常规宽度，9 个字重的 `.ttc` | 78 MB |
| `WenGridMonoWeb-<版本>.zip` | 常规宽度的网页字体（WOFF2 和 CSS） | 70 MB |

Release 只附常规宽度。窄宽度和圆体需要 [在本地构建](#从源码构建)。目前没有包管理器的软件包。

每个 `.ttc` 文件是一个字重，内含 4 个样式：WenGrid Mono 和 WenGrid Mono NF，各有正体和斜体。所以装一次，两个字体族就都有了。

### Linux

```sh
gh release download -R GoldBro233/WenGrid-Mono -p 'WenGridMono-*.zip'
unzip WenGridMono-*.zip
mkdir -p ~/.local/share/fonts/WenGridMono
cp WenGridMono-*/*.ttc ~/.local/share/fonts/WenGridMono/
fc-cache -f ~/.local/share/fonts/WenGridMono
fc-list : family | grep WenGrid   # 检查是否装好
```

### macOS

解压后选中全部 `.ttc` 文件，用“字体册”打开，点击“安装”。也可以直接复制：

```sh
cp WenGridMono-*/*.ttc ~/Library/Fonts/
```

### Windows

解压后选中全部 `.ttc` 文件，右键选择“安装”或“为所有用户安装”。

## 选择字体族

| 用途 | 选择 |
|---|---|
| 编辑器、IDE | `WenGrid Mono` |
| 终端、Shell 提示符、tmux、TUI 程序 | `WenGrid Mono NF` |
| 分屏、多栏、小屏幕，想放下更多列 | 窄宽度，例如 `WenGrid Mono Condensed`、`WenGrid Mono Condensed NF` |
| 喜欢圆体中文 | `WenGrid Mono Rounded`、`WenGrid Mono Rounded NF` |
| 网页 | [网页字体](#网页字体) |

两种字体族的区别：

- **WenGrid Mono**：箭头、`…`、`—` 等符号沿用 OpenMono 的宽度，占两格，在编辑器里更易读。
- **WenGrid Mono NF**：除汉字和宽 emoji 外，所有字符都占一格，终端里的列不会错位；另外带有 Nerd Font 图标。

## 在编辑器和终端中使用

先安装字体。常规宽度的字体族名是 `WenGrid Mono` 和 `WenGrid Mono NF`，中文名是 `文格等宽` 和 `文格等宽 NF`。其他宽度和圆体把宽度或设计加进名字，例如 `WenGrid Mono Condensed NF`、`WenGrid Mono Rounded`。

### VS Code

`settings.json`：

```jsonc
{
  "editor.fontFamily": "'WenGrid Mono', monospace",
  // VS Code 默认关闭连字，true 打开。
  "editor.fontLigatures": true,
  // 或者列出要开的特性，保留 'calt' 才有连字：
  // "editor.fontLigatures": "'calt', 'ss01', 'ss02'",
  "terminal.integrated.fontFamily": "'WenGrid Mono NF'"
}
```

### JetBrains IDE

设置 → 编辑器 → 字体，字体选 `WenGrid Mono`，勾选“启用连字”。终端字体在 设置 → 编辑器 → 配色方案 → 控制台字体 中设置。

### Zed

`settings.json`：

```jsonc
{
  "buffer_font_family": "WenGrid Mono",
  "buffer_font_features": { "calt": true, "ss02": true },
  "terminal": { "font_family": "WenGrid Mono NF" }
}
```

### 终端

| 终端 | 设置 |
|---|---|
| Ghostty | `font-family = WenGrid Mono NF` |
| kitty | `font_family WenGrid Mono NF` |
| WezTerm | `config.font = wezterm.font("WenGrid Mono NF")` |
| Alacritty | `[font.normal]` `family = "WenGrid Mono NF"` |
| Windows Terminal | `"font": { "face": "WenGrid Mono NF" }` |

打开可选特性：Ghostty 写 `font-feature = ss02`，kitty 写 `font_features WenGridMonoNF-Regular +ss02`（按 PostScript 名逐个样式设置），WezTerm 写 `config.harfbuzz_features = { "ss02" }`，Windows Terminal 写 `"features": { "ss02": 1 }`。

关闭连字：Ghostty 写 `font-feature = -calt`，kitty 写 `disable_ligatures always`，WezTerm 写 `config.harfbuzz_features = { "calt=0" }`。

## 字体族与样式

![五种宽度、黑体与圆体、可选特性、单色 emoji 和窄宽度的 NF](specimen/variants.png)

每种宽度和设计都有一对字体族：不带 NF 的用于编辑器，带 NF 的用于终端。

| 字体族 | 中文名 | 中文字形 | 字符格宽 |
|---|---|---|---|
| `WenGrid Mono` / `WenGrid Mono NF` | 文格等宽 | 文渊黑体 | 600 |
| `WenGrid Mono SemiCondensed` / `… NF` | 文格等宽 半窄 | 文渊黑体 Flex，按宽度收窄 | 562 |
| `WenGrid Mono Condensed` / `… NF` | 文格等宽 窄 | 同上 | 525 |
| `WenGrid Mono ExtraCondensed` / `… NF` | 文格等宽 特窄 | 同上 | 488 |
| `WenGrid Mono UltraCondensed` / `… NF` | 文格等宽 超窄 | 同上 | 450 |
| `WenGrid Mono Rounded` / `… NF` | 文格等宽 圆体 | 文渊圆体 | 600 |

NF 版的中文名在后面加 NF，例如 `文格等宽 窄 NF`。

每个字体族都有 9 个字重，每个字重有正体和斜体：

| 字重 | CSS `font-weight` | 常规宽度的文件 |
|---|---|---|
| Thin | 100 | `WenGridMono-Thin.ttc` |
| ExtraLight | 200 | `WenGridMono-ExtraLight.ttc` |
| Light | 300 | `WenGridMono-Light.ttc` |
| Regular | 400 | `WenGridMono-Regular.ttc` |
| Medium | 500 | `WenGridMono-Medium.ttc` |
| SemiBold | 600 | `WenGridMono-SemiBold.ttc` |
| Bold | 700 | `WenGridMono-Bold.ttc` |
| ExtraBold | 800 | `WenGridMono-ExtraBold.ttc` |
| Black | 900 | `WenGridMono-Black.ttc` |

文件名的格式是 `<系列>-<字重>.ttc`，系列为 `WenGridMono`、`WenGridMonoSemiCondensed`、`WenGridMonoCondensed`、`WenGridMonoExtraCondensed`、`WenGridMonoUltraCondensed`、`WenGridMonoRounded`，共 6 × 9 = 54 个文件。每个文件的 4 个样式共用一套字形，中文字形只存一份。

| 系列 | 9 个字重合计 |
|---|---|
| 常规宽度 `WenGridMono` | 137 MB |
| 每种窄宽度 | 136–137 MB |
| 圆体 `WenGridMonoRounded` | 196 MB（圆体的曲线点更多） |

只认旧式字体族名的程序（例如部分 Windows 程序）里，Regular 和 Bold 以外的字重显示为单独的字体族，例如 `WenGrid Mono Light`。

## OpenType 特性

| 特性 | 默认 | 效果 | 提供范围 |
|---|---|---|---|
| `calt` | 开 | OpenMono 的代码连字，如 `->` `=>` `!=` `<=`。每个连字仍占原来的格数 | 全部字体族 |
| `cv01` | 关 | 数字 0 由带点改为带长斜线 | 全部字体族 |
| `cv02` | 关 | 双层 a 改为单层 a | 全部字体族 |
| `cv03` | 关 | f 改为带尾的写法，横画在 x 高度 | 全部字体族 |
| `cv04` | 关 | 单层 g 改为双层 g | 全部字体族 |
| `ss01` | 关 | 弯引号 `“” ‘’` 改用文渊黑体的全角字形，占两格。英文撇号 `’` 也会变成全角 | 只在 WenGrid Mono 中提供。NF 的非中文字符必须占一格，所以不提供 |
| `ss02` | 关 | `，。、．` 在两格中水平、垂直都居中，`！：；？` 水平居中，即繁体中文的标点位置 | 全部字体族 |

`calt` 和 `cv01`–`cv04` 来自 OpenMono，连字的完整列表见 [OpenMono 的说明](https://github.com/anomalyco/openmono#ligatures)。

用法示例：VS Code 中设置 `"editor.fontLigatures": "'calt', 'ss01', 'ss02'"`，CSS 中写 `font-feature-settings: "ss01", "ss02"`，Ghostty 中写 `font-feature = ss02`。

## 字符与字形

![左为 Maple Mono NF CN，右为 WenGrid Mono：同一段代码、表格和中文标点在字符网格上的对齐情况](specimen/compare-regular.png)

- **中文**：包含 CJK 统一汉字基本区和扩展 A 区，以及 CJK 标点、全角形式、假名、注音、部首、笔画、带圈字符、兼容汉字等区块。扩展 B 区及以后的汉字没有收录，以控制文件大小。
- **字形来源**：OpenMono 已有的码位使用 OpenMono 的字形，只有省略号 `…`（U+2026）和破折号 `—`（U+2014）改用文渊黑体的中文字形。这两个字符的宽度沿用 OpenMono：WenGrid Mono 中占两格，NF 中占一格。
- **斜体**：只倾斜西文，汉字保持直立。
- **emoji**：单色，来自 Noto Emoji，只补 OpenMono 和文渊没有的码位。按 Unicode 东亚宽度属性，宽 emoji（😀 🚀 等）占两格，其余（❤ ☺ 等）占一格。肤色、家庭等 ZWJ 组合、旗帜和键帽序列都会合成一个字形。
- **Nerd Font 图标**：只在 NF 中提供，每个图标占一格。窄宽度下图标按比例缩小；Powerline 分隔符、制表符、进度条只横向收窄，仍然填满整格。
- **hinting**：西文由 ttfautohint 生成 hinting，Windows 等低分辨率环境下的小字号更清晰。中文、Nerd 图标和 emoji 不加 hinting：ttfautohint 会把汉字当成西文处理，文件大小也会翻倍。

### 已知限制

- 4 个样式共用字形，所以缺字时显示的方框（`.notdef`）是正体的，在斜体里也不倾斜。
- Chrome 遇到 `#️⃣`、`✅` 这类带默认彩色样式的字符时，仍可能改用系统的彩色 emoji 字体。
- 窄宽度和圆体的部分粗字重，中文比西文略淡，见 [中文的制作方法](#中文)。

## 网页字体

`WenGridMonoWeb-<版本>.zip` 是切分好的常规宽度 WOFF2 文件，每个字体族的每个字重配一个 CSS 文件，例如 `WenGridMono-Regular.css`、`WenGridMonoNF-Bold.css`。每个 CSS 文件同时声明正体和斜体。

```html
<link rel="stylesheet" href="web/WenGridMono-Regular.css">
<style>
  code, pre {
    font-family: "WenGrid Mono", ui-monospace, monospace;
    font-feature-settings: "calt", "ss02";
  }
</style>
```

浏览器只下载页面实际用到的部分，依据是各文件声明的 `unicode-range`：

| 文件 | 内容 | 大小（Regular） |
|---|---|---|
| `base` | 西文、符号 | 250 KB |
| `cjk1` | GB 2312 一级汉字（3755 个常用字）、中文标点、假名等 | 592 KB |
| `cjk2` | GB 2312 二级汉字 | 483 KB |
| `cjk3`、`cjk4` | 基本区其余汉字 | 931 KB、1.3 MB |
| `cjk5` | 扩展 A 区 | 1.1 MB |
| `emoji` | emoji | 398 KB |
| `icons` | Nerd Font 图标（NF） | 929 KB |

普通中文页面一般只需要 `base` 和 `cjk1`，约 840 KB。中文、emoji 文件由正体、斜体和 NF 共用。每个 CSS 文件约 160 KB，gzip 压缩后约 64 KB。

## 从源码构建

需要 [uv](https://docs.astral.sh/uv/)（Python 3.11 及以上）。

```sh
uv run build.py                                      # 构建全部 54 个集合文件，输出到 dist/
uv run build.py --series default --weight Regular    # 只构建指定系列和字重
uv run build.py fonts web package                    # 另外生成网页字体，并打包到 dist/release/
uv run build.py --scale 0.96 --shift-y -10           # 调整中文的缩放和纵向偏移
uv run specimen.py                                   # 生成 specimen/ 下的三张图
```

`--series` 可选 `default`、`semicondensed`、`condensed`、`extracondensed`、`ultracondensed`、`rounded`，可以重复。默认同时运行 4 个构建任务（`--jobs`），每个任务最多占用约 1.5 GB 内存。在 16 核机器上，完整构建约 25 分钟，网页字体约 6 分钟。

本地安装刚构建的字体：

```sh
mkdir -p ~/.local/share/fonts/WenGridMono
cp dist/WenGridMono-*.ttc ~/.local/share/fonts/WenGridMono/   # 全部安装时换成 dist/*.ttc
fc-cache -f ~/.local/share/fonts/WenGridMono
```

`package` 生成 4 个压缩包：常规宽度（78 MB）、窄宽度（308 MB）、圆体（103 MB）、网页字体（70 MB）。每个压缩包都附带 `OFL.txt` 和 `README.md`。`--series` 可以限制打包的系列，例如 `uv run build.py package --series default` 只打包常规宽度和网页字体。

| 路径 | 内容 |
|---|---|
| [`build.py`](build.py) | 构建脚本：下载源字体、合并字形、生成集合文件、网页字体和压缩包 |
| [`specimen.py`](specimen.py) | 生成 [`specimen/`](specimen/) 下的宣传图和对比图 |
| [`SHA256SUMS`](SHA256SUMS) | 固定版本的源字体及其 sha256。源字体下载到 `sources/`，校验不通过就中止构建 |
| [`.github/workflows/build.yml`](.github/workflows/build.yml) | CI，见 [校验](#校验) |
| `dist/` | 构建产物：`*.ttc`、`web/`、`release/` |

### 制作方法

#### 中文

1. **按灰度选字重**：对每个字重，在文渊可变字体中选取字重值。灰度指一段文字的平均着墨面积：中文取 148 个常用字和编程常用词，按两格宽计算；西文取 181 个代码里常见的字母，按一格宽计算。中西文灰度的比值以 Maple Mono NF CN 7.9 为目标：用同样的方法测量 Maple 各字重，做线性拟合，得到从 Thin 的 1.182 逐渐升到 Black 的 1.284。按这个目标，常规宽度 Regular 的中文字重值为 437，Bold 为 674，Black 为 869。
   - Thin 需要的中文比文渊最细的字重（100）还细，所以由字重 100 和 200 的轮廓线性外推得到（字重值约为 −6），外推后中文竖画宽 18，西文为 20。
   - 窄宽度的西文更黑，粗字重上文渊即使用到最粗的 900 也达不到目标：Condensed Black 为 1.225，ExtraCondensed ExtraBold 和 Black 为 1.263、1.179，UltraCondensed ExtraBold 和 Black 为 1.206、1.128，圆体 Black 为 1.258。这几个样式的中文比西文略淡。
2. **缩放**：以表意字框中心为基准缩放到 0.94，使文渊的大写高度 733 对应到 OpenMono 的 690，然后下移 20。在所有字重、宽度和圆体中，汉字中心都比西文大写字母的中心高 14–15 单位。
3. **放进格子**：居中放进两格宽的格子，半角字形放进一格。窄宽度改用文渊黑体 Flex 的宽度轴，宽度值取字符格宽 ÷ 6（例如 Condensed 为 87.5），所以汉字两侧的留白比例和常规宽度相同。省略号和破折号按 OpenMono 原来的字宽重新排布：破折号横向拉伸；省略号只按比例调整点的位置，点的形状不变。

#### NF

OpenMono Nerd 只发布了常规宽度的 Regular、Bold 两个字重，NF 的其他样式按下面的方法生成：

1. 以 OpenMono 同宽度、同字重的文件为底。
2. 在 OpenMono 中占两格的箭头、几何图形等符号，换成 OpenMono 自带的单格字形（OpenType 特性 `NWID` 提供的替代字形）。
3. Nerd Font 图标，以及 OpenMono 没有的状态符号（`✓`、`✗`、`⚠`、盲文点阵等），从字重最接近的 OpenMono Nerd 文件复制：Thin–Medium 取 Regular，SemiBold–Black 取 Bold。窄宽度下，图标按比例缩小到一格宽；Powerline 分隔符、制表符、进度条需要填满整格，所以只横向收窄。
4. 和 OpenMono Nerd 一样，去掉无法放进一格的长箭头 `⟵ ⟶ ⟷`。

需要做哪些替换，是通过逐个对比 OpenMono 和 OpenMono Nerd 的 Regular 文件得到的。用同样的方法生成 Regular 和 Bold，结果和官方 OpenMono Nerd 的每个字形都一致。

#### emoji

1. **选字重**：使用 Noto Emoji 可变字体，字重值与 WenGrid 相同，超出 Noto Emoji 字重范围（300–700）的取最近的端点。
2. **缩放与对齐**：按格宽缩放，宽 emoji 填满两格，其余填满一格，中心与汉字中心对齐。
3. **组合序列**：Noto Emoji 的组合规则（`ccmp` 特性）也一并并入。序列开头是 OpenMono 已有的字符时（例如键帽序列开头的 `#`），规则改为从 OpenMono 的字形开始匹配。

### 校验

- **OTS**（Chrome、Firefox 加载字体时用的检查器）：构建时检查每个集合文件，不通过就中止构建。
- **fontbakery**：`check-universal` 只接受单个字体文件，需要先把集合里的样式导出成 TTF 再检查。和 OpenMono 原版相比，只多出下面几项，都是有意为之或无法避免：
  - `file_size` FAIL：单个样式约 13 MB，主要是汉字。实际分发的是集合文件，中文字形只存一份。
  - `cjk_chws_feature` WARN：`chws` 特性会压缩相邻标点的间距，破坏等宽网格，所以不加。
  - `xavgcharwidth` WARN：`xAvgCharWidth` 固定为一格宽（常规宽度为 600），和 Maple Mono CN、OpenMono Nerd 一样。按全部字形算出的平均值约 1120，有的程序会用这个值决定字符格宽度，格子就会宽一倍。
  - 其余 WARN（`linegaps`、`monospace`、`contour_count`、`math_signs_width` 等）在 OpenMono 原版里就有。
- **CI**：每次推送都会构建常规宽度的字体（WenGrid Mono 和 NF）和网页字体，运行 fontbakery（排除 `file_size`），并上传压缩包。推送 `v*` 标签时会创建 GitHub Release，只附常规宽度和网页字体两个压缩包。

## 致谢

- [OpenMono](https://github.com/anomalyco/openmono)：Anomaly，基于 Belleve Invis 的 [Iosevka](https://github.com/be5invis/Iosevka)。西文、符号、连字和 OpenMono Nerd 的图标与单格符号。
- [文渊黑体、文渊圆体](https://github.com/takushun-wu/WenYuanFonts)：Takushun Wu，基于 Adobe 的思源黑体。中文字形。
- [Noto Emoji](https://github.com/googlefonts/noto-emoji)：Google。单色 emoji。
- [Nerd Fonts](https://www.nerdfonts.com)：Ryan L McIntyre 收集的图标。
- [Maple Mono](https://github.com/subframe7536/maple-font)：中西文灰度比例的参照。
- [fontTools](https://github.com/fonttools/fonttools)、[ttfautohint](https://freetype.org/ttfautohint/)、[OpenType Sanitizer](https://github.com/khaledhosny/ots)、[fontbakery](https://github.com/fonttools/fontbakery)：构建与校验工具。

## 许可

文格等宽以 [SIL Open Font License 1.1](OFL.txt) 发布，[`OFL.txt`](OFL.txt) 中有完整的版权声明和许可文本。

可以把字体用于任何用途，包括商业用途；可以随应用、网站和文档一起分发；可以修改字体，并以同一许可分享修改后的版本；但不能单独出售字体本身。

按照文渊字体的保留字体名条款，衍生字体不能使用“WenYuan Sans / 文渊黑体”、“WenYuan Rounded / 文渊圆体”等名称，所以本字体命名为 WenGrid Mono。
