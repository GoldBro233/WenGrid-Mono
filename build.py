#!/usr/bin/env python3
"""Build WenGrid Mono (文格等宽): OpenMono Latin and symbols + WenYuan Sans SC CJK on a 2:1 cell grid."""

from __future__ import annotations

import argparse
import copy
import functools
import hashlib
import shutil
import time
import urllib.request
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import pathops
from fontTools import subset
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import ttProgram
from fontTools.ttLib.ttCollection import TTCollection
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent
SOURCE_DIR = ROOT / "sources"
DIST_DIR = ROOT / "dist"

VERSION = "0.300"
VENDOR_ID = "NONE"

OPENMONO_TAG = "v1.001"
WENYUAN_TAG = "v1.110"
WENYUAN_VF = "WenYuanSansSCVF.ttf"

# Pinned source files; a mismatch aborts the build.
SHA256 = {
    "OpenMono-Thin.ttf": "8f9bffbfd8cadd2810079a7ff0aa909015e2fb4c29a8dd0a70d3a9da0e3fbe40",
    "OpenMono-ThinItalic.ttf": "041ff2f934461ddce8d3ca39888a5e743c5581205abcdee4661b8694a958a4f5",
    "OpenMono-ExtraLight.ttf": "ddb0713b9117a591a021b44bdaba135d05d37b65abdcfbfb1448c878c98c5220",
    "OpenMono-ExtraLightItalic.ttf": "f7fca80980e573aee3cef6f76348a54de324c49bbc5f75e1ced260a5f0020a3c",
    "OpenMono-Light.ttf": "39e26ebb5a8b6ff50182fd2af1dcd05b5e859dcc463fbfbd5e3c3b295e1edbd2",
    "OpenMono-LightItalic.ttf": "b2f21a46d69be90456ba1447e1aa2acf09b30bc5cfd7a643ac0205eaf7e5330e",
    "OpenMono-Regular.ttf": "4c3f6c78487ec5c8fce902696f6a3500cf180142288653bf03eeb3cd5d7f23ef",
    "OpenMono-Italic.ttf": "552585911836b2c8035be74023aff32354c26bc703c401bce0d809ccb94cf80e",
    "OpenMono-Medium.ttf": "c3d1d1ec0b92aeefa8d13c54432f59c2030b705e8ed70bd045c6ef61ae487fa0",
    "OpenMono-MediumItalic.ttf": "315cf49cd67c08c02c68eb2dd7792bef3889550c47977b6a512517ef6d841b4d",
    "OpenMono-SemiBold.ttf": "b0e9edfdbf287a5e3bd45712b82900026ca729163f43a32de5161439a5bf4d29",
    "OpenMono-SemiBoldItalic.ttf": "58817ff1c2ae4f06a34d1fbf57bfc30e88b048ed6be7f1c3f2022202666fc972",
    "OpenMono-Bold.ttf": "6435449680d059347ced35a45387fec151f28fbca37c450025cba45ec582bec3",
    "OpenMono-BoldItalic.ttf": "6be1c022a595f25068e0b2eb8aecca5708b1bf2d78ae6480547d1befc807777a",
    "OpenMono-ExtraBold.ttf": "52252bbba542761ec7354a123a55fffb19e53c987f1744aae470b8c648aafde6",
    "OpenMono-ExtraBoldItalic.ttf": "74d06545deb8a0ab96c4bf2d5861ee451c2df2649a848218a410b335571f5aee",
    "OpenMono-Black.ttf": "aaad4e3370ea2478c86dde6330dfa2f1e83e1a8d55a3aad29fcf973d47c65fe2",
    "OpenMono-BlackItalic.ttf": "2e13a016d8d18377629131fc8ff6f5906087b3e07c26d21d019da72bb7b0b0f0",
    "OpenMonoNerd-Regular.ttf": "1e0e5723710fd3d49590c9dce64ec25217df34a41d55c006a887cec87276a035",
    "OpenMonoNerd-Italic.ttf": "db7576c05dccb72b11b5e450e8377edeb02ef6af93f5b86d248837b2732cfaaa",
    "OpenMonoNerd-Bold.ttf": "26464e323d4deeec7493db484765a79ecfe450a97ab8bb2cce67cabddb417565",
    "OpenMonoNerd-BoldItalic.ttf": "f0e6aa10d644544f80bd0116ed6f3f4504486306252f8d4ff136de44d6ddde5e",
    WENYUAN_VF: "9801aaba39318b229a6de046dc6aae50dbb3df94d35b191ad78c2f5cee636b09",
}

