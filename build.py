#!/usr/bin/env python3
"""Build WenGrid Mono (文格等宽): OpenMono Latin and symbols + WenYuan CJK on a 2:1 cell grid.

stages (default: fonts)
  fonts    dist/<Series>-<Weight>.ttc: WenGrid Mono and WenGrid Mono NF, upright and italic,
           over one glyph set; every collection is checked with OTS
  web      dist/web: WOFF2 chunks and one CSS file per weight of the default series
  package  dist/release: zip archives of the collections and web fonts, with OFL.txt and README.md
"""

from __future__ import annotations

import argparse
import copy
import functools
import hashlib
import shutil
import time
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import ots
import pathops
import ttfautohint
from fontTools import subset
from fontTools.otlLib import builder as otl
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otBase, otTables
from fontTools.ttLib.ttCollection import TTCollection
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent
SOURCE_DIR = ROOT / "sources"
DIST_DIR = ROOT / "dist"
WEB_DIR = DIST_DIR / "web"
RELEASE_DIR = DIST_DIR / "release"

VERSION = "0.400"
VENDOR_ID = "NONE"

OPENMONO_TAG = "v1.001"
WENYUAN_TAG = "v1.110"
NOTO_EMOJI_COMMIT = "8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5"  # google/fonts
NOTO_EMOJI_VERSION = "3.002"
SANS_VF = "WenYuanSansSCVF.ttf"
FLEX_VF = "WenYuanSansSCFlexVF.ttf"  # WenYuan Sans with a wdth axis, for the condensed series
ROUNDED_VF = "WenYuanRoundedSCVF.ttf"
EMOJI_VF = "NotoEmoji[wght].ttf"

# Pinned source files, in sha256sum format; a mismatch aborts the build.
SHA256 = {
    name: digest
    for digest, name in (line.split(maxsplit=1) for line in (ROOT / "SHA256SUMS").read_text().splitlines())
}

# CJK glyphs are scaled about the centre of the Source Han ideographic em box (-120..880).
# 0.94 maps WenYuan's cap height (733) onto OpenMono's (690); -20 keeps the CJK centre about
# 15 units above the Latin cap-height midline, the same relation Maple Mono CN uses.
CJK_SCALE = 0.94
CJK_CENTER_Y = 380
CJK_SHIFT_Y = -20
NORMAL_CELL = 600  # OpenMono's cell; the condensed series take narrower WenYuan Flex instances

# CJK weight is chosen by gray value: the mean ink of GRAY_CJK per two-cell box over the mean ink
# of GRAY_LATIN per cell. The target ratio is a least-squares fit of Maple Mono NF CN 7.9 measured
# with the same samples (1.168-1.282 across Thin-ExtraBold): 1.182 at Thin rising to 1.284 at Black.
GRAY_LATIN = (
    "constresultawaitfetchconfigvaluereturnfunctionimportfromdefselfprintlenrangeifelseforwhile"
    "classStringNumberErrorMapfiltermapreducetruefalsenullundefinedtheandthatwithforthisisnotyou"
)
GRAY_CJK = (
    "的一是不了人我在有他这为之大来以个中上们到说国和地也子时道出而要于就下得可你年生自会那后能对着事其里所去"
    "行过家十用发天如然作方成者多日都三小军二无同么经法当起与好看学进种将还分此心前面又定见只主没公从已动现"
    "文件配置函数返回错误输入输出数据类型变量字符串列表模块测试运行构建安装默认参数选项路径目录"
)
GRAY_RATIO_AT_400 = 1.220
GRAY_RATIO_PER_100 = 0.0128
# WenYuan's lightest master is still heavier than OpenMono Thin; below the wght axis minimum the
# outlines are extrapolated from the minimum and minimum + EXTRAPOLATE_STEP, at most this far.
EXTRAPOLATE_LIMIT = 150
EXTRAPOLATE_STEP = 100

# Blocks taken from WenYuan; code points OpenMono already maps keep the OpenMono glyph.
CJK_RANGES = (
    (0x2E80, 0x2EFF),  # CJK Radicals Supplement
    (0x2F00, 0x2FDF),  # Kangxi Radicals
    (0x2FF0, 0x2FFF),  # Ideographic Description Characters
    (0x3000, 0x303F),  # CJK Symbols and Punctuation
    (0x3040, 0x30FF),  # Hiragana, Katakana
    (0x3100, 0x312F),  # Bopomofo
    (0x31A0, 0x31FF),  # Bopomofo Extended, CJK Strokes, Katakana Phonetic Extensions
    (0x3200, 0x33FF),  # Enclosed CJK Letters and Months, CJK Compatibility
    (0x3400, 0x4DBF),  # CJK Unified Ideographs Extension A
    (0x4E00, 0x9FFF),  # CJK Unified Ideographs
    (0xF900, 0xFAFF),  # CJK Compatibility Ideographs
    (0xFE10, 0xFE1F),  # Vertical Forms
    (0xFE30, 0xFE6F),  # CJK Compatibility Forms, Small Form Variants
    (0xFF00, 0xFFEF),  # Halfwidth and Fullwidth Forms
)

# OpenMono code points replaced by WenYuan's Chinese forms. They keep OpenMono's advance
# (two cells in WenGrid Mono, one in NF) so column widths do not change; their layout is
# scaled to that advance so that "——" and "……" keep WenYuan's rhythm.
STRETCH = "stretch"  # the stroke itself is stretched horizontally
SPREAD = "spread"  # contour positions are scaled, each contour keeps its shape
REPLACED = {0x2014: STRETCH, 0x2026: SPREAD}  # — …

# Optional features. ss01 draws curly quotes with WenYuan's full-width forms, two cells wide; NF
# leaves it out so every non-CJK character stays one cell. ss02 centres the CENTERED_PUNCTUATION
# in their two cells as Traditional Chinese sets them; True also centres vertically.
FULLWIDTH_QUOTES = (0x2018, 0x2019, 0x201C, 0x201D)  # ‘ ’ “ ”
CENTERED_PUNCTUATION = {
    0x3001: True, 0x3002: True, 0xFF0C: True, 0xFF0E: True,  # 、。，．
    0xFF01: False, 0xFF1A: False, 0xFF1B: False, 0xFF1F: False,  # ！：；？
}
FEATURE_NAMES = {"ss01": ("Full-width CJK quotes", "全角中文引号"), "ss02": ("Centered CJK punctuation", "中文标点居中")}

