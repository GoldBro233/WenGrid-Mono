# WenGrid Mono 文格等宽

“Wen” 取自文渊黑体 WenYuan，“Grid” 指终端和编辑器里的字符网格。

WenGrid Mono 的西文和符号来自 [OpenMono](https://github.com/anomalyco/openmono)，中文来自 [文渊黑体 WenYuan Sans SC](https://github.com/takushun-wu/WenYuanFonts)，emoji 来自 [Noto Emoji](https://github.com/googlefonts/noto-emoji)。每个汉字的宽度正好是两个西文字符：常规宽度下西文占 600 单位，中文占 1200。

![WenGrid Mono 宣传图](specimen/poster.png)

## 字体族

每种宽度和设计都有一对字体族：不带 NF 的用于编辑器，带 NF 的用于终端。每个字体族都有 Thin–Black 9 个字重，每个字重有正体和斜体。

| 字体族 | 中文 | 字符格宽 |
|---|---|---|
| `WenGrid Mono` / `WenGrid Mono NF` | 文渊黑体 | 600 |
| `WenGrid Mono SemiCondensed` / `… NF` | 文渊黑体 Flex，按宽度收窄 | 562 |
| `WenGrid Mono Condensed` / `… NF` | 同上 | 525 |
| `WenGrid Mono ExtraCondensed` / `… NF` | 同上 | 488 |
| `WenGrid Mono UltraCondensed` / `… NF` | 同上 | 450 |
| `WenGrid Mono Rounded` / `… NF` | 文渊圆体 | 600 |

中文名依次为文格等宽、文格等宽 半窄、窄、特窄、超窄、文格等宽 圆体，NF 版在名称后加 NF。

两种字体族的区别：

- **WenGrid Mono**：箭头、`…`、`—` 等符号沿用 OpenMono 的宽度，占两格。
- **WenGrid Mono NF**：除汉字和宽 emoji 外，所有字符都占一格；另外带有 Nerd Font 图标。

![宽度、圆体、可选特性与 emoji](specimen/variants.png)

- **中文**：包含 CJK 统一汉字基本区和扩展 A 区，以及 CJK 标点、全角形式、假名、注音、部首、笔画、带圈字符、兼容汉字等区块。扩展 B 区及以后的汉字没有收录，以控制文件大小。
- **字形来源**：OpenMono 已有的码位使用 OpenMono 的字形，只有省略号 `…`（U+2026）和破折号 `—`（U+2014）改用文渊黑体的中文字形。这两个字符的宽度沿用 OpenMono：WenGrid Mono 中占两格，NF 中占一格。
- **斜体**：只倾斜西文，汉字保持直立。
- **emoji**：单色，来自 Noto Emoji，只补 OpenMono 和文渊没有的码位。按 Unicode 东亚宽度属性，宽 emoji（😀 🚀 等）占两格，其余（❤ ☺ 等）占一格。肤色、家庭等 ZWJ 组合、旗帜和键帽序列都会合成一个字形。Chrome 遇到 `#️⃣`、`✅` 这类带默认彩色样式的字符时，仍可能改用系统的彩色 emoji 字体。
- **hinting**：西文由 ttfautohint 生成 hinting，Windows 等低分辨率环境下的小字号更清晰。中文、Nerd 图标和 emoji 不加 hinting：ttfautohint 会把汉字当成西文处理，文件大小也会翻倍。

### 可选特性

| 特性 | 效果 | 提供范围 |
|---|---|---|
| `ss01` | 弯引号 `“” ‘’` 改用文渊黑体的全角字形，占两格 | 只在 WenGrid Mono 中提供，NF 不提供：NF 的非中文字符必须占一格。注意英文撇号 `’` 也会变成全角 |
| `ss02` | `，。、．` 在两格中水平、垂直都居中，`！：；？` 水平居中，即繁体中文的标点位置 | 全部字体族 |

用法示例：VS Code 中设置 `"editor.fontLigatures": "'ss01', 'ss02'"`，CSS 中写 `font-feature-settings: "ss01", "ss02"`，Ghostty 中写 `font-feature = ss02`。

## 文件与安装

每种宽度或设计的每个字重是一个字体集合文件 `dist/<系列>-<字重>.ttc`，例如 `WenGridMono-Regular.ttc`、`WenGridMonoCondensed-Bold.ttc`、`WenGridMonoRounded-Light.ttc`，共 6 × 9 = 54 个文件。每个文件包含 4 个样式（WenGrid Mono 和 NF 版，各有正体和斜体），4 个样式共用一套字形，中文字形只存一份。

| 系列 | 9 个字重合计 |
|---|---|
| 常规宽度 `WenGridMono` | 137 MB |
| 每种窄宽度 | 136–137 MB |
| 圆体 `WenGridMonoRounded` | 196 MB（圆体的曲线点更多） |

只装常规宽度：

```sh
mkdir -p ~/.local/share/fonts/WenGridMono
cp dist/WenGridMono-*.ttc ~/.local/share/fonts/WenGridMono/
fc-cache -f ~/.local/share/fonts/WenGridMono
```

全部安装时，把 `WenGridMono-*.ttc` 换成 `*.ttc`。

限制：4 个样式共用字形，所以缺字时显示的方框（`.notdef`）是正体的，在斜体里也不倾斜。

### 网页

`uv run build.py web` 会把常规宽度切分成 WOFF2 文件，输出到 `dist/web/`，每个字体族的每个字重配一个 CSS 文件，例如 `WenGridMono-Regular.css`、`WenGridMonoNF-Bold.css`：

```html
<link rel="stylesheet" href="web/WenGridMono-Regular.css">
<style>code, pre { font-family: "WenGrid Mono", monospace; }</style>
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

## 校验

- **OTS**（Chrome、Firefox 加载字体时用的检查器）：构建时检查每个集合文件，不通过就中止构建。
- **fontbakery**：`check-universal` 只接受单个字体文件，需要先把集合里的样式导出成 TTF 再检查。和 OpenMono 原版相比，只多出下面几项，都是有意为之或无法避免：
  - `file_size` FAIL：单个样式约 13 MB，主要是汉字。实际分发的是集合文件，中文字形只存一份。
  - `cjk_chws_feature` WARN：`chws` 特性会压缩相邻标点的间距，破坏等宽网格，所以不加。
  - `xavgcharwidth` WARN：`xAvgCharWidth` 固定为一格宽（常规宽度为 600），和 Maple Mono CN、OpenMono Nerd 一样。按全部字形算出的平均值约 1120，有的程序会用这个值决定字符格宽度，格子就会宽一倍。
  - 其余 WARN（`linegaps`、`monospace`、`contour_count`、`math_signs_width` 等）在 OpenMono 原版里就有。
- **CI**：`.github/workflows/build.yml` 在每次推送时构建常规宽度的字体（WenGrid Mono 和 NF）和网页字体，运行 fontbakery（排除 `file_size`），并上传压缩包。推送 `v*` 标签时会创建 GitHub Release，只附常规宽度和网页字体两个压缩包；窄宽度和圆体需要在本地构建。

## 构建

```sh
uv run build.py                                      # 构建全部 54 个集合文件，输出到 dist/
uv run build.py --series default --weight Regular    # 只构建指定系列和字重
uv run build.py fonts web package                    # 另外生成网页字体，并打包到 dist/release/
uv run build.py --scale 0.96 --shift-y -10           # 调整中文的缩放和纵向偏移
uv run specimen.py                                   # 生成 specimen/ 下的三张图
```

`--series` 可选 `default`、`semicondensed`、`condensed`、`extracondensed`、`ultracondensed`、`rounded`。默认同时运行 4 个构建任务（`--jobs`），每个任务最多占用约 1.5 GB 内存。在 16 核机器上，完整构建约 25 分钟，网页字体约 6 分钟。

源字体按 [`SHA256SUMS`](SHA256SUMS) 里固定的版本下载到 `sources/`，下载后会校验 sha256。

`package` 生成 4 个压缩包：常规宽度（78 MB）、窄宽度（308 MB）、圆体（103 MB）、网页字体（70 MB）。每个压缩包都附带 `OFL.txt` 和 `README.md`。`--series` 可以限制打包的系列，例如 `uv run build.py package --series default` 只打包常规宽度和网页字体。

### 中文

1. **按灰度选字重**：对每个字重，在文渊可变字体中选取字重值。灰度指一段文字的平均着墨面积：中文取 148 个常用字和编程常用词，按两格宽计算；西文取 181 个代码里常见的字母，按一格宽计算。中西文灰度的比值以 Maple Mono NF CN 7.9 为目标：用同样的方法测量 Maple 各字重，做线性拟合，得到从 Thin 的 1.182 逐渐升到 Black 的 1.284。按这个目标，常规宽度 Regular 的中文字重值为 437，Bold 为 674，Black 为 869。
   - Thin 需要的中文比文渊最细的字重（100）还细，所以由字重 100 和 200 的轮廓线性外推得到（字重值约为 −6），外推后中文竖画宽 18，西文为 20。
   - 窄宽度的西文更黑，粗字重上文渊即使用到最粗的 900 也达不到目标：Condensed Black 为 1.225，ExtraCondensed ExtraBold 和 Black 为 1.263、1.179，UltraCondensed ExtraBold 和 Black 为 1.206、1.128，圆体 Black 为 1.258。这几个样式的中文比西文略淡。
2. **缩放**：以表意字框中心为基准缩放到 0.94，使文渊的大写高度 733 对应到 OpenMono 的 690，然后下移 20。在所有字重、宽度和圆体中，汉字中心都比西文大写字母的中心高 14–15 单位。
3. **放进格子**：居中放进两格宽的格子，半角字形放进一格。窄宽度改用文渊黑体 Flex 的宽度轴，宽度值取字符格宽 ÷ 6（例如 Condensed 为 87.5），所以汉字两侧的留白比例和常规宽度相同。省略号和破折号按 OpenMono 原来的字宽重新排布：破折号横向拉伸；省略号只按比例调整点的位置，点的形状不变。

### NF

OpenMono Nerd 只发布了常规宽度的 Regular、Bold 两个字重，NF 的其他样式按下面的方法生成：

1. 以 OpenMono 同宽度、同字重的文件为底。
2. 在 OpenMono 中占两格的箭头、几何图形等符号，换成 OpenMono 自带的单格字形（OpenType 特性 `NWID` 提供的替代字形）。
3. Nerd Font 图标，以及 OpenMono 没有的状态符号（`✓`、`✗`、`⚠`、盲文点阵等），从字重最接近的 OpenMono Nerd 文件复制：Thin–Medium 取 Regular，SemiBold–Black 取 Bold。窄宽度下，图标按比例缩小到一格宽；Powerline 分隔符、制表符、进度条需要填满整格，所以只横向收窄。
4. 和 OpenMono Nerd 一样，去掉无法放进一格的长箭头 `⟵ ⟶ ⟷`。

需要做哪些替换，是通过逐个对比 OpenMono 和 OpenMono Nerd 的 Regular 文件得到的。用同样的方法生成 Regular 和 Bold，结果和官方 OpenMono Nerd 的每个字形都一致。

### emoji

1. **选字重**：使用 Noto Emoji 可变字体，字重值与 WenGrid 相同，超出 Noto Emoji 字重范围（300–700）的取最近的端点。
2. **缩放与对齐**：按格宽缩放，宽 emoji 填满两格，其余填满一格，中心与汉字中心对齐。
3. **组合序列**：Noto Emoji 的组合规则（`ccmp` 特性）也一并并入。序列开头是 OpenMono 已有的字符时（例如键帽序列开头的 `#`），规则改为从 OpenMono 的字形开始匹配。

## 许可

SIL Open Font License 1.1，见 [OFL.txt](OFL.txt)。按照文渊字体的保留字体名条款，衍生字体不能使用 “WenYuan Sans / 文渊黑体”、“WenYuan Rounded / 文渊圆体” 等名称，所以本字体命名为 WenGrid Mono。