# CJK glyphs are scaled about the centre of the Source Han ideographic em box (-120..880).
# 0.94 maps WenYuan's cap height (733) onto OpenMono's (690); -20 keeps the CJK centre about
# 15 units above the Latin cap-height midline, the same relation Maple Mono CN uses.
CJK_SCALE = 0.94
CJK_CENTER_Y = 380
CJK_SHIFT_Y = -20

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

SMART_DROPOUT = bytes.fromhex("b801ff85b0048d")  # PUSHW 511, SCANCTRL, PUSHB 4, SCANTYPE

# Blocks taken from WenYuan Sans; code points OpenMono already maps keep the OpenMono glyph.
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

WEIGHTS = ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black")


@dataclass(frozen=True)
class Variant:
    family: str
    family_zh: str
    ps_family: str
    nerd: bool  # one-cell symbols and Nerd Font icons, as in OpenMono Nerd


VARIANTS = {
    "default": Variant("WenGrid Mono", "文格等宽", "WenGridMono", nerd=False),
    "nf": Variant("WenGrid Mono NF", "文格等宽 NF", "WenGridMonoNF", nerd=True),
}

# Each weight is one collection, dist/WenGridMono-<Weight>.ttc, holding these faces over a single
# glyph set: the CJK glyphs, by far the largest part, are stored once instead of four times.
FILE_FAMILY = "WenGridMono"
FACES = tuple((variant, italic) for variant in VARIANTS.values() for italic in (False, True))
ITALIC_SUFFIX = ".it"  # italic Latin glyph names in the shared glyph set

# OpenMono Nerd ships only these weights; other weights take their icons and status symbols
# from the nearest one. OpenMono's own NWID glyphs give every weight its one-cell symbols.
NERD_MASTERS = ("Regular", "Bold")

COPYRIGHT = (
    "Copyright (c) 2015-2026, Renzhi Li (aka. Belleve Invis); Copyright (c) 2025, Ahmed Hatem; "
    "Copyright (c) 2026, Anomaly. Copyright (c) 2024-2026, Takushun Wu, with Reserved Font Name "
    "'WenYuan Sans', '文渊黑体'; Copyright 2010-2025 Adobe, with Reserved Font Name 'Source'; "
    "and the other WenYuan Sans contributors listed in OFL.txt."
)
DESIGNER = "Belleve Invis, Anomaly (Latin, OpenMono); Takushun Wu, Adobe (CJK, WenYuan Sans)"
DESCRIPTION = (
    "WenGrid Mono (文格等宽): OpenMono Latin and symbols with WenYuan Sans SC CJK, "
    "every CJK character exactly two cells wide."
)
LICENSE = "This Font Software is licensed under the SIL Open Font License, Version 1.1."
LICENSE_URL = "https://openfontlicense.org"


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


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_url(file: str) -> str:
    if file == WENYUAN_VF:
        return f"https://github.com/takushun-wu/WenYuanFonts/releases/download/{WENYUAN_TAG}/{file}"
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


def wght_axis(font: TTFont):
    return next(a for a in font["fvar"].axes if a.axisTag == "wght")


def cjk_instance(vf: TTFont, wght: float) -> TTFont:
    """WenYuan Sans at `wght`, extrapolated linearly below the wght axis minimum."""
    lo = wght_axis(vf).minValue
    if wght >= lo:
        return instancer.instantiateVariableFont(vf, {"wght": wght, "ital": 0})
    font = instancer.instantiateVariableFont(vf, {"wght": lo, "ital": 0})
    step = instancer.instantiateVariableFont(vf, {"wght": lo + EXTRAPOLATE_STEP, "ital": 0})
    t = (wght - lo) / EXTRAPOLATE_STEP
    glyf, step_glyf = font["glyf"], step["glyf"]
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if glyph.numberOfContours > 0:  # WenYuan CJK has no composites
            glyph.coordinates = glyph.coordinates + (step_glyf[name].coordinates - glyph.coordinates) * t
            glyph.recalcBounds(glyf)
    return font