# Noto Emoji draws on a 2600-wide advance (2048 upm) with its emoji box at y -340..1740; emoji are
# scaled to fill their cells and centred on the CJK centre. Wide emoji (East Asian Width W) take
# two cells, the rest one. WenGrid weights outside Noto Emoji's wght axis are clamped to it.
EMOJI_ADVANCE = 2600
EMOJI_CENTER_Y = 700

# OpenMono Nerd ships only these weights, at the normal width; other weights take their icons and
# status symbols from the nearest one. OpenMono's own NWID glyphs give every style its one-cell
# symbols. Condensed cells scale the icons down whole; glyphs that must span the cell (box
# drawing, Powerline separators, progress bars) are only narrowed.
NERD_MASTERS = ("Regular", "Bold")
NERD_SPAN = ((0x2500, 0x259F), (0xE0B0, 0xE0D7), (0xEE00, 0xEE0B))

WEIGHTS = ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black")
WIDTH_ZH = {"": "", "SemiCondensed": "半窄", "Condensed": "窄", "ExtraCondensed": "特窄", "UltraCondensed": "超窄"}
ITALIC_SUFFIX = ".it"  # italic Latin glyph names in the shared glyph set

COPYRIGHT = (
    "Copyright (c) 2015-2026, Renzhi Li (aka. Belleve Invis); Copyright (c) 2025, Ahmed Hatem; "
    "Copyright (c) 2026, Anomaly. Copyright (c) 2024-2026, Takushun Wu, with Reserved Font Names "
    "'WenYuan Sans', '文渊黑体', 'WenYuan Rounded', '文渊圆体'; Copyright 2010-2025 Adobe, with Reserved "
    "Font Name 'Source'; Copyright 2013 Google LLC (Noto Emoji); and the other WenYuan contributors "
    "listed in OFL.txt."
)
DESIGNER = (
    "Belleve Invis, Anomaly (Latin, OpenMono); Takushun Wu, Adobe (CJK, WenYuan); Google (emoji, Noto Emoji)"
)
DESCRIPTION = (
    "WenGrid Mono (文格等宽): OpenMono Latin and symbols with WenYuan CJK and Noto Emoji, "
    "every CJK character exactly two cells wide."
)
LICENSE = "This Font Software is licensed under the SIL Open Font License, Version 1.1."
LICENSE_URL = "https://openfontlicense.org"


@dataclass(frozen=True)
class Variant:
    family: str
    family_zh: str
    ps_family: str
    nerd: bool  # one-cell symbols and Nerd Font icons, as in OpenMono Nerd


@dataclass(frozen=True)
class Design:
    name: str  # family name suffix, empty for the default design
    zh: str
    vf: str
    source: str


SANS = Design("", "", SANS_VF, f"WenYuan Sans {WENYUAN_TAG[1:]}")
ROUNDED = Design("Rounded", "圆体", ROUNDED_VF, f"WenYuan Rounded {WENYUAN_TAG[1:]}")


@dataclass(frozen=True)
class Series:
    """WenGrid Mono and its NF twin at one width with one CJK design; one collection per weight."""

    design: Design
    width: str = ""  # OpenMono's width name, empty for the normal width

    @property
    def key(self) -> str:
        return (self.width + self.design.name).lower() or "default"

    @property
    def file_family(self) -> str:
        return f"WenGridMono{self.width}{self.design.name}"

    @property
    def vf(self) -> str:
        return FLEX_VF if self.width else self.design.vf

    def variant(self, nerd: bool) -> Variant:
        nf = "NF" if nerd else ""
        family = " ".join(filter(None, ("WenGrid Mono", self.width, self.design.name, nf)))
        family_zh = " ".join(filter(None, ("文格等宽", WIDTH_ZH[self.width], self.design.zh, nf)))
        return Variant(family, family_zh, family.replace(" ", ""), nerd)

    @property
    def faces(self) -> tuple[tuple[Variant, bool], ...]:
        """The faces of each collection, in order: default upright, italic, NF upright, italic."""
        return tuple((self.variant(nerd), italic) for nerd in (False, True) for italic in (False, True))

    def collection(self, weight: str) -> Path:
        return DIST_DIR / f"{self.file_family}-{weight}.ttc"


SERIES = {
    series.key: series
    for series in (Series(SANS), *(Series(SANS, width) for width in WIDTH_ZH if width), Series(ROUNDED))
}
DEFAULT = SERIES["default"]


def style_token(weight: str, italic: bool) -> str:
    """File and PostScript style: Regular, Italic, Bold, BoldItalic, ThinItalic, ..."""
    if not italic:
        return weight
    return "Italic" if weight == "Regular" else f"{weight}Italic"


def style_label(weight: str, italic: bool) -> str:
    """Human-readable style: Regular, Italic, Bold Italic, Thin Italic, ..."""
    if not italic:
        return weight
    return "Italic" if weight == "Regular" else f"{weight} Italic"


def openmono_file(width: str, weight: str, italic: bool) -> str:
    """OpenMono-Bold.ttf, OpenMono-Condensed.ttf, OpenMono-CondensedBoldItalic.ttf, ..."""
    token = style_token(weight, italic)
    if width and token == "Regular":
        token = ""
    return f"OpenMono-{width}{token}.ttf"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_url(file: str) -> str:
    if file.startswith("WenYuan"):
        return f"https://github.com/takushun-wu/WenYuanFonts/releases/download/{WENYUAN_TAG}/{file}"
    if file == EMOJI_VF:
        return f"https://github.com/google/fonts/raw/{NOTO_EMOJI_COMMIT}/ofl/notoemoji/{urllib.parse.quote(file)}"
    family_dir = file.split("-", 1)[0]
    return f"https://github.com/anomalyco/openmono/raw/{OPENMONO_TAG}/fonts/{family_dir}/ttf/{file}"


def fetch(file: str) -> Path:
    path = SOURCE_DIR / file
    expected = SHA256[file]
    if path.exists() and sha256(path) == expected:
        return path
    SOURCE_DIR.mkdir(exist_ok=True)
    url = source_url(file)
    part = path.with_name(path.name + ".part")
    print(f"download {url}")
    with urllib.request.urlopen(url) as response, part.open("wb") as out:
        shutil.copyfileobj(response, out)
    actual = sha256(part)
    if actual != expected:
        part.unlink()
        raise SystemExit(f"{file}: sha256 {actual}, expected {expected}")
    part.replace(path)
    return path


def hinted(file: str) -> TTFont:
    """An OpenMono style hinted by ttfautohint. CJK, Nerd and emoji glyphs merged later stay unhinted:
    ttfautohint has no CJK module and would hint them as Latin, doubling the file."""
    return TTFont(BytesIO(ttfautohint.ttfautohint(in_file=str(fetch(file)), no_info=True)))


