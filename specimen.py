#!/usr/bin/env python3
"""Render WenGrid Mono specimens with headless Chromium.

specimen/poster.png          promo poster for WenGrid Mono and WenGrid Mono NF
specimen/compare-regular.png Maple Mono NF CN Regular next to WenGrid Mono Regular
"""

from __future__ import annotations

import argparse
import html
import subprocess
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont

from build import CJK_RANGES, DIST_DIR, FACES, FILE_FAMILY, VARIANTS, VERSION, WEIGHTS, style_token

ROOT = Path(__file__).resolve().parent
BUILD_DIR = ROOT / "build"
OUT_DIR = ROOT / "specimen"

WEIGHT_VALUES = dict(zip(WEIGHTS, range(100, 1000, 100)))

# ---------------------------------------------------------------- helpers


def cells(text: str) -> int:
    return sum(2 if any(lo <= ord(ch) <= hi for lo, hi in CJK_RANGES) else 1 for ch in text)


def pad(text: str, width: int) -> str:
    return text + " " * (width - cells(text))


def collection(weight: str) -> Path:
    return DIST_DIR / f"{FILE_FAMILY}-{weight}.ttc"


def face_file(face_dir: Path, weight: str, variant, italic: bool) -> Path:
    """The face of `weight`'s collection as a single TTF: Chromium's @font-face takes only face 0."""
    out = face_dir / f"{variant.ps_family}-{style_token(weight, italic)}.ttf"
    if not out.exists():
        face = TTFont(collection(weight), fontNumber=FACES.index((variant, italic)), recalcBBoxes=False,
                      recalcTimestamp=False)
        face.save(out)
    return out


def stem(weight: str, char: str) -> int:
    font = TTFont(collection(weight), fontNumber=0)
    glyph = font["glyf"][font.getBestCmap()[ord(char)]]
    return glyph.xMax - glyph.xMin


def font_faces(face_dir: Path) -> str:
    rules = []
    for variant in VARIANTS.values():
        for weight in WEIGHTS:
            for italic in (False, True):
                path = face_file(face_dir, weight, variant, italic)
                rules.append(
                    f'@font-face {{ font-family: "{variant.family}"; src: url("{path.as_uri()}"); '
                    f"font-weight: {WEIGHT_VALUES[weight]}; font-style: {'italic' if italic else 'normal'}; }}"
                )
    return "\n".join(rules)


def screenshot(page: str, name: str, width: int, height: int) -> Path:
    BUILD_DIR.mkdir(exist_ok=True)
    OUT_DIR.mkdir(exist_ok=True)
    page_path = BUILD_DIR / f"{name}.html"
    page_path.write_text(page, encoding="utf-8")
    out = OUT_DIR / f"{name}.png"
    subprocess.run(
        [
            "chromium",
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--allow-file-access-from-files",
            "--force-device-scale-factor=2",
            f"--window-size={width},{height}",
            "--virtual-time-budget=8000",
            f"--screenshot={out}",
            page_path.as_uri(),
        ],
        check=True,
        capture_output=True,
    )
    print(out.relative_to(ROOT))
    return out


def esc(text: str) -> str:
    return html.escape(text, quote=False)


# ---------------------------------------------------------------- poster

EDITOR_LINES = [
    '<i class="c">// 文格等宽：每个汉字恰好占两个字符格</i>',
    '<b class="k">type</b> <span class="t">字重</span> = <span class="s">"Thin"</span> | <span class="s">"Regular"</span> | <span class="s">"Black"</span>;',
    "",
    '<b class="k">export function</b> <span class="f">补齐</span>(text: <span class="t">string</span>, width = <span class="n">32</span>): <span class="t">string</span> {',
    '  <b class="k">const</b> cells = [...text].<span class="f">reduce</span>(',
    '    (n, ch) =&gt; n + (<span class="s">/\\p{Script=Han}/u</span>.<span class="f">test</span>(ch) ? <span class="n">2</span> : <span class="n">1</span>), <span class="n">0</span>);',
    '  <b class="k">return</b> cells &gt;= width ? text : text + <span class="s">" "</span>.<span class="f">repeat</span>(width - cells);',
    "}",
    "",
    '<i class="c">// 中文标点：，。；：？！“引号”（括号）……——</i>',
    'console.<span class="f">log</span>(<span class="f">补齐</span>(<span class="s">"你好，世界！"</span>, <span class="n">16</span>)); <i class="c">// =&gt; "你好，世界！    "</i>',
    'console.<span class="f">log</span>(<span class="n">1</span> !== <span class="n">2</span> &amp;&amp; <span class="n">3</span> &lt;= <span class="n">4</span>); <i class="c">// 连字：!== &amp;&amp; &lt;= =&gt; -&gt;</i>',
]