def calibrate_wght(probe: TTFont, target_ink: float) -> float:
    """WenYuan wght whose mean GRAY_CJK ink reaches `target_ink`, clamped to the reachable range."""
    axis = wght_axis(probe)
    lo, hi = axis.minValue - EXTRAPOLATE_LIMIT, axis.maxValue

    def probe_ink(wght: float) -> float:
        return mean_ink(cjk_instance(probe, wght), GRAY_CJK)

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
    """Glyphs appended to `font`, the glyph set that every face of one weight shares.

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


def nerd_mapping(src: TTFont, pool: GlyphPool, weight: str, italic: bool) -> dict[int, str]:
    """Code points where OpenMono Nerd differs from the OpenMono style `src`, mapped into `pool`."""
    narrow, copied, _ = nerd_plan(italic)
    master = min(NERD_MASTERS, key=lambda m: abs(WEIGHTS.index(m) - WEIGHTS.index(weight)))
    nerd = TTFont(fetch(f"OpenMonoNerd-{style_token(master, italic)}.ttf"))
    nerd_glyphs = nerd.getGlyphSet()
    nerd_glyf = nerd["glyf"]
    nerd_cmap = nerd.getBestCmap()

    cmap = src.getBestCmap()
    narrow_map = gsub_single(src, "NWID")
    mapping = {cp: narrow_map[cmap[cp]] for cp in narrow}
    for cp in sorted(copied):
        src_name = nerd_cmap[cp]
        glyph = nerd_glyf[src_name]
        if glyph.isComposite():  # component names differ between the fonts
            advance, ops = outline(nerd, nerd_glyphs, src_name)
            pen = TTGlyphPen(None)
            for op, args in ops:
                getattr(pen, op)(*args)
            glyph = pen.glyph()
        else:  # verbatim, so the outline stays point-for-point identical
            glyph = copy.deepcopy(glyph)
            advance = nerd["hmtx"][src_name][0]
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


def set_names(font: TTFont, variant: Variant, weight: str, italic: bool) -> None:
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
        5: f"Version {VERSION}; OpenMono {OPENMONO_TAG[1:]} + WenYuan Sans {WENYUAN_TAG[1:]}",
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


def make_face(data: bytes, order: list[str], src: TTFont, variant: Variant, weight: str, italic: bool,
              mapping: dict[int, str]) -> TTFont:
    """One face of the collection: the shared glyph set in `data`, with its own cmap and names.

    The glyph tables stay as the raw bytes in `data`, so the collection stores them once. Italic
    faces take their layout tables and slant metadata from the italic OpenMono style `src`.
    """
    face = TTFont(BytesIO(data), recalcBBoxes=False, recalcTimestamp=False)
    face.setGlyphOrder(order)
    if italic:
        for tag in ("GSUB", "GPOS", "GDEF", "post"):
            face[tag] = src[tag]
        face["head"].macStyle = src["head"].macStyle
        for attr in ("caretSlopeRise", "caretSlopeRun", "caretOffset"):
            setattr(face["hhea"], attr, getattr(src["hhea"], attr))
    face["cmap"] = copy.deepcopy(src["cmap"])
    update_cmap(face, mapping, nerd_plan(italic)[2] if variant.nerd else frozenset())
    face["OS/2"] = copy.deepcopy(src["OS/2"])
    set_names(face, variant, weight, italic)
    os2 = face["OS/2"]
    os2.achVendID = VENDOR_ID
    os2.recalcUnicodeRanges(face)
    os2.recalcCodePageRanges(face)
    # The Latin cell, as in Maple Mono CN and OpenMono Nerd: some apps size the cell from it, and
    # the all-glyph average (about 1120) would double it. fontbakery's xAvgCharWidth WARN is expected.
    os2.xAvgCharWidth = face["hmtx"][face.getBestCmap()[ord("0")]][0]
    return face


def build_weight(weight: str, cjk: TTFont, scale: float, shift_y: float) -> Path:
    """Write one collection holding every FACES style of `weight` over a single glyph set."""
    union = TTFont(fetch(f"OpenMono-{weight}.ttf"))
    italic = TTFont(fetch(f"OpenMono-{style_token(weight, True)}.ttf"))
    # Rename before any glyph table is read, so italic glyphs can sit beside the upright ones.
    italic.setGlyphOrder([name + ITALIC_SUFFIX for name in italic.getGlyphOrder()])
    sources = {False: union, True: italic}
    pool = GlyphPool(union)
    for name in italic.getGlyphOrder():
        pool.append(name, italic["glyf"][name], italic["hmtx"][name][0])

    base = {slope: font.getBestCmap() for slope, font in sources.items()}
    shared_cjk = cjk_mapping(pool, cjk, base[False].keys() & base[True].keys(), scale, shift_y)
    mappings = {}
    for variant, slope in FACES:
        mapping = {cp: name for cp, name in shared_cjk.items() if cp not in base[slope]}
        if variant.nerd:
            mapping |= nerd_mapping(sources[slope], pool, weight, slope)
        mapping |= replaced_mapping(pool, cjk, base[slope] | mapping, scale, shift_y)
        mappings[variant, slope] = mapping
    pool.flush()

    union["head"].fontRevision = float(VERSION)
    # Unhinted TrueType: turn on smart dropout control so thin strokes keep their pixels.
    prep = newTable("prep")
    prep.program = ttProgram.Program()
    prep.program.fromBytecode(SMART_DROPOUT)
    union["prep"] = prep
    buffer = BytesIO()
    union.save(buffer)
    order = union.getGlyphOrder()

    collection = TTCollection()
    collection.fonts = [
        make_face(buffer.getvalue(), order, sources[slope], variant, weight, slope, mappings[variant, slope])
        for variant, slope in FACES
    ]
    DIST_DIR.mkdir(exist_ok=True)
    out = DIST_DIR / f"{FILE_FAMILY}-{weight}.ttc"
    collection.save(out)
    print(f"  {out.relative_to(ROOT)}: {len(FACES)} faces, {len(order)} glyphs, {out.stat().st_size / 1e6:.1f} MB")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weight", choices=WEIGHTS, action="append", help="default: all weights")
    parser.add_argument("--scale", type=float, default=CJK_SCALE, help=f"CJK scale (default {CJK_SCALE})")
    parser.add_argument("--shift-y", type=float, default=CJK_SHIFT_Y, help=f"CJK vertical shift (default {CJK_SHIFT_Y})")
    args = parser.parse_args()

    vf = TTFont(fetch(WENYUAN_VF))
    probe = TTFont(fetch(WENYUAN_VF))
    options = subset.Options()
    options.layout_features = []
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=[ord(c) for c in GRAY_CJK])
    subsetter.subset(probe)
    axis_min = wght_axis(vf).minValue

    for weight in args.weight or WEIGHTS:
        # Italic styles share the upright CJK: WenYuan CJK stays upright in italics.
        latin_ink = mean_ink(TTFont(fetch(f"OpenMono-{weight}.ttf")), GRAY_LATIN)
        ratio = GRAY_RATIO_AT_400 + GRAY_RATIO_PER_100 * (weight_value(weight) - 400) / 100
        wght = calibrate_wght(probe, ratio * 2 * latin_ink / args.scale**2)
        started = time.monotonic()
        cjk = cjk_instance(vf, wght)
        achieved = mean_ink(cjk, GRAY_CJK) * args.scale**2 / (2 * latin_ink)
        print(
            f"{weight}: gray ratio {achieved:.3f} (target {ratio:.3f}), WenYuan wght {wght:g}"
            f"{' extrapolated' if wght < axis_min else ''}, instanced in {time.monotonic() - started:.1f}s"
        )
        build_weight(weight, cjk, args.scale, args.shift_y)


if __name__ == "__main__":
    main()