def weight_value(weight: str) -> int:
    return (WEIGHTS.index(weight) + 1) * 100


def ink(glyph_set, name: str) -> float:
    """Inked area of a glyph; overlapping strokes count once."""
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    path = pathops.Path()
    recording.replay(path.getPen())
    path.simplify(fix_winding=True)
    pen = AreaPen()
    path.draw(pen)
    return abs(pen.value)


def mean_ink(font: TTFont, chars: str) -> float:
    cmap, glyph_set = font.getBestCmap(), font.getGlyphSet()
    return sum(ink(glyph_set, cmap[ord(c)]) for c in chars) / len(chars)


def axis(font: TTFont, tag: str):
    return next(a for a in font["fvar"].axes if a.axisTag == tag)


def location(vf: TTFont, wght: float, wdth: float | None) -> dict[str, float]:
    """Every axis pinned: wght, wdth if given, the rest (ital, HGHT) at their defaults."""
    loc = {a.axisTag: a.defaultValue for a in vf["fvar"].axes} | {"wght": wght}
    if wdth is not None:
        loc["wdth"] = wdth
    return loc


def cjk_instance(vf: TTFont, wght: float, wdth: float | None) -> TTFont:
    """WenYuan at `wght` (and `wdth`), extrapolated linearly below the wght axis minimum."""
    lo = axis(vf, "wght").minValue
    if wght >= lo:
        return instancer.instantiateVariableFont(vf, location(vf, wght, wdth))
    font = instancer.instantiateVariableFont(vf, location(vf, lo, wdth))
    step = instancer.instantiateVariableFont(vf, location(vf, lo + EXTRAPOLATE_STEP, wdth))
    t = (wght - lo) / EXTRAPOLATE_STEP
    glyf, step_glyf = font["glyf"], step["glyf"]
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if glyph.numberOfContours > 0:  # WenYuan CJK has no composites
            glyph.coordinates = glyph.coordinates + (step_glyf[name].coordinates - glyph.coordinates) * t
            glyph.recalcBounds(glyf)
    return font


def calibrate_wght(probe: TTFont, target_ink: float, wdth: float | None) -> float:
    """WenYuan wght whose mean GRAY_CJK ink reaches `target_ink`, clamped to the reachable range."""
    wght = axis(probe, "wght")
    lo, hi = wght.minValue - EXTRAPOLATE_LIMIT, wght.maxValue

    def probe_ink(value: float) -> float:
        return mean_ink(cjk_instance(probe, value, wdth), GRAY_CJK)

    if probe_ink(lo) >= target_ink:
        return lo
    if probe_ink(hi) <= target_ink:
        return hi
    while hi - lo > 1:
        mid = (lo + hi) / 2
        if probe_ink(mid) < target_ink:
            lo = mid
        else:
            hi = mid
    return round(hi)


def in_cjk_ranges(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in CJK_RANGES)


def split_contours(ops: list) -> list[list]:
    contours: list[list] = []
    for op in ops:
        if op[0] == "moveTo":
            contours.append([])
        contours[-1].append(op)
    return contours


def contour_center_x(contour: list) -> float:
    xs = [pt[0] for _, args in contour for pt in args if pt is not None]
    return (min(xs) + max(xs)) / 2


def transformed(ops: list, matrix: tuple) -> object:
    pen = TTGlyphPen(None)
    transform = TransformPen(pen, matrix)
    for op, args in ops:
        getattr(transform, op)(*args)
    return pen.glyph()


def draw_cjk(glyph_set, src_name: str, advance: int, target: int, mode: str | None, scale: float, dy: float):
    """Decompose a WenYuan glyph and place it in a `target`-wide cell."""
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[src_name].draw(recording)
    pen = TTGlyphPen(None)
    ratio = target / advance if advance else 1
    for contour in split_contours(recording.value):
        if mode == STRETCH:
            matrix = (ratio, 0, 0, scale, 0, dy)
        elif mode == SPREAD:
            cx = contour_center_x(contour)
            matrix = (scale, 0, 0, scale, cx * (ratio - scale), dy)
        else:
            matrix = (scale, 0, 0, scale, (target - advance * scale) / 2, dy)
        transform = TransformPen(pen, matrix)
        for op, args in contour:
            getattr(transform, op)(*args)
    return pen.glyph()


class GlyphPool:
    """Glyphs appended to `font`, the glyph set that every face of one collection shares.

    Added outlines are deduplicated by content, so the upright and italic faces share their CJK
    glyphs and every Nerd glyph the two OpenMono Nerd masters draw alike.
    """

    def __init__(self, font: TTFont) -> None:
        self.font = font
        self.glyf = font["glyf"]
        self.taken = set(font.getGlyphOrder())
        self.pending: list[tuple[str, object, int]] = []
        self.advances: dict[str, int] = {}
        self.by_content: dict[tuple[int, bytes], str] = {}

    def append(self, name: str, glyph, advance: int) -> None:
        """Append a glyph under its own name, which must be new."""
        assert name not in self.taken, name
        self.taken.add(name)
        self.pending.append((name, glyph, advance))
        self.advances[name] = advance

    def add(self, hint: str, glyph, advance: int) -> str:
        """Append a simple glyph unless an identical one is already pooled; returns its name."""
        key = (advance, glyph.compile(self.glyf))
        if key not in self.by_content:
            name = hint
            while name in self.taken:
                name += ".wg"
            self.append(name, glyph, advance)
            self.by_content[key] = name
        return self.by_content[key]

    def advance(self, name: str) -> int:
        return self.advances[name] if name in self.advances else self.font["hmtx"][name][0]

    def flush(self) -> None:
        order = self.font.getGlyphOrder() + [name for name, _, _ in self.pending]
        assert len(order) <= 0xFFFF, f"{len(order)} glyphs"
        self.font.setGlyphOrder(order)
        self.glyf.setGlyphOrder(order)
        hmtx = self.font["hmtx"]
        for name, glyph, _ in self.pending:
            self.glyf[name] = glyph
        for name, glyph, advance in self.pending:  # composites need their components in place
            glyph.recalcBounds(self.glyf)
            hmtx[name] = (advance, getattr(glyph, "xMin", 0))
        self.pending.clear()


def update_cmap(font: TTFont, mapping: dict[int, str], dropped: frozenset[int] = frozenset()) -> None:
    for table in font["cmap"].tables:
        if table.isUnicode() and table.format in (4, 12):
            for cp in dropped:
                table.cmap.pop(cp, None)
            table.cmap.update((cp, name) for cp, name in mapping.items() if table.format == 12 or cp <= 0xFFFF)


