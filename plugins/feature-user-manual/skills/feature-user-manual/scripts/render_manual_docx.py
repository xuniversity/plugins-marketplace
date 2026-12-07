#!/usr/bin/env python3
"""Config-driven publication-grade DOCX user manual builder.

Reads a structured JSON manual specification and renders a clean, printable
A4 Word (.docx) user manual with cover, metadata card, auto-drawn high-DPI
workflow diagrams, three-tone callouts, styled repeating-header tables,
framed PC screenshots, side-by-side mobile H5 screenshots, and FAQ blocks.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import io
import json
import math
from pathlib import Path
import re
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageOps
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor


CONTENT_WIDTH_CM = 16.6

TEXT_MAIN = RGBColor(0x22, 0x26, 0x2A)
TEXT_MUTED = RGBColor(0x5B, 0x64, 0x70)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER_HEX = "D1D9E0"

ACCENT_AMBER_HEX = "B45309"
ACCENT_AMBER_BG = "FFFBEB"
ACCENT_AMBER_RGB = RGBColor(0x92, 0x40, 0x0E)

ACCENT_BLUE_HEX = "1D4ED8"
ACCENT_BLUE_BG = "EFF6FF"
ACCENT_BLUE_RGB = RGBColor(0x1E, 0x40, 0xAF)


@dataclass(frozen=True)
class ThemePalette:
    primary_hex: str
    primary_mid_hex: str
    primary_light_hex: str
    row_alt_hex: str
    border_tint_hex: str

    @property
    def primary_rgb(self) -> RGBColor:
        return hex_to_rgbcolor(self.primary_hex)

    @property
    def primary_mid_rgb(self) -> RGBColor:
        return hex_to_rgbcolor(self.primary_mid_hex)

    @property
    def primary_tuple(self) -> tuple[int, int, int]:
        return hex_to_tuple(self.primary_hex)

    @property
    def primary_light_tuple(self) -> tuple[int, int, int]:
        return hex_to_tuple(self.primary_light_hex)


THEME_PRESETS: dict[str, ThemePalette] = {
    "blue": ThemePalette(
        primary_hex="1D4ED8",
        primary_mid_hex="1E40AF",
        primary_light_hex="EFF6FF",
        row_alt_hex="F6F9FE",
        border_tint_hex="D6E2F5",
    ),
    "green": ThemePalette(
        primary_hex="1E5631",
        primary_mid_hex="2D6A4F",
        primary_light_hex="EEF6F1",
        row_alt_hex="F7FAF8",
        border_tint_hex="D6E2DA",
    ),
    "purple": ThemePalette(
        primary_hex="6B21A8",
        primary_mid_hex="7E22CE",
        primary_light_hex="FAF5FF",
        row_alt_hex="FBF8FE",
        border_tint_hex="E4D5F3",
    ),
    "slate": ThemePalette(
        primary_hex="1E293B",
        primary_mid_hex="334155",
        primary_light_hex="F1F5F9",
        row_alt_hex="F8FAFC",
        border_tint_hex="CBD5E1",
    ),
}


def normalize_hex(value: str) -> str:
    cleaned = value.strip().lstrip("#").upper()
    if not re.fullmatch(r"[0-9A-F]{6}", cleaned):
        raise ValueError(f"Invalid hex color: {value!r} (expected #RRGGBB)")
    return cleaned


def hex_to_tuple(hex_str: str) -> tuple[int, int, int]:
    h = normalize_hex(hex_str)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def tuple_to_hex(rgb: tuple[int, int, int]) -> str:
    return "".join(f"{max(0, min(255, int(round(c)))):02X}" for c in rgb)


def hex_to_rgbcolor(hex_str: str) -> RGBColor:
    r, g, b = hex_to_tuple(hex_str)
    return RGBColor(r, g, b)


def mix_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], weight_c1: float) -> tuple[int, int, int]:
    w = max(0.0, min(1.0, weight_c1))
    return (
        int(round(c1[0] * w + c2[0] * (1.0 - w))),
        int(round(c1[1] * w + c2[1] * (1.0 - w))),
        int(round(c1[2] * w + c2[2] * (1.0 - w))),
    )


def build_palette(preset: str | None, primary_hex: str | None) -> ThemePalette:
    if primary_hex:
        p_hex = normalize_hex(primary_hex)
        p_rgb = hex_to_tuple(p_hex)
        white = (255, 255, 255)
        black = (20, 24, 28)
        mid_hex = tuple_to_hex(mix_rgb(p_rgb, black, 0.85))
        light_hex = tuple_to_hex(mix_rgb(p_rgb, white, 0.08))
        alt_hex = tuple_to_hex(mix_rgb(p_rgb, white, 0.04))
        border_tint = tuple_to_hex(mix_rgb(p_rgb, white, 0.22))
        return ThemePalette(
            primary_hex=p_hex,
            primary_mid_hex=mid_hex,
            primary_light_hex=light_hex,
            row_alt_hex=alt_hex,
            border_tint_hex=border_tint,
        )
    key = (preset or "blue").strip().lower()
    if key not in THEME_PRESETS:
        raise ValueError(f"Unknown theme preset: {key!r}. Choose from: {', '.join(THEME_PRESETS)}")
    return THEME_PRESETS[key]


def parse_inline_bold(text: str) -> list[tuple[str, bool]]:
    """Split text containing **bold** markers into (chunk, is_bold) tuples."""
    if "**" not in text:
        return [(text, False)]
    parts: list[tuple[str, bool]] = []
    pos = 0
    for match in re.finditer(r"\*\*(.+?)\*\*", text):
        if match.start() > pos:
            parts.append((text[pos : match.start()], False))
        parts.append((match.group(1), True))
        pos = match.end()
    if pos < len(text):
        parts.append((text[pos:], False))
    return parts or [(text, False)]


def find_cjk_font() -> str | None:
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    return None


def set_run_font(
    run,
    *,
    size_pt: float = 10.5,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = TEXT_MAIN,
    cn_font: str = "PingFang SC",
    en_font: str = "Calibri",
) -> None:
    run.font.name = en_font
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:eastAsia"), cn_font)
    rFonts.set(qn("w:ascii"), cn_font)
    rFonts.set(qn("w:hAnsi"), cn_font)


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:shd"):
            tcPr.remove(child)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top: int = 90, bottom: int = 90, left: int = 140, right: int = 140) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:tcMar"):
            tcPr.remove(child)
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_width_dxa(cell, width_cm: float) -> None:
    cell.width = Cm(width_cm)
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:tcW"):
            tcPr.remove(child)
    dxa = int(round(width_cm / 2.54 * 1440))
    tcW = OxmlElement("w:tcW")
    tcW.set(qn("w:w"), str(dxa))
    tcW.set(qn("w:type"), "dxa")
    tcPr.append(tcW)


def set_table_fixed_layout(table, widths_cm: list[float]) -> None:
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag in (qn("w:tblLayout"), qn("w:tblW")):
            tblPr.remove(child)
    total_dxa = int(round(sum(widths_cm) / 2.54 * 1440))
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)


def set_table_borders(table, color: str = BORDER_HEX, sz: str = "4") -> None:
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag == qn("w:tblBorders"):
            tblPr.remove(child)
    borders = parse_xml(
        f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:left w:val="none"/>
            <w:right w:val="none"/>
            <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="E5EBF0"/>
        </w:tblBorders>
        """
    )
    tblPr.append(borders)