def terminal_html() -> str:
    table = [
        "┌───────────┬──────────┬──────────┐",
        f"│ {pad('字重', 9)} │ {pad('西文竖画', 8)} │ {pad('中文竖画', 8)} │",
        "├───────────┼──────────┼──────────┤",
    ]
    for weight in ("Thin", "Light", "Regular", "Bold", "Black"):
        table.append(f"│ {pad(weight, 9)} │ {pad(str(stem(weight, '|')), 8)} │ {pad(str(stem(weight, '丨')), 8)} │")
    table.append("└───────────┴──────────┴──────────┘")

    files = [
        ("\uf07b", "dir", "dist/", "字体产物：9 个 TTC，36 个样式"),
        ("\ue73c", "py", "build.py", "构建脚本"),
        ("\ue73c", "py", "specimen.py", "宣传图与对比图"),
        ("\uf48a", "md", "README.md", "说明文档"),
        ("\U000f05d1", "lic", "OFL.txt", "SIL 开源字体许可证"),
    ]
    listing = [
        f'<span class="{cls}">{icon} {esc(pad(name, 12))}</span><span class="dim">{esc(note)}</span>'
        for icon, cls, name, note in files
    ]
    prompt = (
        '<span class="seg1">\uf303 \uf07c ~/Coding/wengrid-mono </span>'
        '<span class="sep1">\ue0b0</span>'
        '<span class="seg2"> \ue0a0 main \uf00c </span>'
        '<span class="sep2">\ue0b0</span>'
    )
    lines = [
        prompt,
        '<span class="ok">❯</span> eza --icons -1 --no-quotes',
        *listing,
        "",
        '<span class="ok">❯</span> cat 笔画.txt',
        *[esc(line) for line in table],
        "",
        '<span class="acc">⠋</span> 正在生成宣传图 <span class="acc">━━━━━━━━━━━━━━━━━━━━━━╸</span><span class="dim">━━━━━━━━</span>  72%',
    ]
    return "\n".join(lines)


def weight_rows() -> str:
    rows = []
    for weight in WEIGHTS:
        value = WEIGHT_VALUES[weight]
        rows.append(
            f'<div class="wrow" style="font-weight:{value}">'
            f'<span class="wl">{weight} {value}</span>'
            f"<span>文格等宽 WenGrid 永和九年 0Oo1lI</span>"
            f'<span class="wi"><i>Italic 斜体</i> <i>→ 中文保持直立</i></span>'
            "</div>"
        )
    return "\n".join(rows)