def gsub_single(font: TTFont, feature: str) -> dict[str, str]:
    """Single substitutions of one GSUB feature."""
    gsub = font["GSUB"].table
    mapping: dict[str, str] = {}
    for record in gsub.FeatureList.FeatureRecord:
        if record.FeatureTag != feature:
            continue
        for index in record.Feature.LookupListIndex:
            lookup = gsub.LookupList.Lookup[index]
            for sub in lookup.SubTable:
                if lookup.LookupType == 7:
                    sub = sub.ExtSubTable
                mapping.update(getattr(sub, "mapping", {}))
    return mapping


def langsystems(table) -> list:
    return [
        langsys
        for script in table.ScriptList.ScriptRecord
        for langsys in (script.Script.DefaultLangSys, *(r.LangSys for r in script.Script.LangSysRecord))
        if langsys is not None
    ]


def append_lookups(table, lookups: list) -> int:
    """Append `lookups` to a GSUB table; returns the index of the first."""
    first = len(table.LookupList.Lookup)
    table.LookupList.Lookup.extend(lookups)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    return first


def add_feature(table, tag: str, indices: list[int], params=None) -> None:
    """Run lookups `indices` under feature `tag` in every script and language system."""
    records = table.FeatureList.FeatureRecord
    extended: set[int] = set()
    for record in records:
        if record.FeatureTag == tag and id(record.Feature) not in extended:
            extended.add(id(record.Feature))
            record.Feature.LookupListIndex.extend(indices)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)
    added = None
    for langsys in langsystems(table):
        if any(records[i].FeatureTag == tag for i in langsys.FeatureIndex):
            continue
        if added is None:
            feature = otTables.Feature()
            feature.FeatureParams = params
            feature.LookupListIndex = list(indices)
            feature.LookupCount = len(indices)
            record = otTables.FeatureRecord()
            record.FeatureTag = tag
            record.Feature = feature
            records.append(record)
            added = len(records) - 1
        langsys.FeatureIndex.append(added)
    # FeatureRecords stay sorted by tag, as the spec requires.
    order = sorted(range(len(records)), key=lambda i: records[i].FeatureTag)
    position = {old: new for new, old in enumerate(order)}
    table.FeatureList.FeatureRecord = [records[i] for i in order]
    table.FeatureList.FeatureCount = len(order)
    for langsys in langsystems(table):
        langsys.FeatureIndex = sorted(position[i] for i in langsys.FeatureIndex)
        langsys.FeatureCount = len(langsys.FeatureIndex)
        if langsys.ReqFeatureIndex != 0xFFFF:
            langsys.ReqFeatureIndex = position[langsys.ReqFeatureIndex]


def rename_glyphs(node, names: dict[str, str], glyph_id: dict[str, int], lookup_offset: int) -> None:
    """Rename the glyphs in a GSUB subtree and shift its nested lookup indices by `lookup_offset`.

    Covers what Noto Emoji uses: single, multiple and ligature substitutions and format 3 contexts.
    """
    if isinstance(node, list):
        for item in node:
            rename_glyphs(item, names, glyph_id, lookup_offset)
        return
    if not isinstance(node, otBase.BaseTable):
        return
    kind = type(node).__name__
    if kind == "SingleSubst":
        node.mapping = {names[a]: names[b] for a, b in node.mapping.items()}
    elif kind == "MultipleSubst":
        node.mapping = {names[a]: [names[b] for b in seq] for a, seq in node.mapping.items()}
    elif kind == "LigatureSubst":
        ligatures: dict[str, list] = {}
        for first, ligs in node.ligatures.items():
            for lig in ligs:
                lig.Component = [names[g] for g in lig.Component]
                lig.LigGlyph = names[lig.LigGlyph]
            ligatures.setdefault(names[first], []).extend(ligs)
        node.ligatures = ligatures
    elif kind in ("ContextSubst", "ChainContextSubst"):
        assert node.Format == 3, f"{kind} format {node.Format}"
    elif kind == "Coverage":  # format 3 contexts only, so a set kept in glyph id order
        node.glyphs = sorted({names[g] for g in node.glyphs}, key=glyph_id.__getitem__)
    elif kind == "SubstLookupRecord":
        node.LookupListIndex += lookup_offset
    for value in vars(node).values():
        if isinstance(value, (list, otBase.BaseTable)):
            rename_glyphs(value, names, glyph_id, lookup_offset)


def outline(font: TTFont, glyph_set, name: str) -> tuple[int, list]:
    pen = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(pen)
    return font["hmtx"][name][0], pen.value


@functools.cache
def nerd_plan(italic: bool) -> tuple[frozenset[int], frozenset[int], frozenset[int]]:
    """How OpenMono Nerd differs from OpenMono, read from the Regular (or Italic) pair.

    Returns the code points drawn with OpenMono's own one-cell NWID glyph, the code points whose
    glyph comes from OpenMono Nerd (icons, spinner and status symbols), and the code points
    OpenMono Nerd leaves out (the long arrows that cannot fit one cell).
    """
    token = style_token("Regular", italic)
    om = TTFont(fetch(f"OpenMono-{token}.ttf"))
    nf = TTFont(fetch(f"OpenMonoNerd-{token}.ttf"))
    om_glyphs, nf_glyphs = om.getGlyphSet(), nf.getGlyphSet()
    om_cmap, nf_cmap = om.getBestCmap(), nf.getBestCmap()
    narrow_map = gsub_single(om, "NWID")
    narrow: set[int] = set()
    copied: set[int] = set()
    for cp, nf_name in nf_cmap.items():
        target = outline(nf, nf_glyphs, nf_name)
        om_name = om_cmap.get(cp)
        if om_name is not None and outline(om, om_glyphs, om_name) == target:
            continue
        if om_name in narrow_map and outline(om, om_glyphs, narrow_map[om_name]) == target:
            narrow.add(cp)
        else:
            copied.add(cp)
    return frozenset(narrow), frozenset(copied), frozenset(om_cmap.keys() - nf_cmap.keys())