def remove_table_borders(table) -> None:
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag == qn("w:tblBorders"):
            tblPr.remove(child)
    borders = parse_xml(
        f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="none"/>
            <w:bottom w:val="none"/>
            <w:left w:val="none"/>
            <w:right w:val="none"/>
            <w:insideH w:val="none"/>
            <w:insideV w:val="none"/>
        </w:tblBorders>
        """
    )
    tblPr.append(borders)


def set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def prepare_image_stream(path: Path, max_width_px: int = 1800, add_border: bool = True) -> io.BytesIO:
    if not path.is_file():
        raise FileNotFoundError(f"Screenshot file not found: {path}")
    with Image.open(path) as img:
        img = img.convert("RGB")
        if img.width > max_width_px:
            ratio = max_width_px / img.width
            img = img.resize((max_width_px, int(img.height * ratio)), Image.Resampling.LANCZOS)
        if add_border:
            img = ImageOps.expand(img, border=2, fill=(210, 218, 226))
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        buf.seek(0)
        return buf


def render_workflow_diagram(title: str, steps: list[dict[str, Any]], palette: ThemePalette) -> io.BytesIO:
    """Render a crisp 1-row (1-4 steps) or 2-row (5-8 steps) workflow diagram PNG."""
    if not steps:
        raise ValueError("workflow_diagram requires at least one step")

    total = len(steps)
    two_rows = total > 4
    w = 1800
    h = 500 if two_rows else 285
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    font_path = find_cjk_font()

    def load_font(size: int):
        if font_path:
            return ImageFont.truetype(font_path, size)
        return ImageFont.load_default()

    f_title = load_font(28)
    f_badge = load_font(20)
    f_sub = load_font(20)

    frame_bg = mix_rgb(palette.primary_tuple, (255, 255, 255), 0.03)
    frame_outline = mix_rgb(palette.primary_tuple, (255, 255, 255), 0.22)
    arrow_color = mix_rgb(palette.primary_tuple, (160, 170, 178), 0.35)

    draw.rounded_rectangle((12, 12, w - 12, h - 12), radius=20, fill=frame_bg, outline=frame_outline, width=2)
    draw.text((48, 32), title, fill=palette.primary_tuple, font=f_title)

    tone_map = {
        "primary": (palette.primary_tuple, palette.primary_light_tuple),
        "blue": ((29, 78, 216), (239, 246, 255)),
        "amber": ((180, 83, 9), (255, 251, 235)),
    }

    def draw_box(x: int, y: int, bw: int, bh: int, step: dict[str, Any], index: int) -> None:
        tone = str(step.get("tone") or "primary").lower()
        accent, bg = tone_map.get(tone, tone_map["primary"])
        num = str(step.get("num") or f"{index + 1:02d}")
        stitle = str(step.get("title") or "")
        ssub = str(step.get("subtitle") or "")

        draw.rounded_rectangle((x, y, x + bw, y + bh), radius=16, fill=bg, outline=accent, width=3)
        draw.rounded_rectangle((x + 18, y + 18, x + 76, y + 52), radius=10, fill=accent)
        draw.text((x + 32, y + 22), num, fill=(255, 255, 255), font=f_badge)

        # Auto-fit step title font size inside remaining card width
        max_title_w = bw - 106
        title_size = 25
        f_step = load_font(title_size)
        while title_size > 16 and draw.textlength(stitle, font=f_step) > max_title_w:
            title_size -= 2
            f_step = load_font(title_size)
        draw.text((x + 88, y + 20 + (25 - title_size) // 2), stitle, fill=(30, 36, 42), font=f_step)

        if ssub:
            max_sub_w = bw - 42
            sub_size = 20
            f_sub_fit = load_font(sub_size)
            while sub_size > 14 and draw.textlength(ssub, font=f_sub_fit) > max_sub_w:
                sub_size -= 2
                f_sub_fit = load_font(sub_size)
            draw.text((x + 22, y + 74), ssub, fill=(85, 96, 108), font=f_sub_fit)

    def draw_arrow_right(x1: int, y_mid: int, x2: int) -> None:
        draw.line((x1, y_mid, x2 - 12, y_mid), fill=arrow_color, width=4)
        draw.polygon([(x2, y_mid), (x2 - 16, y_mid - 9), (x2 - 16, y_mid + 9)], fill=arrow_color)

    if not two_rows:
        row1 = steps
        row2 = []
    else:
        split_idx = math.ceil(total / 2)
        row1 = steps[:split_idx]
        row2 = steps[split_idx:]

    pad_x = 48
    gap1 = 56
    bh = 126
    y1 = 104
    bw1 = (w - 2 * pad_x - gap1 * (len(row1) - 1)) // len(row1)

    row1_centers: list[int] = []
    for idx, step in enumerate(row1):
        x = pad_x + idx * (bw1 + gap1)
        draw_box(x, y1, bw1, bh, step, idx)
        row1_centers.append(x + bw1 // 2)
        if idx < len(row1) - 1:
            draw_arrow_right(x + bw1 + 8, y1 + bh // 2, x + bw1 + gap1 - 8)

    if row2:
        y2 = 310
        pad_x2 = 72 if len(row2) < len(row1) else pad_x
        gap2 = 72 if len(row2) < len(row1) else gap1
        bw2 = (w - 2 * pad_x2 - gap2 * (len(row2) - 1)) // len(row2)
        x_from = row1_centers[-1]
        x_to = pad_x2 + bw2 // 2
        mid_y = (y1 + bh + y2) // 2

        draw.line((x_from, y1 + bh + 4, x_from, mid_y), fill=arrow_color, width=4)
        draw.line((x_from, mid_y, x_to, mid_y), fill=arrow_color, width=4)
        draw.line((x_to, mid_y, x_to, y2 - 14), fill=arrow_color, width=4)
        draw.polygon([(x_to, y2 - 2), (x_to - 9, y2 - 18), (x_to + 9, y2 - 18)], fill=arrow_color)

        for idx, step in enumerate(row2):
            x = pad_x2 + idx * (bw2 + gap2)
            draw_box(x, y2, bw2, bh, step, len(row1) + idx)
            if idx < len(row2) - 1:
                draw_arrow_right(x + bw2 + 8, y2 + bh // 2, x + bw2 + gap2 - 8)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf


class ManualDocxBuilder:
    def __init__(self, spec: dict[str, Any], assets_dir: Path, palette: ThemePalette):
        self.spec = spec
        self.assets_dir = assets_dir
        self.palette = palette
        self.cn_font = str(spec.get("font_cn") or "PingFang SC")
        self.en_font = str(spec.get("font_en") or "Calibri")
        self.doc = Document()
        self._configure_page_and_styles()

    def _run(
        self,
        paragraph,
        text: str,
        *,
        size_pt: float = 10.5,
        bold: bool = False,
        italic: bool = False,
        color: RGBColor = TEXT_MAIN,
    ):
        r = paragraph.add_run(text)
        set_run_font(
            r,
            size_pt=size_pt,
            bold=bold,
            italic=italic,
            color=color,
            cn_font=self.cn_font,
            en_font=self.en_font,
        )
        return r

    def _add_inline_runs(
        self,
        paragraph,
        text: str,
        *,
        size_pt: float = 10.5,
        color: RGBColor = TEXT_MAIN,
        default_bold: bool = False,
    ) -> None:
        for chunk, is_bold in parse_inline_bold(text):
            if chunk:
                self._run(paragraph, chunk, size_pt=size_pt, bold=(default_bold or is_bold), color=color)

    def _configure_page_and_styles(self) -> None:
        section = self.doc.sections[0]
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.2)
        section.bottom_margin = Cm(2.1)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)
        section.different_first_page_header_footer = True

        normal = self.doc.styles["Normal"]
        normal.font.name = self.en_font
        normal.font.size = Pt(10.5)
        normal.font.color.rgb = TEXT_MAIN
        normal._element.rPr.rFonts.set(qn("w:eastAsia"), self.cn_font)

        header_title = str(
            self.spec.get("header_title")
            or self.spec.get("cover", {}).get("title", "系统使用手册").replace("\n", "")
        )
        hdr_p = section.header.paragraphs[0]
        hdr_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        self._run(hdr_p, header_title, size_pt=8.5, color=TEXT_MUTED)
        hdr_p._p.get_or_add_pPr().append(
            parse_xml(
                f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="4" w:color="{self.palette.border_tint_hex}"/></w:pBdr>'
            )
        )

        ftr_p = section.footer.paragraphs[0]
        ftr_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._run(ftr_p, "第 ", size_pt=9, color=TEXT_MUTED)
        fld_simple = OxmlElement("w:fldSimple")
        fld_simple.set(qn("w:instr"), "PAGE")
        r_num = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        rPr.append(parse_xml(f'<w:color {nsdecls("w")} w:val="5B6470"/>'))
        rPr.append(parse_xml(f'<w:sz {nsdecls("w")} w:val="18"/>'))
        r_num.append(rPr)
        fld_simple.append(r_num)
        ftr_p._p.append(fld_simple)
        self._run(ftr_p, " 页", size_pt=9, color=TEXT_MUTED)

    def _resolve_asset(self, raw_path: str) -> Path:
        p = Path(raw_path).expanduser()
        if p.is_absolute():
            return p
        return (self.assets_dir / p).resolve()

    def add_cover(self, cover: dict[str, Any]) -> None:
        banner_text = str(cover.get("banner") or "")
        if banner_text:
            bar = self.doc.add_table(rows=1, cols=1)
            bar.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_table_fixed_layout(bar, [CONTENT_WIDTH_CM])
            remove_table_borders(bar)
            cell = bar.cell(0, 0)
            set_cell_width_dxa(cell, CONTENT_WIDTH_CM)
            set_cell_shading(cell, self.palette.primary_hex)
            set_cell_margins(cell, top=130, bottom=130, left=220, right=220)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            self._run(p, banner_text, size_pt=11, bold=True, color=WHITE)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(18)
        sp.paragraph_format.space_after = Pt(0)

        p_title = self.doc.add_paragraph()
        p_title.paragraph_format.space_after = Pt(8)
        self._run(p_title, str(cover.get("title") or "系统使用手册"), size_pt=24, bold=True, color=self.palette.primary_rgb)

        subtitle = str(cover.get("subtitle") or "")
        if subtitle:
            p_sub = self.doc.add_paragraph()
            p_sub.paragraph_format.space_after = Pt(14)
            self._run(p_sub, subtitle, size_pt=12, color=TEXT_MUTED)

        p_div = self.doc.add_paragraph()
        p_div.paragraph_format.space_after = Pt(16)
        p_div._p.get_or_add_pPr().append(
            parse_xml(
                f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="18" w:space="4" w:color="{self.palette.primary_hex}"/></w:pBdr>'
            )
        )

        meta = cover.get("meta") or []
        if meta:
            widths = [3.6, CONTENT_WIDTH_CM - 3.6]
            tbl = self.doc.add_table(rows=len(meta), cols=2)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_table_fixed_layout(tbl, widths)
            set_table_borders(tbl, color=self.palette.border_tint_hex, sz="4")
            for idx, pair in enumerate(meta):
                k, v = str(pair[0]), str(pair[1])
                row = tbl.rows[idx]
                set_row_cant_split(row)
                c0, c1 = row.cells[0], row.cells[1]
                set_cell_width_dxa(c0, widths[0])
                set_cell_width_dxa(c1, widths[1])
                set_cell_shading(c0, self.palette.primary_light_hex)
                set_cell_shading(c1, "FFFFFF")
                set_cell_margins(c0, top=75, bottom=75, left=140, right=120)
                set_cell_margins(c1, top=75, bottom=75, left=140, right=140)
                p0 = c0.paragraphs[0]
                p0.paragraph_format.space_after = Pt(0)
                self._run(p0, k, size_pt=9.5, bold=True, color=self.palette.primary_rgb)
                p1 = c1.paragraphs[0]
                p1.paragraph_format.space_after = Pt(0)
                p1.paragraph_format.line_spacing = 1.28
                self._add_inline_runs(p1, v, size_pt=9.5, color=TEXT_MAIN)

        toc_items = cover.get("toc") or []
        if toc_items:
            sp2 = self.doc.add_paragraph()
            sp2.paragraph_format.space_before = Pt(12)
            sp2.paragraph_format.space_after = Pt(0)
            p_toc_hdr = self.doc.add_paragraph()
            p_toc_hdr.paragraph_format.space_after = Pt(5)
            p_toc_hdr.paragraph_format.keep_with_next = True
            self._run(p_toc_hdr, str(cover.get("toc_title") or "手册导览"), size_pt=11.5, bold=True, color=self.palette.primary_rgb)

            for item in toc_items:
                pt = self.doc.add_paragraph()
                pt.paragraph_format.space_before = Pt(1.5)
                pt.paragraph_format.space_after = Pt(2.5)
                pt.paragraph_format.left_indent = Cm(0.4)
                self._run(pt, "•  ", size_pt=9.5, bold=True, color=self.palette.primary_mid_rgb)
                self._add_inline_runs(pt, str(item), size_pt=9.5, color=TEXT_MAIN)

        self.doc.add_page_break()

    def add_h1(self, text: str, page_break_before: bool = False) -> None:
        if page_break_before:
            self.doc.add_page_break()
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4 if page_break_before else 14)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.keep_with_next = True
        p._p.get_or_add_pPr().append(
            parse_xml(
                f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="{self.palette.primary_hex}"/></w:pBdr>'
            )
        )
        self._run(p, text, size_pt=15, bold=True, color=self.palette.primary_rgb)

    def add_h2(self, text: str) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.keep_with_next = True
        self._run(p, text, size_pt=12.5, bold=True, color=self.palette.primary_mid_rgb)

    def add_h3(self, text: str) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3.5)
        p.paragraph_format.keep_with_next = True
        self._run(p, text, size_pt=11, bold=True, color=TEXT_MAIN)

    def add_paragraph(self, text: str, space_after: float = 5.0) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.4
        self._add_inline_runs(p, text, size_pt=10.5, color=TEXT_MAIN)

    def add_list(self, items: list[Any], ordered: bool = False) -> None:
        for idx, item in enumerate(items, start=1):
            p = self.doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(3.5)
            p.paragraph_format.line_spacing = 1.38
            p.paragraph_format.left_indent = Cm(0.55)
            p.paragraph_format.first_line_indent = Cm(-0.35)
            prefix = f"{idx}. " if ordered else "•  "
            self._run(p, prefix, size_pt=10.5, bold=True, color=self.palette.primary_mid_rgb)
            if isinstance(item, dict):
                lead = str(item.get("lead") or "")
                body = str(item.get("text") or "")
                if lead:
                    self._run(p, lead, size_pt=10.5, bold=True, color=TEXT_MAIN)
                if body:
                    self._add_inline_runs(p, body, size_pt=10.5, color=TEXT_MAIN)
            else:
                self._add_inline_runs(p, str(item), size_pt=10.5, color=TEXT_MAIN)

    def add_callout(self, title: str, body: str, kind: str = "info") -> None:
        styles = {
            "info": (self.palette.primary_hex, self.palette.primary_light_hex, self.palette.primary_rgb),
            "warn": (ACCENT_AMBER_HEX, ACCENT_AMBER_BG, ACCENT_AMBER_RGB),
            "tip": (ACCENT_BLUE_HEX, ACCENT_BLUE_BG, ACCENT_BLUE_RGB),
        }
        border_hex, bg_hex, title_rgb = styles.get(kind.lower(), styles["info"])
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_fixed_layout(tbl, [CONTENT_WIDTH_CM])
        set_row_cant_split(tbl.rows[0])
        cell = tbl.cell(0, 0)
        set_cell_width_dxa(cell, CONTENT_WIDTH_CM)
        set_cell_shading(cell, bg_hex)
        set_cell_margins(cell, top=105, bottom=105, left=180, right=160)
        cell._tc.get_or_add_tcPr().append(
            parse_xml(
                f"""
                <w:tcBorders {nsdecls("w")}>
                    <w:top w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>
                    <w:bottom w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>
                    <w:right w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>
                    <w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>
                </w:tcBorders>
                """
            )
        )
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.38
        if title:
            self._run(p, f"{title}：", size_pt=10, bold=True, color=title_rgb)
        self._add_inline_runs(p, body, size_pt=10, color=TEXT_MAIN)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)

    def add_styled_table(
        self,
        headers: list[str],
        rows: list[list[str]],
        col_widths: list[float] | None = None,
        bold_cols: list[int] | None = None,
    ) -> None:
        ncols = len(headers)
        if col_widths and len(col_widths) == ncols:
            total = sum(col_widths)
            widths_cm = [w / total * CONTENT_WIDTH_CM for w in col_widths]
        else:
            widths_cm = [CONTENT_WIDTH_CM / ncols] * ncols

        bold_set = set(bold_cols) if bold_cols is not None else ({0} if ncols <= 3 else {1})

        tbl = self.doc.add_table(rows=len(rows) + 1, cols=ncols)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_fixed_layout(tbl, widths_cm)
        set_table_borders(tbl)

        hdr_row = tbl.rows[0]
        set_row_header(hdr_row)
        set_row_cant_split(hdr_row)
        for j, h in enumerate(headers):
            c = hdr_row.cells[j]
            set_cell_width_dxa(c, widths_cm[j])
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(c, self.palette.primary_hex)
            set_cell_margins(c, top=95, bottom=95, left=115, right=115)
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            self._run(p, str(h), size_pt=9.5, bold=True, color=WHITE)

        for i, rdata in enumerate(rows):
            row = tbl.rows[i + 1]
            set_row_cant_split(row)
            bg = self.palette.row_alt_hex if i % 2 == 1 else "FFFFFF"
            for j in range(ncols):
                val = str(rdata[j]) if j < len(rdata) else ""
                c = row.cells[j]
                set_cell_width_dxa(c, widths_cm[j])
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_shading(c, bg)
                set_cell_margins(c, top=80, bottom=80, left=115, right=115)
                p = c.paragraphs[0]
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.3
                self._add_inline_runs(p, val, size_pt=9.5, color=TEXT_MAIN, default_bold=(j in bold_set))

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)

    def add_figure_stream(self, stream: io.BytesIO, caption: str, width_cm: float = 15.8) -> None:
        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(4)
        p_img.paragraph_format.space_after = Pt(3)
        p_img.paragraph_format.keep_with_next = True
        p_img.add_run().add_picture(stream, width=Cm(min(width_cm, CONTENT_WIDTH_CM)))

        if caption:
            p_cap = self.doc.add_paragraph()
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_before = Pt(0)
            p_cap.paragraph_format.space_after = Pt(9)
            self._run(p_cap, caption, size_pt=9, italic=True, color=TEXT_MUTED)

    def add_mobile_pair(self, items: list[dict[str, Any]]) -> None:
        if not items:
            return
        count = len(items)
        cell_w = CONTENT_WIDTH_CM / count
        img_w = min(6.4 if count == 2 else 4.9, cell_w - 0.8)
        tbl = self.doc.add_table(rows=2, cols=count)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_fixed_layout(tbl, [cell_w] * count)
        remove_table_borders(tbl)
        set_row_cant_split(tbl.rows[0])
        set_row_cant_split(tbl.rows[1])

        for idx, item in enumerate(items):
            path = self._resolve_asset(str(item["path"]))
            cap = str(item.get("caption") or "")

            c_img = tbl.rows[0].cells[idx]
            set_cell_width_dxa(c_img, cell_w)
            set_cell_margins(c_img, top=40, bottom=40, left=60, right=60)
            p = c_img.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(prepare_image_stream(path, max_width_px=900, add_border=True), width=Cm(img_w))

            c_cap = tbl.rows[1].cells[idx]
            set_cell_width_dxa(c_cap, cell_w)
            set_cell_margins(c_cap, top=20, bottom=80, left=60, right=60)
            pc = c_cap.paragraphs[0]
            pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
            self._run(pc, cap, size_pt=9, italic=True, color=TEXT_MUTED)

    def add_faq(self, items: list[dict[str, Any]]) -> None:
        for item in items:
            pq = self.doc.add_paragraph()
            pq.paragraph_format.space_before = Pt(8)
            pq.paragraph_format.space_after = Pt(2.5)
            pq.paragraph_format.keep_with_next = True
            self._run(pq, str(item.get("q") or ""), size_pt=10.5, bold=True, color=self.palette.primary_rgb)

            pa = self.doc.add_paragraph()
            pa.paragraph_format.space_before = Pt(0)
            pa.paragraph_format.space_after = Pt(6)
            pa.paragraph_format.left_indent = Cm(0.4)
            pa.paragraph_format.line_spacing = 1.4
            self._add_inline_runs(pa, str(item.get("a") or ""), size_pt=10, color=TEXT_MAIN)

    def render_block(self, block: dict[str, Any]) -> None:
        btype = str(block.get("type") or "").strip().lower()
        if btype == "h2":
            self.add_h2(str(block["text"]))
        elif btype == "h3":
            self.add_h3(str(block["text"]))
        elif btype == "paragraph":
            self.add_paragraph(str(block["text"]))
        elif btype == "bullets":
            self.add_list(list(block.get("items") or []), ordered=False)
        elif btype == "steps":
            self.add_list(list(block.get("items") or []), ordered=True)
        elif btype == "callout":
            self.add_callout(
                str(block.get("title") or ""),
                str(block.get("body") or ""),
                kind=str(block.get("kind") or "info"),
            )
        elif btype == "table":
            self.add_styled_table(
                headers=list(block["headers"]),
                rows=list(block["rows"]),
                col_widths=block.get("col_widths"),
                bold_cols=block.get("bold_cols"),
            )
        elif btype == "workflow_diagram":
            stream = render_workflow_diagram(
                title=str(block.get("title") or "业务闭环流程图"),
                steps=list(block.get("steps") or []),
                palette=self.palette,
            )
            self.add_figure_stream(
                stream,
                caption=str(block.get("caption") or ""),
                width_cm=float(block.get("width_cm") or 16.0),
            )
        elif btype == "figure":
            img_path = self._resolve_asset(str(block["path"]))
            stream = prepare_image_stream(
                img_path,
                max_width_px=int(block.get("max_width_px") or 1800),
                add_border=bool(block.get("border", True)),
            )
            self.add_figure_stream(
                stream,
                caption=str(block.get("caption") or ""),
                width_cm=float(block.get("width_cm") or 15.8),
            )
        elif btype == "mobile_pair":
            self.add_mobile_pair(list(block.get("items") or []))
        elif btype == "faq":
            self.add_faq(list(block.get("items") or []))
        else:
            raise ValueError(f"Unsupported block type: {btype!r}")

    def build(self, output_path: Path) -> Path:
        if "cover" in self.spec and self.spec["cover"]:
            self.add_cover(self.spec["cover"])

        for section in self.spec.get("sections") or []:
            self.add_h1(
                str(section["title"]),
                page_break_before=bool(section.get("page_break_before", False)),
            )
            for block in section.get("blocks") or []:
                self.render_block(block)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(str(output_path))
        return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render a structured JSON spec into a polished DOCX user manual.")
    parser.add_argument("--spec", required=True, help="Path to manual specification JSON file.")
    parser.add_argument("--output", required=True, help="Output .docx file path.")
    parser.add_argument("--assets-dir", default=None, help="Base directory for relative screenshot paths.")
    parser.add_argument("--theme", choices=sorted(THEME_PRESETS.keys()), default=None, help="Override theme preset.")
    parser.add_argument("--primary-hex", default=None, help="Override primary hex color (e.g. #1E5631).")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    assets_dir = Path(args.assets_dir).expanduser().resolve() if args.assets_dir else spec_path.parent
    output_path = Path(args.output).expanduser().resolve()

    theme_cfg = spec.get("theme") or {}
    palette = build_palette(
        preset=args.theme or theme_cfg.get("preset"),
        primary_hex=args.primary_hex or theme_cfg.get("primary_hex"),
    )

    builder = ManualDocxBuilder(spec=spec, assets_dir=assets_dir, palette=palette)
    saved = builder.build(output_path)
    print(f"OK: generated {saved} ({saved.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