POSTER_CSS = """
:root { --bg: #0d0f13; --panel: #151920; --line: #262c36; --fg: #e6e9ef; --muted: #8b94a3;
        --acc: #7dd3c0; --acc2: #f2b880; --kw: #c792ea; --str: #a5d6a7; --fn: #82aaff; --num: #f78c6c; }
html { background: var(--bg); color: var(--fg); }
body { margin: 0; font-family: "WenGrid Mono"; }
.poster { width: 1600px; padding: 72px 80px 56px; box-sizing: border-box; }
.hero { display: flex; justify-content: space-between; align-items: center; }
h1 { font-size: 136px; font-weight: 800; margin: 0; line-height: 1.05; }
.latin { font-size: 60px; font-weight: 250; color: var(--muted); margin-top: 6px; }
.tag { font-size: 24px; margin-top: 28px; color: #c8ced8; }
.tag b { color: var(--acc); font-weight: 600; }
.chips { margin-top: 26px; display: flex; gap: 12px; flex-wrap: wrap; max-width: 860px; }
.chips span { border: 1px solid var(--line); border-radius: 999px; padding: 6px 16px; font-size: 18px; color: #b4bcc8; }
.cellbox { text-align: center; }
.cellbox .glyphs { font-size: 200px; line-height: 1.2; font-weight: 500; padding: 0 2px;
  background-image: linear-gradient(to right, rgba(125, 211, 192, .35) 2px, transparent 2px);
  background-size: 1ch 100%; border-right: 2px solid rgba(125, 211, 192, .35); }
.cellbox .glyphs span { color: var(--acc2); }
.cellbox .cap { font-size: 20px; color: var(--muted); margin-top: 10px; }
h2 { font-size: 22px; font-weight: 500; color: var(--acc); margin: 64px 0 18px; letter-spacing: .05em; }
h2 small { color: var(--muted); font-weight: 400; font-size: 18px; margin-left: 12px; }
.wrow { display: grid; grid-template-columns: 200px 660px 1fr; align-items: baseline;
  font-size: 32px; line-height: 1.55; border-bottom: 1px solid #1b2028; }
.wl { font-size: 16px; color: var(--muted); font-weight: 400; }
.wi { color: #c8ced8; }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: 14px; overflow: hidden; }
.bar { display: flex; align-items: center; gap: 8px; padding: 12px 16px; border-bottom: 1px solid var(--line);
  font-size: 15px; color: var(--muted); }
.bar i { width: 12px; height: 12px; border-radius: 50%; background: #3a414d; display: inline-block; }
.bar em { margin-left: 10px; font-style: normal; }
pre { margin: 0; padding: 18px 20px; font-family: inherit; font-size: 16px; line-height: 1.6; }
.editor .ln { color: #4b5363; display: inline-block; width: 3ch; text-align: right; margin-right: 2ch; }
.c { color: #6f7a8c; } .k { color: var(--kw); font-weight: 600; } .s { color: var(--str); }
.f { color: var(--fn); } .t { color: var(--acc2); } .n { color: var(--num); }
.term { font-family: "WenGrid Mono NF"; }
.term pre { line-height: 1.25; font-size: 17px; }
.seg1 { background: #82aaff; color: #0d0f13; } .sep1 { color: #82aaff; background: #2e3a4f; }
.seg2 { background: #2e3a4f; color: #c3e88d; } .sep2 { color: #2e3a4f; }
.ok { color: #c3e88d; } .dim { color: var(--muted); } .acc { color: var(--acc); }
.dir { color: #82aaff; font-weight: 700; } .py { color: #ffcb6b; } .md { color: #89ddff; } .lic { color: #f78c6c; }
.strip { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }
.grid { background-image: linear-gradient(to right, rgba(255, 255, 255, .06) 1px, transparent 1px); background-size: 1ch 100%; }
.punct { font-size: 40px; line-height: 1.5; padding: 18px 24px; }
.punct div { white-space: pre; }
footer { margin-top: 56px; font-size: 15px; color: var(--muted); display: flex; justify-content: space-between; }
"""


def poster(face_dir: Path) -> Path:
    table_md = "\n".join(
        [
            f"| {pad('名称', 11)} | {pad('Family', 15)} | {pad('用途', 6)} |",
            f"|{'-' * 13}|{'-' * 17}|{'-' * 8}|",
            f"| {pad('文格等宽', 11)} | {pad('WenGrid Mono', 15)} | {pad('编辑器', 6)} |",
            f"| {pad('文格等宽 NF', 11)} | {pad('WenGrid Mono NF', 15)} | {pad('终端', 6)} |",
            f"| {pad('文渊黑体', 11)} | {pad('WenYuan Sans', 15)} | {pad('中文', 6)} |",
            f"| {pad('OpenMono', 11)} | {pad('Iosevka based', 15)} | {pad('西文', 6)} |",
        ]
    )
    editor = "\n".join(f'<span class="ln">{i}</span>{line}' for i, line in enumerate(EDITOR_LINES, 1))
    page = f"""<!doctype html>
<meta charset="utf-8">
<style>
{font_faces(face_dir)}
{POSTER_CSS}
</style>
<div class="poster">
  <section class="hero">
    <div>
      <h1>文格等宽</h1>
      <div class="latin">WenGrid Mono</div>
      <div class="tag">OpenMono 的西文与符号 × 文渊黑体的中文 · 中英文严格 <b>2 : 1</b> 等宽</div>
      <div class="chips">
        <span>9 个字重 Thin → Black</span><span>正体 + 斜体</span><span>27,584 个汉字 · 基本区 + 扩展 A</span>
        <span>代码连字</span><span>NF 版 · Nerd Font 图标</span><span>SIL OFL 1.1</span>
      </div>
    </div>
    <div class="cellbox">
      <div class="glyphs">格<span>G</span></div>
      <div class="cap">1 个汉字 = 2 个字符格</div>
    </div>
  </section>

  <h2>字重与斜体 <small>斜体中西文混排时，汉字保持直立</small></h2>
  {weight_rows()}

  <h2>两个字体族 <small>WenGrid Mono 用于编辑器，WenGrid Mono NF 用于终端</small></h2>
  <div class="cards">
    <div class="card editor">
      <div class="bar"><i></i><i></i><i></i><em>align.ts — WenGrid Mono</em></div>
      <pre>{editor}</pre>
    </div>
    <div class="card term">
      <div class="bar"><i></i><i></i><i></i><em>ghostty — WenGrid Mono NF</em></div>
      <pre>{terminal_html()}</pre>
    </div>
  </div>

  <h2>网格对齐与中文标点 <small>省略号与破折号使用文渊黑体的中文字形</small></h2>
  <div class="strip">
    <div class="card"><pre class="grid" style="font-size:22px">{esc(table_md)}</pre></div>
    <div class="card punct grid">
      <div>“你好”，‘世界’！</div>
      <div>（括号）【方括号】《书名》</div>
      <div>省略……破折——结束。</div>
    </div>
  </div>

  <footer>
    <span>WenGrid Mono {VERSION} · OpenMono v1.001 © Belleve Invis, Anomaly · 文渊黑体 v1.110 © Takushun Wu, Adobe</span>
    <span>SIL Open Font License 1.1</span>
  </footer>
</div>
"""
    return screenshot(page, "poster", 1600, 2140)