def nerd_mapping(src: TTFont, pool: GlyphPool, weight: str, italic: bool, cell: int, center_y: float) -> dict[int, str]:
    """Code points where OpenMono Nerd differs from the OpenMono style `src`, mapped into `pool`."""
    narrow, copied, _ = nerd_plan(italic)
    master = min(NERD_MASTERS, key=lambda m: abs(WEIGHTS.index(m) - WEIGHTS.index(weight)))
    nerd = TTFont(fetch(f"OpenMonoNerd-{style_token(master, italic)}.ttf"))
    nerd_glyphs = nerd.getGlyphSet()
    nerd_glyf = nerd["glyf"]
    nerd_cmap = nerd.getBestCmap()
    k = cell / NORMAL_CELL

    cmap = src.getBestCmap()
    narrow_map = gsub_single(src, "NWID")
    mapping = {cp: narrow_map[cmap[cp]] for cp in narrow}
    for cp in sorted(copied):
        src_name = nerd_cmap[cp]
        glyph = nerd_glyf[src_name]
        if k == 1 and not glyph.isComposite():  # verbatim, so the outline stays point-for-point identical
            glyph = copy.deepcopy(glyph)
            advance = nerd["hmtx"][src_name][0]
        else:  # component names differ between the fonts; condensed cells scale the glyph
            advance, ops = outline(nerd, nerd_glyphs, src_name)
            span = any(lo <= cp <= hi for lo, hi in NERD_SPAN)
            glyph = transformed(ops, (k, 0, 0, 1, 0, 0) if span else (k, 0, 0, k, 0, center_y * (1 - k)))
            advance = round(advance * k)
        mapping[cp] = pool.add(src_name, glyph, advance)
    return mapping


def cjk_mapping(pool: GlyphPool, cjk: TTFont, exclude: set[int], scale: float, shift_y: float) -> dict[int, str]:
    """WenYuan glyphs for the CJK code points outside `exclude`: two cells, one for half-width forms."""
    cell = pool.advance(pool.font.getBestCmap()[ord("0")])
    # Several code points can share one WenYuan glyph (compatibility ideographs, radicals).
    sources: dict[str, list[int]] = {}
    for cp, src_name in sorted(cjk.getBestCmap().items()):
        if in_cjk_ranges(cp) and cp not in exclude:
            sources.setdefault(src_name, []).append(cp)

    glyph_set = cjk.getGlyphSet()
    cjk_hmtx = cjk["hmtx"]
    dy = (1 - scale) * CJK_CENTER_Y + shift_y
    mapping: dict[int, str] = {}
    for src_name, cps in sources.items():
        advance = cjk_hmtx[src_name][0]
        target = 0 if advance == 0 else cell if advance <= cell else 2 * cell
        glyph = draw_cjk(glyph_set, src_name, advance, target, None, scale, dy)
        name = pool.add(f"uni{cps[0]:04X}", glyph, target)
        for cp in cps:
            mapping[cp] = name
    return mapping


def replaced_mapping(pool: GlyphPool, cjk: TTFont, view: dict[int, str], scale: float, shift_y: float) -> dict[int, str]:
    """WenYuan forms of the REPLACED code points, laid out over the width they have in `view`."""
    glyph_set = cjk.getGlyphSet()
    cjk_cmap = cjk.getBestCmap()
    dy = (1 - scale) * CJK_CENTER_Y + shift_y
    mapping: dict[int, str] = {}
    for cp, mode in REPLACED.items():
        src_name = cjk_cmap[cp]
        target = pool.advance(view[cp])
        glyph = draw_cjk(glyph_set, src_name, cjk["hmtx"][src_name][0], target, mode, scale, dy)
        mapping[cp] = pool.add(f"uni{cp:04X}", glyph, target)
    return mapping


def fullwidth_quotes(pool: GlyphPool, cjk: TTFont, cell: int, scale: float, shift_y: float) -> dict[int, str]:
    """ss01 glyphs: WenYuan's full-width curly quotes in two cells."""
    glyph_set, cjk_cmap = cjk.getGlyphSet(), cjk.getBestCmap()
    dy = (1 - scale) * CJK_CENTER_Y + shift_y
    quotes = {}
    for cp in FULLWIDTH_QUOTES:
        src_name = cjk_cmap[cp]
        glyph = draw_cjk(glyph_set, src_name, cjk["hmtx"][src_name][0], 2 * cell, None, scale, dy)
        quotes[cp] = pool.add(f"uni{cp:04X}.ss01", glyph, 2 * cell)
    return quotes


def centered_punctuation(pool: GlyphPool, cjk: TTFont, shared_cjk: dict[int, str], cell: int, scale: float,
                         shift_y: float) -> dict[str, str]:
    """ss02 substitutions: CENTERED_PUNCTUATION moved to the middle of their two cells."""
    glyph_set, cjk_cmap = cjk.getGlyphSet(), cjk.getBestCmap()
    dy = (1 - scale) * CJK_CENTER_Y + shift_y
    mapping = {}
    for cp, vertical in CENTERED_PUNCTUATION.items():
        src_name = cjk_cmap[cp]
        glyph = draw_cjk(glyph_set, src_name, cjk["hmtx"][src_name][0], 2 * cell, None, scale, dy)
        glyph.recalcBounds(None)
        move_x = cell - (glyph.xMin + glyph.xMax) / 2
        move_y = CJK_CENTER_Y + shift_y - (glyph.yMin + glyph.yMax) / 2 if vertical else 0
        glyph.coordinates.translate((round(move_x), round(move_y)))
        mapping[shared_cjk[cp]] = pool.add(f"{shared_cjk[cp]}.ss02", glyph, 2 * cell)
    return mapping


@functools.cache
def emoji_source(wght: float) -> TTFont:
    """Noto Emoji at `wght`, its glyphs renamed apart from the OpenMono and WenYuan ones."""
    font = TTFont(fetch(EMOJI_VF))
    font.setGlyphOrder([f"emoji.{name}" for name in font.getGlyphOrder()])
    lo, hi = axis(font, "wght").minValue, axis(font, "wght").maxValue
    return instancer.instantiateVariableFont(font, {"wght": min(max(wght, lo), hi)})


def emoji_mapping(pool: GlyphPool, emoji: TTFont, view: dict[int, str], cell: int, center_y: float,
                  drawn: dict[tuple[str, int], str]) -> tuple[dict[int, str], dict[str, str]]:
    """Noto Emoji glyphs for the code points `view` lacks, and every Noto Emoji glyph's name here.

    Code points `view` already maps keep their glyph, which then also starts Noto Emoji's keycap
    and flag sequences. Noto's private-use aliases of keycaps and flags (U+FE4E5...) stay out:
    those glyphs are reached through their sequences. `drawn` caches pooled glyphs across the
    faces of one collection.
    """
    cps_of: dict[str, list[int]] = {}
    for cp, name in emoji.getBestCmap().items():
        if unicodedata.category(chr(cp)) != "Co":
            cps_of.setdefault(name, []).append(cp)
    glyph_set, hmtx = emoji.getGlyphSet(), emoji["hmtx"]
    mapping: dict[int, str] = {}
    names: dict[str, str] = {}
    for name in emoji.getGlyphOrder():
        cps = cps_of.get(name, [])
        if name == "emoji..notdef":
            names[name] = ".notdef"
            continue
        if cps and all(cp in view for cp in cps):
            names[name] = view[cps[0]]
            continue
        wide = not cps or any(unicodedata.east_asian_width(chr(cp)) in "WF" for cp in cps)
        box = 2 * cell if wide else cell
        target = box if hmtx[name][0] else 0
        if (name, target) not in drawn:
            s = box / EMOJI_ADVANCE
            _, ops = outline(emoji, glyph_set, name)
            glyph = transformed(ops, (s, 0, 0, s, 0, center_y - EMOJI_CENTER_Y * s))
            drawn[name, target] = pool.add(name, glyph, target)
        names[name] = drawn[name, target]
        mapping.update((cp, names[name]) for cp in cps if cp not in view)
    return mapping, names


