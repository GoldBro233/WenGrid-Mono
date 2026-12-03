# WenGrid Mono 文格等宽

“Wen” 取自文渊黑体 WenYuan，“Grid” 指终端和编辑器里的字符网格。

WenGrid Mono 的西文和符号来自 [OpenMono](https://github.com/anomalyco/openmono)，中文来自 [文渊黑体 WenYuan Sans SC](https://github.com/takushun-wu/WenYuanFonts)。西文占 600 单位宽，中文占 1200，正好是西文的两倍。

![WenGrid Mono 宣传图](specimen/poster.png)

| 字体族 | 西文来源 | 样式 | 用途 |
|---|---|---|---|
| `WenGrid Mono` / 文格等宽 | OpenMono | Thin–Black 共 9 个字重 × 正体、斜体 | 编辑器（箭头、`…`、`—` 等符号占两格） |
| `WenGrid Mono NF` / 文格等宽 NF | OpenMono Nerd | Thin–Black 共 9 个字重 × 正体、斜体 | 终端（Nerd Font 图标，除汉字外的字符都占一格） |

- 中文部分包含 CJK 统一汉字基本区和扩展 A 区，还有 CJK 标点、全角形式、假名、注音、部首、笔画、带圈字符、兼容汉字等区块。
- OpenMono 已有的码位使用 OpenMono 的字形，只有省略号 `…`（U+2026）和破折号 `—`（U+2014）改用文渊黑体的中文字形。这两个字符的宽度沿用 OpenMono：WenGrid Mono 中占两格，NF 中占一格。
- 斜体只倾斜西文，汉字保持直立。

## 构建

```sh
uv run build.py                               # 构建所有字体族、字重和斜体，输出到 dist/
uv run build.py --variant nf --weight Bold    # 只构建 NF 的 Bold 和 Bold Italic
uv run build.py --scale 0.96 --shift-y -10    # 调整中文的缩放和纵向偏移
uv run specimen.py                            # 生成 specimen/poster.png 和 specimen/compare-regular.png
```

源字体按 `build.py` 里固定的版本下载到 `sources/`，下载后会校验 sha256。

中文字形的处理步骤：

1. 对每个字重，按灰度在文渊黑体可变字体中选取字重值。灰度指一段文字的平均着墨面积：中文取 148 个常用字和编程常用词，按两格宽计算；西文取 181 个代码里常见的字母，按一格宽计算。中西文灰度的比值以 Maple Mono NF CN 7.9 为目标，用同样的方法测量 Maple 各字重并做线性拟合，从 Thin 的 1.182 逐渐升到 Black 的 1.284。按这个目标，Regular 的中文字重值为 437，Bold 为 674，Black 为 869。Thin 需要的中文比文渊最细的字重（100）还细，所以由字重 100 和 200 的轮廓线性外推得到（字重值约为 −6），外推后中文竖画宽 18，西文为 20。
2. 以表意字框中心为基准缩放到 0.94，使文渊的大写高度 733 对应到 OpenMono 的 690，然后下移 20。
3. 居中放进 1200 宽的格子（半角字形放进 600 宽的格子）。省略号和破折号按 OpenMono 原来的字宽重新排布：破折号横向拉伸；省略号只按比例调整点的位置，点的形状不变。

OpenMono Nerd 只发布了 Regular、Bold 两个字重，NF 的其余字重按下面的方法生成：

1. 以 OpenMono 同字重的文件为底。
2. 在 OpenMono 中占两格的箭头、几何图形等符号，换成 OpenMono 自带的单格字形（OpenType 特性 `NWID` 提供的替代字形）。
3. Nerd Font 图标，以及 OpenMono 没有的状态符号（`✓`、`✗`、`⚠`、盲文点阵等），从字重最接近的 OpenMono Nerd 文件复制：Thin–Medium 取 Regular，SemiBold–Black 取 Bold。
4. 和 OpenMono Nerd 一样，去掉无法放进一格的长箭头 `⟵ ⟶ ⟷`。

需要做哪些替换，是通过逐个对比 OpenMono 和 OpenMono Nerd 的 Regular 文件得到的。用同样的方法生成 Regular 和 Bold，结果和官方 OpenMono Nerd 的每个字形都一致。

## 许可

SIL Open Font License 1.1，见 [OFL.txt](OFL.txt)。按照文渊字体的保留字体名条款，衍生字体不能使用 “WenYuan Sans / 文渊黑体” 等名称，所以本字体命名为 WenGrid Mono。