# ---------------------------------------------------------------- Maple comparison

COMPARE_CODE = """\
// 文格等宽 WenGrid Mono：中英文 2:1 对齐
fn main() {
    let 问候 = "你好，世界！Hello, world!";
    println!("{问候} -> {}", 1 + 1 != 3);
}

| 名称     | Name    | 等宽 |
|----------|---------|------|
| 文格等宽 | WenGrid | 是   |
| 文渊黑体 | WenYuan | 否   |

数字 0123456789  0O Il1|  中文与 English 混排
标点：，。、；？！“引号”（括号）【方括号】
《书名号》「直角引号」……——"""

COMPARE_LARGE = "永和九年 Hxg 中文，"


def compare(maple: Path, face_dir: Path) -> Path:
    def panel(family: str, label: str) -> str:
        return f"""
<section style="font-family: '{family}'">
  <h2>{esc(label)}</h2>
  <pre class="grid">{esc(COMPARE_CODE)}</pre>
  <pre class="grid large">{esc(COMPARE_LARGE)}</pre>
</section>"""

    wengrid = face_file(face_dir, "Regular", VARIANTS["default"], False)
    page = f"""<!doctype html>
<meta charset="utf-8">
<style>
  @font-face {{ font-family: "Maple Sample"; src: url("{maple.resolve().as_uri()}"); }}
  @font-face {{ font-family: "WenGrid Sample"; src: url("{wengrid.as_uri()}"); }}
  html {{ background: #0f1115; color: #d8dee9; }}
  body {{ margin: 0; padding: 32px; display: flex; gap: 48px; }}
  h2 {{ font-size: 18px; font-weight: 400; color: #88c0d0; margin: 0 0 16px; }}
  pre {{ margin: 0 0 24px; font-family: inherit; font-size: 20px; line-height: 1.6; }}
  .grid {{
    width: 46ch;
    background-image: linear-gradient(to right, rgba(255, 255, 255, 0.07) 1px, transparent 1px);
    background-size: 1ch 100%;
  }}
  .large {{ font-size: 48px; line-height: 1.4; width: 19ch; }}
</style>
{panel("Maple Sample", "Maple Mono NF CN — " + maple.name)}
{panel("WenGrid Sample", "WenGrid Mono 文格等宽 — " + wengrid.name)}
"""
    return screenshot(page, "compare-regular", 1460, 650)


def fc_file(pattern: str) -> Path:
    result = subprocess.run(["fc-match", "-f", "%{file}", pattern], capture_output=True, text=True, check=True)
    return Path(result.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--maple", type=Path, help="default: fc-match 'Maple Mono NF CN:style=Regular'")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as face_dir:
        poster(Path(face_dir))
        compare(args.maple or fc_file("Maple Mono NF CN:style=Regular"), Path(face_dir))


if __name__ == "__main__":
    main()