def set_names(font: TTFont, series: Series, variant: Variant, weight: str, italic: bool) -> None:
    name_table = font["name"]
    # IDs >= 256 label OpenMono's cv01-cv04 features and stay.
    name_table.names = [n for n in name_table.names if n.nameID >= 256]
    ribbi = weight in ("Regular", "Bold")
    label = style_label(weight, italic)
    ps_name = f"{variant.ps_family}-{style_token(weight, italic)}"
    legacy_family = variant.family if ribbi else f"{variant.family} {weight}"
    legacy_family_zh = variant.family_zh if ribbi else f"{variant.family_zh} {weight}"
    legacy_style = label if ribbi else ("Italic" if italic else "Regular")
    english = {
        0: COPYRIGHT,
        1: legacy_family,
        2: legacy_style,
        3: f"{VERSION};{VENDOR_ID};{ps_name}",
        4: f"{variant.family} {label}",
        5: f"Version {VERSION}; OpenMono {OPENMONO_TAG[1:]} + {series.design.source} + Noto Emoji {NOTO_EMOJI_VERSION}",
        6: ps_name,
        9: DESIGNER,
        10: DESCRIPTION,
        13: LICENSE,
        14: LICENSE_URL,
        16: variant.family,
        17: label,
    }
    for name_id, text in english.items():
        name_table.setName(text, name_id, 3, 1, 0x409)
    name_table.setName(legacy_family_zh, 1, 3, 1, 0x804)
    name_table.setName(f"{variant.family_zh} {label}", 4, 3, 1, 0x804)
    name_table.setName(variant.family_zh, 16, 3, 1, 0x804)


def stylistic_set(face: TTFont, tag: str):
    """FeatureParams naming stylistic set `tag` in English and Chinese."""
    name_table = face["name"]
    name_id = max(n.nameID for n in name_table.names) + 1
    english, chinese = FEATURE_NAMES[tag]
    name_table.setName(english, name_id, 3, 1, 0x409)
    name_table.setName(chinese, name_id, 3, 1, 0x804)
    params = otTables.FeatureParamsStylisticSet()
    params.Version = 0
    params.UINameID = name_id
    return params


@dataclass
class FacePlan:
    mapping: dict[int, str]  # cmap additions over the OpenMono style
    emoji_names: dict[str, str]  # Noto Emoji glyph -> glyph in this face
    stylistic: dict[str, dict[str, str]]  # ssXX -> single substitutions


def make_face(data: bytes, order: list[str], src: TTFont, series: Series, variant: Variant, weight: str,
              italic: bool, plan: FacePlan, emoji: TTFont) -> TTFont:
    """One face of the collection: the shared glyph set in `data`, with its own cmap, names and layout.

    The glyph tables stay as the raw bytes in `data`, so the collection stores them once. Italic
    faces take their layout tables, hinting programs and slant metadata from the italic style `src`.
    """
    face = TTFont(BytesIO(data), recalcBBoxes=False, recalcTimestamp=False)
    face.setGlyphOrder(order)
    if italic:
        for tag in ("GPOS", "GDEF", "post", "fpgm", "prep", "cvt ", "gasp"):
            face[tag] = src[tag]
        face["GSUB"] = copy.deepcopy(src["GSUB"])
        face["head"].macStyle = src["head"].macStyle
        for attr in ("caretSlopeRise", "caretSlopeRun", "caretOffset"):
            setattr(face["hhea"], attr, getattr(src["hhea"], attr))
    face["cmap"] = copy.deepcopy(src["cmap"])
    update_cmap(face, plan.mapping, nerd_plan(italic)[2] if variant.nerd else frozenset())
    face["OS/2"] = copy.deepcopy(src["OS/2"])
    set_names(face, series, variant, weight, italic)

    gsub = face["GSUB"].table
    lookups = copy.deepcopy(emoji["GSUB"].table.LookupList.Lookup)
    offset = len(gsub.LookupList.Lookup)
    rename_glyphs(lookups, plan.emoji_names, {name: i for i, name in enumerate(order)}, offset)
    append_lookups(gsub, lookups)
    emoji_ccmp = next(r.Feature for r in emoji["GSUB"].table.FeatureList.FeatureRecord if r.FeatureTag == "ccmp")
    add_feature(gsub, "ccmp", [offset + i for i in emoji_ccmp.LookupListIndex])
    for tag, substitutions in plan.stylistic.items():
        index = append_lookups(gsub, [otl.buildLookup([otl.buildSingleSubstSubtable(substitutions)])])
        add_feature(gsub, tag, [index], stylistic_set(face, tag))

    os2 = face["OS/2"]
    os2.achVendID = VENDOR_ID
    os2.recalcUnicodeRanges(face)
    os2.recalcCodePageRanges(face)
    # The Latin cell, as in Maple Mono CN and OpenMono Nerd: some apps size the cell from it, and
    # the all-glyph average (about 1120) would double it. fontbakery's xAvgCharWidth WARN is expected.
    os2.xAvgCharWidth = face["hmtx"][face.getBestCmap()[ord("0")]][0]
    return face


def build_collection(series: Series, weight: str, cjk: TTFont, emoji: TTFont, scale: float, shift_y: float) -> str:
    """Write one collection holding every face of `series` at `weight` over a single glyph set."""
    union = hinted(openmono_file(series.width, weight, False))
    italic = hinted(openmono_file(series.width, weight, True))
    # Rename before any glyph table is read, so italic glyphs can sit beside the upright ones.
    italic.setGlyphOrder([name + ITALIC_SUFFIX for name in italic.getGlyphOrder()])
    sources = {False: union, True: italic}
    pool = GlyphPool(union)
    for name in italic.getGlyphOrder():
        pool.append(name, italic["glyf"][name], italic["hmtx"][name][0])

    base = {slope: font.getBestCmap() for slope, font in sources.items()}
    cell = union["hmtx"][base[False][ord("0")]][0]
    center_y = CJK_CENTER_Y + shift_y
    line_center = (union["hhea"].ascent + union["hhea"].descent) / 2
    shared_cjk = cjk_mapping(pool, cjk, base[False].keys() & base[True].keys(), scale, shift_y)
    quotes = fullwidth_quotes(pool, cjk, cell, scale, shift_y)
    centered = centered_punctuation(pool, cjk, shared_cjk, cell, scale, shift_y)
    drawn: dict[tuple[str, int], str] = {}
    plans = []
    for variant, slope in series.faces:
        mapping = {cp: name for cp, name in shared_cjk.items() if cp not in base[slope]}
        if variant.nerd:
            mapping |= nerd_mapping(sources[slope], pool, weight, slope, cell, line_center)
        mapping |= replaced_mapping(pool, cjk, base[slope] | mapping, scale, shift_y)
        dropped = nerd_plan(slope)[2] if variant.nerd else frozenset()
        view = {cp: name for cp, name in (base[slope] | mapping).items() if cp not in dropped}
        emoji_map, emoji_names = emoji_mapping(pool, emoji, view, cell, center_y, drawn)
        mapping |= emoji_map
        stylistic = {"ss02": centered}
        if not variant.nerd:
            stylistic["ss01"] = {view[cp]: quotes[cp] for cp in FULLWIDTH_QUOTES}
        plans.append(FacePlan(mapping, emoji_names, dict(sorted(stylistic.items()))))
    pool.flush()

    union["head"].fontRevision = float(VERSION)
    for attr in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs",
                 "maxStackElements", "maxSizeOfInstructions"):  # both hinting programs run on these
        setattr(union["maxp"], attr, max(getattr(union["maxp"], attr), getattr(italic["maxp"], attr)))
    buffer = BytesIO()
    union.save(buffer)
    order = union.getGlyphOrder()

    collection = TTCollection()
    collection.fonts = [
        make_face(buffer.getvalue(), order, sources[slope], series, variant, weight, slope, plan, emoji)
        for (variant, slope), plan in zip(series.faces, plans)
    ]
    DIST_DIR.mkdir(exist_ok=True)
    out = series.collection(weight)
    collection.save(out)
    result = ots.sanitize(str(out), capture_output=True)
    if result.returncode:
        raise SystemExit(f"{out.name}: OTS rejected it\n{result.stderr.decode()}")
    return f"{out.relative_to(ROOT)}: {len(order)} glyphs, {out.stat().st_size / 1e6:.1f} MB, OTS passed"


def build_task(series_key: str, weight: str, scale: float, shift_y: float) -> str:
    """Calibrate the CJK weight of one collection, then build it; returns a report line."""
    started = time.monotonic()
    series = SERIES[series_key]
    vf = TTFont(fetch(series.vf))
    probe = TTFont(fetch(series.vf))
    options = subset.Options()
    options.layout_features = []
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=[ord(c) for c in GRAY_CJK])
    subsetter.subset(probe)

    latin = TTFont(fetch(openmono_file(series.width, weight, False)))
    cell = latin["hmtx"][latin.getBestCmap()[ord("0")]][0]
    # Condensed series take the WenYuan Flex width whose em box keeps the normal margin in two cells.
    wdth = 100 * cell / NORMAL_CELL if series.width else None
    latin_ink = mean_ink(latin, GRAY_LATIN)
    ratio = GRAY_RATIO_AT_400 + GRAY_RATIO_PER_100 * (weight_value(weight) - 400) / 100
    wght = calibrate_wght(probe, ratio * 2 * latin_ink / scale**2, wdth)
    cjk = cjk_instance(vf, wght, wdth)
    achieved = mean_ink(cjk, GRAY_CJK) * scale**2 / (2 * latin_ink)
    extrapolated = " extrapolated" if wght < axis(vf, "wght").minValue else ""
    report = build_collection(series, weight, cjk, emoji_source(weight_value(weight)), scale, shift_y)
    width = f", wdth {wdth:.1f}" if wdth else ""
    return (
        f"{series.file_family}-{weight}: gray ratio {achieved:.3f} (target {ratio:.3f}), "
        f"wght {wght:g}{extrapolated}{width}, {time.monotonic() - started:.0f}s\n  {report}"
    )


# ---------------------------------------------------------------- web fonts


def gb2312_hanzi(level: int) -> frozenset[int]:
    """GB 2312 level 1 (the 3755 most common hanzi) or level 2 (3008 more)."""
    rows = range(0xB0, 0xD8) if level == 1 else range(0xD8, 0xF8)
    chars = set()
    for row in rows:
        for col in range(0xA1, 0xFF):
            try:
                chars.add(ord(bytes((row, col)).decode("gb2312")))
            except UnicodeDecodeError:
                pass
    return frozenset(chars)


def glyph_ids(face: TTFont) -> dict[int, int]:
    """The cmap as glyph ids. The collections carry no glyph names (post format 3, as OpenMono),
    and names read back are made up per face: they cannot tell upright from italic glyphs."""
    return {cp: face.getGlyphID(name) for cp, name in face.getBestCmap().items()}


def web_chunks(cmaps: list[dict[int, int]], emoji: set[int]) -> list[dict[str, set[int]]]:
    """Per face: chunk name -> code points. Pages download only the chunks their text needs.

    Chunks mapped alike in several faces (CJK, emoji, icons) come out identical, so one file
    serves them all. Common hanzi come first: GB 2312 level 1 covers nearly all running text.
    """
    level1, level2 = gb2312_hanzi(1), gb2312_hanzi(2)
    shared = {cp for cp, gid in cmaps[0].items() if all(c.get(cp) == gid for c in cmaps[1:])}

    def ideograph(cp: int) -> bool:
        return 0x3400 <= cp <= 0x9FFF or 0xF900 <= cp <= 0xFAFF

    cjk = {cp for cp in shared if in_cjk_ranges(cp)}
    common = {
        "cjk1": {cp for cp in cjk if not ideograph(cp) or cp in level1},
        "cjk2": {cp for cp in cjk if cp in level2},
        "cjk3": {cp for cp in cjk if 0x4E00 <= cp < 0x7400 and cp not in level1 | level2},
        "cjk4": {cp for cp in cjk if (0x7400 <= cp <= 0x9FFF or 0xF900 <= cp <= 0xFAFF) and cp not in level1 | level2},
        "cjk5": {cp for cp in cjk if 0x3400 <= cp <= 0x4DBF},
        "emoji": (shared - cjk) & emoji,
    }
    taken = set().union(*common.values())
    assert len(taken) == sum(map(len, common.values())), "web chunks overlap"
    chunks = []
    for cmap in cmaps:
        own = {name: cps & cmap.keys() for name, cps in common.items()}
        rest = cmap.keys() - taken
        own["icons"] = {cp for cp in rest if 0xE000 <= cp <= 0xF8FF or cp >= 0xF0000}
        own["base"] = rest - own["icons"]
        chunks.append({name: cps for name, cps in own.items() if cps})
    return chunks


def unicode_range(cps: set[int]) -> str:
    ranges: list[list[int]] = []
    for cp in sorted(cps):
        if ranges and cp == ranges[-1][1] + 1:
            ranges[-1][1] = cp
        else:
            ranges.append([cp, cp])
    return ",".join(f"U+{a:X}" if a == b else f"U+{a:X}-{b:X}" for a, b in ranges)


def build_web(weight: str) -> str:
    """WOFF2 chunks and dist/web/<Family>-<Weight>.css for one weight of the default series."""
    started = time.monotonic()
    ttc = DEFAULT.collection(weight)
    cmaps = [glyph_ids(TTFont(ttc, fontNumber=i)) for i in range(len(DEFAULT.faces))]
    emoji = {cp for cp in TTFont(fetch(EMOJI_VF)).getBestCmap() if unicodedata.category(chr(cp)) != "Co"}
    files: dict[tuple, tuple[str, int, set[int]]] = {}
    rules: dict[str, list[str]] = {}
    for index, ((variant, italic), chunks) in enumerate(zip(DEFAULT.faces, web_chunks(cmaps, emoji))):
        for chunk, cps in chunks.items():
            key = (chunk, frozenset((cp, cmaps[index][cp]) for cp in cps))
            if key not in files:
                files[key] = (f"{variant.ps_family}-{style_token(weight, italic)}-{chunk}.woff2", index, cps)
            rules.setdefault(variant.ps_family, []).append(
                f'@font-face {{ font-family: "{variant.family}"; font-style: {"italic" if italic else "normal"}; '
                f'font-weight: {weight_value(weight)}; font-display: swap; src: url("{files[key][0]}") format("woff2"); '
                f"unicode-range: {unicode_range(cps)}; }}"
            )
    WEB_DIR.mkdir(parents=True, exist_ok=True)
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["*"]
    options.layout_scripts = ["*"]
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.notdef_outline = True
    size = 0
    for name, index, cps in files.values():
        font = TTFont(ttc, fontNumber=index)
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=cps)
        subsetter.subset(font)
        font.flavor = "woff2"
        font.save(WEB_DIR / name)
        size += (WEB_DIR / name).stat().st_size
    for family, family_rules in rules.items():
        css = WEB_DIR / f"{family}-{weight}.css"
        css.write_text(f"/* {family} {VERSION} {weight}: SIL Open Font License 1.1 */\n" + "\n".join(family_rules) + "\n")
    return f"dist/web/*-{weight}.css: {len(files)} WOFF2 files, {size / 1e6:.1f} MB, {time.monotonic() - started:.0f}s"


# ---------------------------------------------------------------- release archives


def package(keys: list[str]) -> None:
    """Zip the collections of the series `keys`, plus the web fonts when the default series is one."""
    archives = {
        "WenGridMono": ["default"],
        "WenGridMonoCondensed": [series.key for series in SERIES.values() if series.width],
        "WenGridMonoRounded": ["rounded"],
    }
    groups = {
        f"{archive}-{VERSION}": [SERIES[key].collection(w) for key in members if key in keys for w in WEIGHTS]
        for archive, members in archives.items()
    }
    groups = {archive: files for archive, files in groups.items() if files}
    if "default" in keys:
        groups[f"WenGridMonoWeb-{VERSION}"] = sorted(WEB_DIR.glob("*.css")) + sorted(WEB_DIR.glob("*.woff2"))
    RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    for archive, files in groups.items():
        missing = [f.name for f in files if not f.exists()]
        if missing or not files:
            raise SystemExit(f"{archive}: build first, missing {missing or 'all files'}")
        out = RELEASE_DIR / f"{archive}.zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for path in [ROOT / "OFL.txt", ROOT / "README.md", *files]:
                zf.write(path, f"{archive}/{path.name}")
        print(f"{out.relative_to(ROOT)}: {len(files)} files, {out.stat().st_size / 1e6:.1f} MB")


def source_files(keys: list[str], weights: list[str]) -> set[str]:
    """The pinned sources that building series `keys` at `weights` reads."""
    files = {EMOJI_VF, *(f"OpenMonoNerd-{style_token(m, i)}.ttf" for m in NERD_MASTERS for i in (False, True))}
    files |= {openmono_file("", "Regular", italic) for italic in (False, True)}  # nerd_plan
    for key in keys:
        series = SERIES[key]
        files.add(series.vf)
        files |= {openmono_file(series.width, w, italic) for w in weights for italic in (False, True)}
    return files


def run(tasks: list[tuple], jobs: int) -> None:
    with ProcessPoolExecutor(max_workers=jobs) as executor:
        futures = [executor.submit(*task) for task in tasks]
        for future in futures:
            print(future.result(), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="*", choices=("fonts", "web", "package"), help="default: fonts")
    parser.add_argument("--series", choices=SERIES, action="append", help="default: all series")
    parser.add_argument("--weight", choices=WEIGHTS, action="append", help="default: all weights")
    parser.add_argument("--jobs", type=int, default=4, help="parallel builds, about 1.5 GB each (default 4)")
    parser.add_argument("--scale", type=float, default=CJK_SCALE, help=f"CJK scale (default {CJK_SCALE})")
    parser.add_argument("--shift-y", type=float, default=CJK_SHIFT_Y, help=f"CJK vertical shift (default {CJK_SHIFT_Y})")
    args = parser.parse_args()
    weights = args.weight or WEIGHTS

    stages = args.stages or ["fonts"]
    keys = args.series or list(SERIES)
    if "fonts" in stages:
        # Download up front so that parallel builds never fetch the same file.
        for file in sorted(source_files(keys, weights)):
            fetch(file)
        run([(build_task, key, weight, args.scale, args.shift_y) for key in keys for weight in weights], args.jobs)
    if "web" in stages:
        run([(build_web, weight) for weight in weights], args.jobs)
    if "package" in stages:
        package(keys)


if __name__ == "__main__":
    main()
