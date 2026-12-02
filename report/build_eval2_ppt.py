"""Build the 5-slide Software Engineering Lab Evaluation 2 PowerPoint deck for CarbonLens.

Creates a 16:9 widescreen `.pptx` using pure OpenXML with fully editable
shapes, vector connectors/curves, tables, and typography in a calm pastel
editorial palette.
"""

from __future__ import annotations

import html
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

OUT_PPTX = Path(__file__).resolve().parent / "CarbonLens_Lab_Eval_2.pptx"

# 16:9 widescreen dimensions in EMUs (13.333... in x 7.5 in)
SLIDE_W = 12192000
SLIDE_H = 6858000
EMU_PER_IN = 914400
EMU_PER_PT = 12700


def inches(val: float) -> int:
    return int(round(val * EMU_PER_IN))


def pt_to_emu(val: float) -> int:
    return int(round(val * EMU_PER_PT))


# Editorial Pastel Color System (hex RGB)
BG_IVORY = "FAF8F3"
CARD_WHITE = "FFFFFF"
CARD_WARM = "F4F1EA"
BORDER_STONE = "DDD7CB"
DIVIDER_STONE = "E4DFD5"

TEXT_CHARCOAL = "23272A"
TEXT_SLATE = "525A61"
TEXT_MUTED = "848B92"

SAGE_FILL = "E8F0E9"
SAGE_ACCENT = "6E9473"
SAGE_DEEP = "35563A"

BLUE_FILL = "E8EFF6"
BLUE_ACCENT = "6488AA"
BLUE_DEEP = "294866"

LAV_FILL = "EFEBF7"
LAV_ACCENT = "8E7FB8"
LAV_DEEP = "463A6B"

PEACH_FILL = "FBECE6"
PEACH_ACCENT = "D17E60"
PEACH_DEEP = "8B3E23"

CODE_BG = "F1F4F7"

FONT_HEAD = "Georgia"
FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"


@dataclass
class Run:
    text: str
    size: float = 11.0
    bold: bool = False
    italic: bool = False
    color: str = TEXT_CHARCOAL
    font: str = FONT_SANS
    link_rid: str | None = None


@dataclass
class Para:
    runs: list[Run]
    align: str = "l"  # l, ctr, r
    space_after: float = 2.0
    space_before: float = 0.0
    line_spacing: float = 115.0  # percent


class SlideBuilder:
    """Collects native OOXML shapes and relationships for a single slide."""

    def __init__(self, slide_num: int, total_slides: int = 5) -> None:
        self.slide_num = slide_num
        self.total_slides = total_slides
        self.shapes: list[str] = []
        self.rels: list[tuple[str, str, str, str]] = []  # (rid, type, target, mode)
        self._shape_id = 2

    def _next_id(self) -> int:
        sid = self._shape_id
        self._shape_id += 1
        return sid

    def add_hyperlink(self, url: str) -> str:
        rid = f"rId{len(self.rels) + 2}"  # rId1 is slideLayout
        self.rels.append(
            (
                rid,
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                url,
                "External",
            )
        )
        return rid

    def _render_paras(self, paras: list[Para], valign: str = "t", pads: tuple[float, float, float, float] = (0.08, 0.08, 0.05, 0.05)) -> str:
        l_ins, r_ins, t_ins, b_ins = [inches(v) for v in pads]
        p_xmls: list[str] = []
        for p in paras:
            spc_bef = f'<a:spcBef><a:spcPts val="{int(p.space_before * 100)}"/></a:spcBef>' if p.space_before else ""
            spc_aft = f'<a:spcAft><a:spcPts val="{int(p.space_after * 100)}"/></a:spcAft>' if p.space_after else ""
            ln_spc = f'<a:lnSpc><a:spcPct val="{int(p.line_spacing * 1000)}"/></a:lnSpc>'
            r_xmls: list[str] = []
            for r in p.runs:
                sz = int(round(r.size * 100))
                b_attr = ' b="1"' if r.bold else ""
                i_attr = ' i="1"' if r.italic else ""
                u_attr = ' u="sng"' if r.link_rid else ""
                hlink = f'<a:hlinkClick r:id="{r.link_rid}"/>' if r.link_rid else ""
                r_xmls.append(
                    f'<a:r><a:rPr lang="en-US" sz="{sz}"{b_attr}{i_attr}{u_attr} dirty="0">'
                    f'<a:solidFill><a:srgbClr val="{r.color}"/></a:solidFill>'
                    f'<a:latin typeface="{html.escape(r.font)}"/>'
                    f'<a:cs typeface="{html.escape(r.font)}"/>'
                    f"{hlink}"
                    f"</a:rPr><a:t>{html.escape(r.text)}</a:t></a:r>"
                )
            p_xmls.append(
                f'<a:p><a:pPr algn="{p.align}">{ln_spc}{spc_bef}{spc_aft}</a:pPr>'
                + "".join(r_xmls)
                + "</a:p>"
            )
        return (
            f'<p:txBody><a:bodyPr wrap="square" lIns="{l_ins}" rIns="{r_ins}" '
            f'tIns="{t_ins}" bIns="{b_ins}" anchor="{valign}"/>'
            f"<a:lstStyle/>{''.join(p_xmls)}</p:txBody>"
        )

    def add_textbox(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        paras: list[Para],
        valign: str = "t",
        pads: tuple[float, float, float, float] = (0.04, 0.04, 0.02, 0.02),
    ) -> None:
        sid = self._next_id()
        tx = self._render_paras(paras, valign=valign, pads=pads)
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="TextBox {sid}"/>'
            f'<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{inches(x)}" y="{inches(y)}"/>'
            f'<a:ext cx="{inches(w)}" cy="{inches(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            f"{tx}</p:sp>"
        )

    def add_rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: str | None = CARD_WHITE,
        border: str | None = BORDER_STONE,
        border_pt: float = 0.75,
        rounded: bool = True,
        radius: int = 8000,
        dash: str | None = None,
        paras: list[Para] | None = None,
        valign: str = "ctr",
        pads: tuple[float, float, float, float] = (0.10, 0.10, 0.06, 0.06),
    ) -> None:
        sid = self._next_id()
        geom = (
            f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {radius}"/></a:avLst></a:prstGeom>'
            if rounded
            else '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        )
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
        if border:
            dash_xml = f'<a:prstDash val="{dash}"/>' if dash else ""
            ln_xml = f'<a:ln w="{pt_to_emu(border_pt)}"><a:solidFill><a:srgbClr val="{border}"/></a:solidFill>{dash_xml}</a:ln>'
        else:
            ln_xml = '<a:ln><a:noFill/></a:ln>'
        tx = self._render_paras(paras, valign=valign, pads=pads) if paras else "<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>"
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Shape {sid}"/>'
            f"<p:cNvSpPr/><p:nvPr/></p:nvSpPr>"
            f'<p:spPr><a:xfrm><a:off x="{inches(x)}" y="{inches(y)}"/>'
            f'<a:ext cx="{inches(w)}" cy="{inches(h)}"/></a:xfrm>'
            f"{geom}{fill_xml}{ln_xml}</p:spPr>{tx}</p:sp>"
        )

    def add_oval(
        self,
        cx: float,
        cy: float,
        w: float,
        h: float,
        fill: str | None = BLUE_FILL,
        border: str | None = BLUE_ACCENT,
        border_pt: float = 1.25,
        dash: str | None = None,
        paras: list[Para] | None = None,
    ) -> None:
        sid = self._next_id()
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
        if border:
            dash_xml = f'<a:prstDash val="{dash}"/>' if dash else ""
            ln_xml = f'<a:ln w="{pt_to_emu(border_pt)}"><a:solidFill><a:srgbClr val="{border}"/></a:solidFill>{dash_xml}</a:ln>'
        else:
            ln_xml = '<a:ln><a:noFill/></a:ln>'
        tx = self._render_paras(paras, valign="ctr", pads=(0.02, 0.02, 0.01, 0.01)) if paras else "<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>"
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Oval {sid}"/>'
            f"<p:cNvSpPr/><p:nvPr/></p:nvSpPr>"
            f'<p:spPr><a:xfrm><a:off x="{inches(cx - w / 2)}" y="{inches(cy - h / 2)}"/>'
            f'<a:ext cx="{inches(w)}" cy="{inches(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>{fill_xml}{ln_xml}</p:spPr>{tx}</p:sp>'
        )

    def add_arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: str = TEXT_SLATE,
        pt: float = 1.35,
        dashed: bool = False,
        head: bool = True,
    ) -> None:
        sid = self._next_id()
        min_x, min_y = min(x1, x2), min(y1, y2)
        w = max(abs(x2 - x1), 0.001)
        h = max(abs(y2 - y1), 0.001)
        # Use custGeom in a tight bounding box so arbitrary diagonal arrows render identically in PPT & LibreOffice
        sx = int(round((x1 - min_x) / w * 100000)) if abs(x2 - x1) >= 0.001 else 0
        sy = int(round((y1 - min_y) / h * 100000)) if abs(y2 - y1) >= 0.001 else 0
        ex = int(round((x2 - min_x) / w * 100000)) if abs(x2 - x1) >= 0.001 else 0
        ey = int(round((y2 - min_y) / h * 100000)) if abs(y2 - y1) >= 0.001 else 0
        dash_xml = '<a:prstDash val="dash"/>' if dashed else ""
        tail_xml = '<a:tailEnd type="triangle" w="med" len="med"/>' if head else ""
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Arrow {sid}"/>'
            f"<p:cNvSpPr/><p:nvPr/></p:nvSpPr>"
            f'<p:spPr><a:xfrm><a:off x="{inches(min_x)}" y="{inches(min_y)}"/>'
            f'<a:ext cx="{inches(w)}" cy="{inches(h)}"/></a:xfrm>'
            f'<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="0" b="0"/>'
            f'<a:pathLst><a:path w="100000" h="100000"><a:moveTo><a:pt x="{sx}" y="{sy}"/></a:moveTo>'
            f'<a:lnTo><a:pt x="{ex}" y="{ey}"/></a:lnTo></a:path></a:pathLst></a:custGeom>'
            f'<a:noFill/><a:ln w="{pt_to_emu(pt)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f"{dash_xml}{tail_xml}</a:ln></p:spPr></p:sp>"
        )

    def add_quad_curve_arrow(
        self,
        x1: float,
        y1: float,
        cx: float,
        cy: float,
        x2: float,
        y2: float,
        color: str = TEXT_SLATE,
        pt: float = 1.35,
        dashed: bool = False,
    ) -> None:
        """Add an editable quadratic Bezier curved arrow in native OOXML custGeom."""
        sid = self._next_id()
        xs = [x1, cx, x2]
        ys = [y1, cy, y2]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        w = max(max_x - min_x, 0.05)
        h = max(max_y - min_y, 0.05)

        def nx(vx: float) -> int:
            return int(round((vx - min_x) / w * 100000))

        def ny(vy: float) -> int:
            return int(round((vy - min_y) / h * 100000))

        dash_xml = '<a:prstDash val="dash"/>' if dashed else ""
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="CurveArrow {sid}"/>'
            f"<p:cNvSpPr/><p:nvPr/></p:nvSpPr>"
            f'<p:spPr><a:xfrm><a:off x="{inches(min_x)}" y="{inches(min_y)}"/>'
            f'<a:ext cx="{inches(w)}" cy="{inches(h)}"/></a:xfrm>'
            f'<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="0" b="0"/>'
            f'<a:pathLst><a:path w="100000" h="100000">'
            f'<a:moveTo><a:pt x="{nx(x1)}" y="{ny(y1)}"/></a:moveTo>'
            f'<a:quadBezTo><a:pt x="{nx(cx)}" y="{ny(cy)}"/><a:pt x="{nx(x2)}" y="{ny(y2)}"/></a:quadBezTo>'
            f"</a:path></a:pathLst></a:custGeom>"
            f'<a:noFill/><a:ln w="{pt_to_emu(pt)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'{dash_xml}<a:tailEnd type="triangle" w="med" len="med"/></a:ln></p:spPr></p:sp>'
        )

    def add_table(
        self,
        x: float,
        y: float,
        col_widths: list[float],
        row_heights: list[float],
        rows: list[list[tuple[list[Para], str]]],  # (paras, bg_hex)
        border_color: str = BORDER_STONE,
        pads: tuple[float, float, float, float] = (0.06, 0.06, 0.03, 0.03),
    ) -> None:
        sid = self._next_id()
        total_w = sum(col_widths)
        total_h = sum(row_heights)
        grid_cols = "".join(f'<a:gridCol w="{inches(cw)}"/>' for cw in col_widths)
        tr_xmls: list[str] = []
        l_ins, r_ins, t_ins, b_ins = [inches(v) for v in pads]
        b_emu = pt_to_emu(0.65)
        b_line = f'<a:ln w="{b_emu}"><a:solidFill><a:srgbClr val="{border_color}"/></a:solidFill></a:ln>'
        borders = (
            f"{b_line.replace('<a:ln', '<a:lnL').replace('</a:ln>', '</a:lnL>')}"
            f"{b_line.replace('<a:ln', '<a:lnR').replace('</a:ln>', '</a:lnR>')}"
            f"{b_line.replace('<a:ln', '<a:lnT').replace('</a:ln>', '</a:lnT>')}"
            f"{b_line.replace('<a:ln', '<a:lnB').replace('</a:ln>', '</a:lnB>')}"
        )

        for r_idx, row in enumerate(rows):
            rh = inches(row_heights[r_idx])
            tc_xmls: list[str] = []
            for paras, bg in row:
                tx = self._render_paras(paras, valign="ctr", pads=pads).replace("<p:txBody>", "<a:txBody>").replace("</p:txBody>", "</a:txBody>")
                # Ensure a:bodyPr in table cell uses exact cell margins
                tc_xmls.append(
                    f'<a:tc>{tx}<a:tcPr marL="{l_ins}" marR="{r_ins}" marT="{t_ins}" marB="{b_ins}" anchor="ctr">'
                    f'{borders}<a:solidFill><a:srgbClr val="{bg}"/></a:solidFill></a:tcPr></a:tc>'
                )
            tr_xmls.append(f'<a:tr h="{rh}">{"".join(tc_xmls)}</a:tr>')

        self.shapes.append(
            f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{sid}" name="Table {sid}"/>'
            f'<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{inches(x)}" y="{inches(y)}"/><a:ext cx="{inches(total_w)}" cy="{inches(total_h)}"/></p:xfrm>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
            f'<a:tbl><a:tblPr firstRow="1" bandRow="0"/><a:tblGrid>{grid_cols}</a:tblGrid>'
            f'{"".join(tr_xmls)}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>'
        )

    def add_chrome(self, eyebrow: str, title: str, tag: str | None = None, tag_fill: str = SAGE_FILL, tag_fg: str = SAGE_DEEP) -> None:
        """Apply consistent editorial header, divider, and footer."""
        self.add_textbox(
            0.55,
            0.28,
            8.5,
            0.24,
            [Para([Run(eyebrow.upper(), size=8.5, bold=True, color=SAGE_DEEP, font=FONT_SANS)])],
        )
        self.add_textbox(
            0.55,
            0.49,
            10.2,
            0.46,
            [Para([Run(title, size=21.5, bold=True, color=TEXT_CHARCOAL, font=FONT_HEAD)])],
        )
        if tag:
            tw = 2.38 if len(tag) > 28 else 2.0
            tx = 12.78 - tw
            self.add_rect(
                tx,
                0.42,
                tw,
                0.36,
                fill=tag_fill,
                border=None,
                rounded=True,
                radius=25000,
                paras=[Para([Run(tag, size=8.8, bold=True, color=tag_fg, font=FONT_SANS)], align="ctr", space_after=0)],
                pads=(0.04, 0.04, 0.02, 0.02),
            )
        # Hairline divider
        self.add_rect(0.55, 1.00, 12.23, 0.015, fill=DIVIDER_STONE, border=None, rounded=False)
        # Footer
        self.add_rect(0.55, 7.08, 12.23, 0.012, fill=DIVIDER_STONE, border=None, rounded=False)
        self.add_textbox(
            0.55,
            7.14,
            8.5,
            0.26,
            [Para([Run("CarbonLens  ·  Software Engineering Lab Evaluation 2 (UCS503L)", size=8.5, color=TEXT_MUTED)])],
        )
        self.add_textbox(
            10.8,
            7.14,
            1.98,
            0.26,
            [Para([Run(f"Slide {self.slide_num}  /  {self.total_slides}", size=8.5, bold=True, color=TEXT_SLATE)], align="r")],
        )

    def to_xml(self) -> tuple[str, str]:
        slide_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            "<p:cSld>"
            f'<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{BG_IVORY}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
            "<p:spTree>"
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            "<p:grpSpPr><a:xfrm><a:off x=\"0\" y=\"0\"/><a:ext cx=\"0\" cy=\"0\"/>"
            "<a:chOff x=\"0\" y=\"0\"/><a:chExt cx=\"0\" cy=\"0\"/></a:xfrm></p:grpSpPr>"
            f'{"".join(self.shapes)}'
            "</p:spTree></p:cSld>"
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
            "</p:sld>"
        )
        rel_items = [
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        ]
        for rid, rtype, target, mode in self.rels:
            rel_items.append(
                f'<Relationship Id="{rid}" Type="{rtype}" Target="{html.escape(target)}" TargetMode="{mode}"/>'
            )
        rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(rel_items)}'
            "</Relationships>"
        )
        return slide_xml, rels_xml


def build_slide_1() -> SlideBuilder:
    s = SlideBuilder(1)
    s.add_chrome(
        "01  ·  Project Introduction & Live Demonstration",
        "CarbonLens – Tracking the Environmental Impact of AI",
        tag="Green Software  ·  UCS503L",
        tag_fill=SAGE_FILL,
        tag_fg=SAGE_DEEP,
    )

    # Left column: Overview + Problem Statement
    s.add_rect(
        0.55,
        1.22,
        6.10,
        1.68,
        fill=CARD_WHITE,
        border=BORDER_STONE,
        paras=[
            Para([Run("PROJECT OVERVIEW", size=8.5, bold=True, color=SAGE_DEEP)], space_after=4),
            Para(
                [
                    Run(
                        "CarbonLens is a privacy-first Python and Streamlit application that wraps Google Gemini API calls, records observable token and latency metadata, and reports each request's energy, operational CO₂e, and cooling water as bounded low / central / high estimates.",
                        size=10.8,
                        color=TEXT_CHARCOAL,
                    )
                ],
                line_spacing=125,
            ),
        ],
        valign="t",
        pads=(0.18, 0.18, 0.14, 0.12),
    )

    s.add_rect(
        0.55,
        3.08,
        6.10,
        1.68,
        fill=PEACH_FILL,
        border=PEACH_ACCENT,
        border_pt=0.85,
        paras=[
            Para([Run("PROBLEM STATEMENT", size=8.5, bold=True, color=PEACH_DEEP)], space_after=4),
            Para(
                [
                    Run(
                        "Hosted LLM APIs report token counts and billing cost, but hide underlying accelerator hardware, energy draw, carbon intensity, and cooling water. Manual carbon calculators lack token-level awareness, leaving developers without a transparent per-request footprint view.",
                        size=10.6,
                        color=TEXT_CHARCOAL,
                    )
                ],
                line_spacing=125,
            ),
        ],
        valign="t",
        pads=(0.18, 0.18, 0.14, 0.12),
    )

    # Right column: Stack + Repo & Demo links
    s.add_rect(
        6.88,
        1.22,
        5.90,
        1.68,
        fill=CARD_WHITE,
        border=BORDER_STONE,
        paras=[
            Para([Run("TECHNOLOGY STACK", size=8.5, bold=True, color=BLUE_DEEP)], space_after=6),
        ],
        valign="t",
        pads=(0.18, 0.18, 0.14, 0.10),
    )
    stack_items = [
        ("Python 3.11+", BLUE_FILL, BLUE_DEEP),
        ("Streamlit", SAGE_FILL, SAGE_DEEP),
        ("Google Gemini API", LAV_FILL, LAV_DEEP),
        ("SQLite", BLUE_FILL, BLUE_DEEP),
        ("Pandas", SAGE_FILL, SAGE_DEEP),
        ("Plotly", PEACH_FILL, PEACH_DEEP),
    ]
    for idx, (lbl, bg, fg) in enumerate(stack_items):
        col = idx % 3
        row = idx // 3
        s.add_rect(
            7.08 + col * 1.85,
            1.66 + row * 0.54,
            1.73,
            0.40,
            fill=bg,
            border=None,
            rounded=True,
            radius=18000,
            paras=[Para([Run(lbl, size=9.6, bold=True, color=fg, font=FONT_MONO)], align="ctr", space_after=0)],
            pads=(0.04, 0.04, 0.02, 0.02),
        )

    gh_rid = s.add_hyperlink("https://github.com/shash-pixel/CarbonLens")
    s.add_rect(
        6.88,
        3.08,
        5.90,
        1.68,
        fill=BLUE_FILL,
        border=BLUE_ACCENT,
        border_pt=0.85,
        paras=[
            Para([Run("LIVE APPLICATION & ARTIFACT LINKS", size=8.5, bold=True, color=BLUE_DEEP)], space_after=6),
            Para(
                [
                    Run("GitHub Repository:  ", size=10.2, bold=True, color=TEXT_CHARCOAL),
                    Run("github.com/shash-pixel/CarbonLens", size=10.2, bold=True, color=BLUE_DEEP, font=FONT_MONO, link_rid=gh_rid),
                ],
                space_after=6,
            ),
            Para(
                [
                    Run("Demo Video (<= 1 min):  ", size=10.2, bold=True, color=TEXT_CHARCOAL),
                    Run("[Insert 1-minute Demo Video Link]", size=10.0, italic=True, color=PEACH_DEEP, font=FONT_MONO),
                ],
                space_after=6,
            ),
            Para(
                [
                    Run(
                        "Privacy & Methodology: Prompts/responses are never saved to SQLite; estimates use research-proxy ranges alongside Google's 0.24 Wh median benchmark.",
                        size=8.8,
                        color=TEXT_SLATE,
                    )
                ],
                space_after=0,
            ),
        ],
        valign="t",
        pads=(0.18, 0.18, 0.14, 0.10),
    )

    # Bottom architecture workflow strip
    s.add_rect(0.55, 5.02, 12.23, 1.84, fill=CARD_WARM, border=BORDER_STONE, rounded=True, radius=6000)
    s.add_textbox(
        0.75,
        5.12,
        11.8,
        0.26,
        [Para([Run("END-TO-END APPLICATION WORKFLOW (NO PROMPT TEXT PERSISTED)", size=8.5, bold=True, color=TEXT_SLATE)])],
    )

    steps = [
        ("1. User Prompt", "Select model &\nsubmit text", LAV_FILL, LAV_ACCENT, LAV_DEEP),
        ("2. Gemini API", "google-genai SDK\n+ latency timer", BLUE_FILL, BLUE_ACCENT, BLUE_DEEP),
        ("3. AI Response", "Text + usage_\nmetadata tokens", SAGE_FILL, SAGE_ACCENT, SAGE_DEEP),
        ("4. Estimation", "Token-phase Wh,\nCO₂e & water", PEACH_FILL, PEACH_ACCENT, PEACH_DEEP),
        ("5. SQLite Store", "34-col metadata\n(no prompt text)", BLUE_FILL, BLUE_ACCENT, BLUE_DEEP),
        ("6. Dashboard", "KPIs, ranges &\nHistory filters", SAGE_FILL, SAGE_ACCENT, SAGE_DEEP),
    ]
    bw = 1.72
    gap = 0.28
    start_x = 0.78
    for i, (st_title, st_sub, bg, brd, fg) in enumerate(steps):
        bx = start_x + i * (bw + gap)
        s.add_rect(
            bx,
            5.52,
            bw,
            1.12,
            fill=bg,
            border=brd,
            border_pt=1.0,
            rounded=True,
            radius=10000,
            paras=[
                Para([Run(st_title, size=10.0, bold=True, color=fg)], align="ctr", space_after=3),
                Para([Run(st_sub, size=8.6, color=TEXT_CHARCOAL)], align="ctr", space_after=0, line_spacing=112),
            ],
            pads=(0.06, 0.06, 0.06, 0.06),
        )
        if i < len(steps) - 1:
            s.add_arrow(bx + bw + 0.03, 6.08, bx + bw + gap - 0.03, 6.08, color=TEXT_SLATE, pt=1.5)

    return s


def build_slide_2() -> SlideBuilder:
    s = SlideBuilder(2)
    s.add_chrome(
        "02  ·  Project Planning: Cost & Effort Estimation",
        "COCOMO Effort, Schedule & Team Size Estimation",
        tag="Organic Mode  ·  3.431 KLOC",
        tag_fill=LAV_FILL,
        tag_fg=LAV_DEEP,
    )

    # Top strip: Overview + 4 KPI metric cards
    s.add_rect(
        0.55,
        1.18,
        5.35,
        1.32,
        fill=CARD_WHITE,
        border=BORDER_STONE,
        paras=[
            Para([Run("MODEL & DEVELOPMENT MODE JUSTIFICATION", size=8.5, bold=True, color=LAV_DEEP)], space_after=3),
            Para(
                [
                    Run(
                        "Boehm's COCOMO (1981) estimates Effort (PM), Time (months), and Team Size from source lines. CarbonLens is ",
                        size=9.8,
                        color=TEXT_CHARCOAL,
                    ),
                    Run("Organic", size=9.8, bold=True, color=SAGE_DEEP),
                    Run(
                        ": small team, familiar Python/Streamlit stack, flexible requirements, and zero external hardware constraints.",
                        size=9.8,
                        color=TEXT_CHARCOAL,
                    ),
                ],
                line_spacing=120,
            ),
        ],
        valign="t",
        pads=(0.15, 0.15, 0.11, 0.08),
    )

    kpis = [
        ("CODEBASE SIZE", "3.431 KLOC", "3,431 SLOC (excl. tests)", BLUE_FILL, BLUE_ACCENT, BLUE_DEEP),
        ("BASIC EFFORT", "8.76 PM", "D = 5.70 mo  |  P ≈ 1.54", SAGE_FILL, SAGE_ACCENT, SAGE_DEEP),
        ("INTERM. EFFORT", "12.97 PM", "EAF = 1.111  |  P ≈ 1.96", LAV_FILL, LAV_ACCENT, LAV_DEEP),
        ("ACTUAL BUILD", "~1.5 mo", "6 weekly increments (Oct–Dec)", PEACH_FILL, PEACH_ACCENT, PEACH_DEEP),
    ]
    for i, (k_lbl, k_val, k_sub, bg, brd, fg) in enumerate(kpis):
        kx = 6.08 + i * 1.69
        s.add_rect(
            kx,
            1.18,
            1.60,
            1.32,
            fill=bg,
            border=brd,
            border_pt=0.9,
            paras=[
                Para([Run(k_lbl, size=7.8, bold=True, color=fg)], align="ctr", space_after=4),
                Para([Run(k_val, size=16.5, bold=True, color=TEXT_CHARCOAL, font=FONT_HEAD)], align="ctr", space_after=4),
                Para([Run(k_sub, size=7.8, color=TEXT_SLATE)], align="ctr", space_after=0),
            ],
            pads=(0.06, 0.06, 0.08, 0.06),
        )

    # Left card: Basic COCOMO breakdown
    s.add_rect(
        0.55,
        2.68,
        5.98,
        3.40,
        fill=CARD_WHITE,
        border=BORDER_STONE,
        paras=[
            Para([Run("A. BASIC COCOMO (ORGANIC COEFFICIENTS)", size=9.0, bold=True, color=SAGE_DEEP)], space_after=4),
            Para(
                [
                    Run("Constants:  ", size=9.6, bold=True, color=TEXT_SLATE),
                    Run("a = 2.4,  b = 1.05,  c = 2.5,  d = 0.38", size=9.6, color=BLUE_DEEP, font=FONT_MONO),
                ],
                space_after=8,
            ),
        ],
        valign="t",
        pads=(0.18, 0.18, 0.14, 0.10),
    )
    basic_rows = [
        ("Effort (E)", "E = a · (KLOC)^b = 2.4 × (3.431)^1.05", "8.76 person-months"),
        ("Dev. Time (D)", "D = c · (E)^d = 2.5 × (8.76)^0.38", "5.70 months"),
        ("Team Size (P)", "P = E / D = 8.76 / 5.70", "≈ 1.54 persons"),
        ("Productivity", "SLOC / E = 3,431 / 8.76", "≈ 392 LOC / PM"),
    ]
    for r_i, (lbl, formula, res) in enumerate(basic_rows):
        ry = 3.36 + r_i * 0.64
        s.add_rect(0.75, ry, 5.58, 0.54, fill=CARD_WARM, border=DIVIDER_STONE, border_pt=0.6, rounded=True, radius=6000)
        s.add_textbox(0.86, ry + 0.05, 1.35, 0.44, [Para([Run(lbl, size=9.5, bold=True, color=TEXT_CHARCOAL)])], valign="ctr")
        s.add_textbox(2.15, ry + 0.05, 2.55, 0.44, [Para([Run(formula, size=8.8, color=BLUE_DEEP, font=FONT_MONO)])], valign="ctr")
        s.add_textbox(4.70, ry + 0.05, 1.52, 0.44, [Para([Run(res, size=9.5, bold=True, color=SAGE_DEEP)], align="r")], valign="ctr")

    # Right card: Intermediate COCOMO + Cost Drivers table
    s.add_rect(
        6.72,
        2.68,
        6.06,
        3.40,
        fill=CARD_WHITE,
        border=BORDER_STONE,
        paras=[
            Para([Run("B. INTERMEDIATE COCOMO (EAF = 1.111, a = 3.2)", size=9.0, bold=True, color=LAV_DEEP)], space_after=4),
        ],
        valign="t",
        pads=(0.18, 0.18, 0.14, 0.10),
    )

    driver_rows = [
        (
            [
                ( [Para([Run("Driver", size=8.4, bold=True, color=TEXT_SLATE)])], LAV_FILL ),
                ( [Para([Run("Rating", size=8.4, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL ),
                ( [Para([Run("Mult.", size=8.4, bold=True, color=TEXT_SLATE)], align="r")], LAV_FILL ),
                ( [Para([Run("Driver", size=8.4, bold=True, color=TEXT_SLATE)])], LAV_FILL ),
                ( [Para([Run("Rating", size=8.4, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL ),
                ( [Para([Run("Mult.", size=8.4, bold=True, color=TEXT_SLATE)], align="r")], LAV_FILL ),
            ]
        ),
        (
            [
                ( [Para([Run("RELY", size=8.4, bold=True, font=FONT_MONO)])], CARD_WHITE ),
                ( [Para([Run("High", size=8.4)], align="ctr")], CARD_WHITE ),
                ( [Para([Run("1.15", size=8.4, font=FONT_MONO)], align="r")], CARD_WHITE ),
                ( [Para([Run("AEXP", size=8.4, bold=True, font=FONT_MONO)])], CARD_WHITE ),
                ( [Para([Run("Low", size=8.4)], align="ctr")], CARD_WHITE ),
                ( [Para([Run("1.13", size=8.4, font=FONT_MONO)], align="r")], CARD_WHITE ),
            ]
        ),
        (
            [
                ( [Para([Run("CPLX", size=8.4, bold=True, font=FONT_MONO)])], CARD_WARM ),
                ( [Para([Run("High", size=8.4)], align="ctr")], CARD_WARM ),
                ( [Para([Run("1.15", size=8.4, font=FONT_MONO)], align="r")], CARD_WARM ),
                ( [Para([Run("LEXP", size=8.4, bold=True, font=FONT_MONO)])], CARD_WARM ),
                ( [Para([Run("High", size=8.4)], align="ctr")], CARD_WARM ),
                ( [Para([Run("0.95", size=8.4, font=FONT_MONO)], align="r")], CARD_WARM ),
            ]
        ),
        (
            [
                ( [Para([Run("ACAP", size=8.4, bold=True, font=FONT_MONO)])], CARD_WHITE ),
                ( [Para([Run("High", size=8.4)], align="ctr")], CARD_WHITE ),
                ( [Para([Run("0.86", size=8.4, font=FONT_MONO)], align="r")], CARD_WHITE ),
                ( [Para([Run("TOOL", size=8.4, bold=True, font=FONT_MONO)])], CARD_WHITE ),
                ( [Para([Run("High", size=8.4)], align="ctr")], CARD_WHITE ),
                ( [Para([Run("0.91", size=8.4, font=FONT_MONO)], align="r")], CARD_WHITE ),
            ]
        ),
    ]
    s.add_table(
        6.92,
        3.08,
        [0.85, 1.05, 0.85, 0.85, 1.05, 1.00],
        [0.30, 0.28, 0.28, 0.28],
        driver_rows,
    )

    s.add_rect(
        6.92,
        4.34,
        5.66,
        1.56,
        fill=LAV_FILL,
        border=LAV_ACCENT,
        border_pt=0.8,
        paras=[
            Para([Run("EAF = 1.15 × 1.15 × 0.86 × 1.13 × 0.95 × 0.91 × 1.00⁹ = 1.111", size=8.7, bold=True, color=LAV_DEEP, font=FONT_MONO)], space_after=6),
            Para([Run("Effort:  E = 3.2 × (3.431)^1.05 × 1.111 = 12.97 person-months", size=9.6, bold=True, color=TEXT_CHARCOAL, font=FONT_MONO)], space_after=4),
            Para([Run("Time:    D = 2.5 × (12.97)^0.38 = 6.62 months", size=9.6, bold=True, color=TEXT_CHARCOAL, font=FONT_MONO)], space_after=4),
            Para([Run("Staff:   P = 12.97 / 6.62 ≈ 1.96 persons", size=9.6, bold=True, color=TEXT_CHARCOAL, font=FONT_MONO)], space_after=0),
        ],
        valign="ctr",
        pads=(0.14, 0.14, 0.08, 0.08),
    )

    # Bottom synthesis bar
    s.add_rect(
        0.55,
        6.24,
        12.23,
        0.68,
        fill=SAGE_FILL,
        border=SAGE_ACCENT,
        border_pt=0.8,
        paras=[
            Para(
                [
                    Run("Interpretation:  ", size=9.8, bold=True, color=SAGE_DEEP),
                    Run(
                        "Actual implementation took ~1.5 months across 6 weekly increments (23 Oct – 1 Dec 2026). COCOMO overestimates modern Python/Streamlit delivery because its 1980s calibration assumes UI/data libraries are hand-written — serving cleanly as a theoretical upper bound.",
                        size=9.5,
                        color=TEXT_CHARCOAL,
                    ),
                ],
                space_after=0,
            )
        ],
        pads=(0.16, 0.16, 0.06, 0.06),
    )

    return s


def build_slide_3() -> SlideBuilder:
    s = SlideBuilder(3)
    s.add_chrome(
        "03  ·  Project Scheduling: AOA & Critical Path Method",
        "Project Scheduling & Critical Path Analysis",
        tag="Critical Path = 40 Working Days",
        tag_fill=PEACH_FILL,
        tag_fg=PEACH_DEEP,
    )

    # Left spacious canvas: Combined AOA + CPM Network Diagram (100% native editable OOXML!)
    s.add_rect(0.55, 1.16, 7.62, 5.76, fill=CARD_WHITE, border=BORDER_STONE, rounded=True, radius=5000)
    s.add_textbox(
        0.72,
        1.24,
        5.5,
        0.26,
        [Para([Run("AOA + CPM NETWORK DIAGRAM (EVENTS 1–13, DUMMY 1 & 2 = 0d)", size=8.6, bold=True, color=BLUE_DEEP)])],
    )

    # Legend in top-right of diagram canvas
    s.add_rect(5.48, 1.24, 2.52, 0.96, fill=CARD_WARM, border=BORDER_STONE, border_pt=0.6, rounded=True, radius=6000)
    s.add_textbox(
        5.56,
        1.28,
        2.36,
        0.22,
        [Para([Run("Box: [ Float | ES/EF | LS/LF ]", size=7.6, bold=True, color=TEXT_CHARCOAL, font=FONT_MONO)], align="ctr")],
    )
    s.add_arrow(5.62, 1.62, 6.08, 1.62, color=PEACH_DEEP, pt=1.8)
    s.add_textbox(6.14, 1.50, 1.80, 0.22, [Para([Run("Critical path (slack = 0)", size=7.5, bold=True, color=PEACH_DEEP)])])
    s.add_arrow(5.62, 1.84, 6.08, 1.84, color=BLUE_ACCENT, pt=1.3)
    s.add_textbox(6.14, 1.72, 1.80, 0.22, [Para([Run("Non-critical activity", size=7.5, color=TEXT_SLATE)])])
    s.add_arrow(5.62, 2.06, 6.08, 2.06, color=TEXT_MUTED, pt=1.2, dashed=True)
    s.add_textbox(6.14, 1.94, 1.80, 0.22, [Para([Run("Dummy activity (0 d)", size=7.5, italic=True, color=TEXT_MUTED)])])

    # Event positions inside (0.55..8.17, 1.55..6.85) — horizontal left-to-right flow
    # 13 events arranged across 10 clean columns
    ev = {
        1: (0.88, 3.85, True),
        2: (1.58, 3.85, True),
        3: (2.32, 3.85, True),
        4: (2.96, 2.75, False),
        5: (3.44, 3.85, True),
        6: (4.18, 3.85, True),
        7: (4.86, 3.85, True),
        8: (5.54, 3.85, True),
        9: (3.92, 5.95, False),
        10: (6.18, 3.85, True),
        11: (6.78, 3.85, True),
        12: (7.36, 3.85, True),
        13: (7.90, 3.85, True),
    }
    r_ev = 0.27

    # Straight arrows along spine & branches, curved arrows for C, E, Dummy2, K
    # Adjust start/end slightly for node radius
    def spine_arrow(u: int, v: int, crit: bool = True, dummy: bool = False) -> None:
        x1, y1, _ = ev[u]
        x2, y2, _ = ev[v]
        dx, dy = x2 - x1, y2 - y1
        dist = (dx * dx + dy * dy) ** 0.5
        pad = r_ev * 0.54
        sx, sy = x1 + dx / dist * pad, y1 + dy / dist * pad
        ex, ey = x2 - dx / dist * pad, y2 - dy / dist * pad
        s.add_arrow(
            sx,
            sy,
            ex,
            ey,
            color=PEACH_DEEP if crit else (TEXT_MUTED if dummy else BLUE_ACCENT),
            pt=1.8 if crit else 1.25,
            dashed=dummy,
        )

    for u, v, crit, dum in [
        (1, 2, True, False),
        (2, 3, True, False),
        (3, 4, False, False),
        (3, 5, True, False),
        (4, 5, False, True),
        (5, 6, True, False),
        (6, 7, True, False),
        (7, 8, True, False),
        (8, 10, True, False),
        (10, 11, True, False),
        (11, 12, True, False),
        (12, 13, True, False),
    ]:
        spine_arrow(u, v, crit=crit, dummy=dum)

    # Curved non-critical arrows: C (2->6 above 4), K (3->10 below spine), E (3->9), Dummy2 (9->10)
    s.add_quad_curve_arrow(1.66, 3.72, 2.95, 1.18, 4.10, 3.72, color=BLUE_ACCENT, pt=1.25)
    s.add_quad_curve_arrow(2.40, 3.98, 4.65, 6.20, 6.08, 3.98, color=BLUE_ACCENT, pt=1.25)
    s.add_quad_curve_arrow(2.34, 4.00, 2.86, 5.55, 3.78, 5.93, color=BLUE_ACCENT, pt=1.25)
    s.add_quad_curve_arrow(4.06, 5.93, 5.35, 5.50, 6.12, 4.00, color=TEXT_MUTED, pt=1.2, dashed=True)

    # Dummy labels
    s.add_textbox(3.34, 2.76, 0.90, 0.24, [Para([Run("Dummy 1 (0)", size=6.9, italic=True, color=TEXT_MUTED)], align="ctr")])
    s.add_textbox(5.00, 5.58, 0.92, 0.24, [Para([Run("Dummy 2 (0)", size=7.0, italic=True, color=TEXT_MUTED)], align="ctr")])

    # Helper to draw compact CPM mini-box: Title + [Float | ES/EF / LS/LF]
    def cpm_mini(bx: float, by: float, label: str, es: int, ef: int, ls: int, lf: int, fl: int, crit: bool) -> None:
        # Total size ~ 0.96 x 0.56
        hdr_c = PEACH_DEEP if crit else BLUE_DEEP
        bg_c = PEACH_FILL if crit else BLUE_FILL
        brd_c = PEACH_ACCENT if crit else BLUE_ACCENT
        fl_bg = PEACH_DEEP if crit else TEXT_SLATE
        s.add_textbox(bx - 0.04, by, 1.04, 0.20, [Para([Run(label, size=7.2, bold=True, color=hdr_c)], align="ctr")])
        # Float pill on left + 2x2 grid
        s.add_rect(
            bx,
            by + 0.19,
            0.26,
            0.34,
            fill=fl_bg,
            border=None,
            rounded=False,
            paras=[Para([Run(str(fl), size=7.4, bold=True, color=CARD_WHITE, font=FONT_MONO)], align="ctr", space_after=0)],
            pads=(0.01, 0.01, 0.01, 0.01),
        )
        # 2x2 grid box
        gw, gh = 0.34, 0.17
        vals = [(es, ef), (ls, lf)]
        for r_i, row in enumerate(vals):
            for c_i, v in enumerate(row):
                s.add_rect(
                    bx + 0.26 + c_i * gw,
                    by + 0.19 + r_i * gh,
                    gw,
                    gh,
                    fill=bg_c,
                    border=brd_c,
                    border_pt=0.6,
                    rounded=False,
                    paras=[Para([Run(str(v), size=6.9, bold=crit, color=TEXT_CHARCOAL, font=FONT_MONO)], align="ctr", space_after=0)],
                    pads=(0.01, 0.01, 0.01, 0.01),
                )

    # Place all 14 CPM boxes cleanly around the arrows (zero overlap!)
    cpm_mini(0.75, 3.04, "A, 5d", 0, 5, 0, 5, 0, True)
    cpm_mini(1.44, 4.12, "B, 3d", 5, 8, 5, 8, 0, True)
    cpm_mini(2.46, 1.56, "C, 4d (Gemini)", 5, 9, 11, 15, 6, False)
    cpm_mini(1.68, 2.40, "F, 2d", 8, 10, 9, 11, 1, False)
    cpm_mini(2.46, 4.12, "D, 3d", 8, 11, 8, 11, 0, True)
    cpm_mini(3.48, 4.12, "G, 4d", 11, 15, 11, 15, 0, True)
    cpm_mini(4.06, 3.04, "H, 3d", 15, 18, 15, 18, 0, True)
    cpm_mini(4.74, 4.12, "I, 4d", 18, 22, 18, 22, 0, True)
    cpm_mini(5.38, 3.04, "J, 4d", 22, 26, 22, 26, 0, True)
    cpm_mini(3.92, 5.14, "K, 5d (Frontend)", 8, 13, 21, 26, 13, False)
    cpm_mini(1.94, 5.72, "E, 2d (Bench)", 8, 10, 24, 26, 16, False)
    cpm_mini(6.02, 4.12, "L, 6d", 26, 32, 26, 32, 0, True)
    cpm_mini(6.60, 3.04, "M, 5d", 32, 37, 32, 37, 0, True)
    cpm_mini(7.14, 4.12, "N, 3d", 37, 40, 37, 40, 0, True)

    # Draw event circles on top of arrows
    for nid, (ex, ey, crit) in ev.items():
        s.add_oval(
            ex,
            ey,
            r_ev,
            r_ev,
            fill=PEACH_FILL if crit else CARD_WARM,
            border=PEACH_DEEP if crit else BLUE_ACCENT,
            border_pt=1.3 if crit else 1.0,
            paras=[Para([Run(str(nid), size=8.0, bold=True, color=PEACH_DEEP if crit else TEXT_CHARCOAL)], align="ctr", space_after=0)],
        )

    # Bottom note inside diagram canvas
    s.add_rect(
        0.72,
        6.36,
        7.28,
        0.44,
        fill=PEACH_FILL,
        border=PEACH_ACCENT,
        border_pt=0.7,
        paras=[
            Para(
                [
                    Run("Critical Path:  ", size=8.6, bold=True, color=PEACH_DEEP),
                    Run("A → B → D → G → H → I → J → L → M → N  =  40 working days", size=8.6, bold=True, color=TEXT_CHARCOAL, font=FONT_MONO),
                ],
                align="ctr",
                space_after=0,
            )
        ],
        pads=(0.06, 0.06, 0.02, 0.02),
    )

    # Right column: Complete Activity & CPM Schedule Table (all 14 activities A-N)
    s.add_textbox(
        8.36,
        1.16,
        4.42,
        0.24,
        [Para([Run("ACTIVITY SCHEDULE & CPM VALUES (DAYS)", size=8.6, bold=True, color=TEXT_SLATE)])],
    )

    sched_data = [
        ("A", "Req. & research", "5", "–", "0 / 5", "0 / 5", "0", True),
        ("B", "Domain models", "3", "A", "5 / 8", "5 / 8", "0", True),
        ("C", "Gemini client", "4", "A", "5 / 9", "11 / 15", "6", False),
        ("D", "CalibrationMgr", "3", "B", "8 / 11", "8 / 11", "0", True),
        ("E", "BenchmarkMgr", "2", "B", "8 / 10", "24 / 26", "16", False),
        ("F", "Carbon & water calc", "2", "B", "8 / 10", "9 / 11", "1", False),
        ("G", "EnvEstimator", "4", "D, F", "11 / 15", "11 / 15", "0", True),
        ("H", "Usage tracker", "3", "C, G", "15 / 18", "15 / 18", "0", True),
        ("I", "Database + repo", "4", "H", "18 / 22", "18 / 22", "0", True),
        ("J", "Analytics service", "4", "I", "22 / 26", "22 / 26", "0", True),
        ("K", "Frontend comp.", "5", "B", "8 / 13", "21 / 26", "13", False),
        ("L", "Streamlit pages", "6", "E,J,K", "26 / 32", "26 / 32", "0", True),
        ("M", "Testing & refine", "5", "L", "32 / 37", "32 / 37", "0", True),
        ("N", "Docs & report", "3", "M", "37 / 40", "37 / 40", "0", True),
    ]

    tbl_rows = [
        [
            ([Para([Run("ID", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL),
            ([Para([Run("Activity", size=7.8, bold=True, color=TEXT_SLATE)])], LAV_FILL),
            ([Para([Run("d", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL),
            ([Para([Run("Pred", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL),
            ([Para([Run("ES / EF", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL),
            ([Para([Run("LS / LF", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL),
            ([Para([Run("Slk", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL),
        ]
    ]
    for aid, name, days, pred, esef, lslf, slk, crit in sched_data:
        bg = PEACH_FILL if crit else CARD_WHITE
        fg = PEACH_DEEP if crit else TEXT_CHARCOAL
        tbl_rows.append(
            [
                ([Para([Run(aid, size=7.7, bold=True, color=fg, font=FONT_MONO)], align="ctr")], bg),
                ([Para([Run(name, size=7.7, bold=crit, color=TEXT_CHARCOAL)])], bg),
                ([Para([Run(days, size=7.7, color=TEXT_CHARCOAL, font=FONT_MONO)], align="ctr")], bg),
                ([Para([Run(pred, size=7.5, color=TEXT_SLATE, font=FONT_MONO)], align="ctr")], bg),
                ([Para([Run(esef, size=7.5, color=TEXT_CHARCOAL, font=FONT_MONO)], align="ctr")], bg),
                ([Para([Run(lslf, size=7.5, color=TEXT_CHARCOAL, font=FONT_MONO)], align="ctr")], bg),
                ([Para([Run(slk, size=7.7, bold=crit, color=fg, font=FONT_MONO)], align="ctr")], bg),
            ]
        )

    s.add_table(
        8.34,
        1.44,
        [0.34, 1.32, 0.32, 0.56, 0.72, 0.76, 0.40],
        [0.32] + [0.315] * 14,
        tbl_rows,
        pads=(0.03, 0.03, 0.01, 0.01),
    )

    s.add_rect(
        8.34,
        6.28,
        4.42,
        0.64,
        fill=SAGE_FILL,
        border=SAGE_ACCENT,
        border_pt=0.7,
        paras=[
            Para(
                [
                    Run("Non-critical float:  ", size=8.4, bold=True, color=SAGE_DEEP),
                    Run("F = 1d, C = 6d, K = 13d, E = 16d.\nDummies 1 & 2 preserve AOA uniqueness (0d).", size=8.2, color=TEXT_CHARCOAL),
                ],
                space_after=0,
                line_spacing=115,
            )
        ],
        pads=(0.10, 0.10, 0.04, 0.04),
    )

    return s


def build_slide_4() -> SlideBuilder:
    s = SlideBuilder(4)
    s.add_chrome(
        "04  ·  White-Box Testing: CFG & Cyclomatic Complexity",
        "Control Flow Graph & Basis Path Analysis",
        tag="V(G) = 5 Independent Paths",
        tag_fill=BLUE_FILL,
        tag_fg=BLUE_DEEP,
    )

    # Left column: Function + code snippet + Complexity + Basis Paths
    s.add_rect(
        0.55,
        1.16,
        5.55,
        0.66,
        fill=CARD_WHITE,
        border=BORDER_STONE,
        paras=[
            Para(
                [
                    Run("Target: ", size=9.2, bold=True, color=BLUE_DEEP),
                    Run("calculate_operational_carbon()", size=9.5, bold=True, color=TEXT_CHARCOAL, font=FONT_MONO),
                ],
                space_after=2,
            ),
            Para(
                [
                    Run(
                        "estimation/carbon_calculator.py — validates inputs & converts Wh to g CO₂e without double-counting facility PUE.",
                        size=8.6,
                        color=TEXT_SLATE,
                    )
                ],
                space_after=0,
            ),
        ],
        pads=(0.12, 0.12, 0.06, 0.06),
    )

    code_lines = [
        "def calculate_operational_carbon(energy_wh, intensity,",
        "    pue=1.0, intensity_source='...', energy_includes_pue=False):",
        "  if energy_wh < 0:                           # Node 1 (D1)",
        "      raise ValueError('Energy < 0')          # Node 2",
        "  if intensity < 0:                           # Node 3 (D2)",
        "      raise ValueError('Intensity < 0')       # Node 4",
        "  if pue < 1.0:                               # Node 5 (D3)",
        "      raise ValueError('PUE < 1.0')           # Node 6",
        "  eff_pue = 1.0 if energy_includes_pue else pue # 7->8/9",
        "  energy_kwh = energy_wh / 1000.0             # Node 10",
        "  return energy_kwh * eff_pue * intensity     # -> Node 11",
    ]
    s.add_rect(
        0.55,
        1.92,
        5.55,
        2.32,
        fill=CODE_BG,
        border=BLUE_ACCENT,
        border_pt=0.8,
        paras=[Para([Run(ln, size=8.0, color=TEXT_CHARCOAL, font=FONT_MONO)], space_after=1.5, line_spacing=110) for ln in code_lines],
        valign="t",
        pads=(0.12, 0.10, 0.08, 0.08),
    )

    # Cyclomatic Complexity Calculation Card
    s.add_rect(
        0.55,
        4.34,
        5.55,
        1.10,
        fill=LAV_FILL,
        border=LAV_ACCENT,
        border_pt=0.85,
        paras=[
            Para([Run("CYCLOMATIC COMPLEXITY CALCULATION", size=8.4, bold=True, color=LAV_DEEP)], space_after=3),
            Para(
                [
                    Run("V(G) = E − N + 2P  =  14 − 11 + 2(1)  =  5", size=11.0, bold=True, color=TEXT_CHARCOAL, font=FONT_MONO),
                ],
                space_after=3,
            ),
            Para(
                [
                    Run("E = 14 edges  ·  N = 11 nodes  ·  P = 1 component  |  Predicates + 1 = 4 + 1 = 5  |  Regions = 5", size=8.1, color=LAV_DEEP),
                ],
                space_after=0,
            ),
        ],
        pads=(0.14, 0.14, 0.08, 0.06),
    )

    # Basis paths compact table
    path_rows = [
        [
            ([Para([Run("Path", size=8.0, bold=True, color=TEXT_SLATE)], align="ctr")], SAGE_FILL),
            ([Para([Run("Node Sequence", size=8.0, bold=True, color=TEXT_SLATE)])], SAGE_FILL),
            ([Para([Run("Execution Outcome", size=8.0, bold=True, color=TEXT_SLATE)])], SAGE_FILL),
        ],
        [
            ([Para([Run("P1", size=7.9, bold=True, color=PEACH_DEEP, font=FONT_MONO)], align="ctr")], CARD_WHITE),
            ([Para([Run("1-2-11", size=7.9, font=FONT_MONO)])], CARD_WHITE),
            ([Para([Run("energy_wh < 0 -> ValueError", size=7.9)])], CARD_WHITE),
        ],
        [
            ([Para([Run("P2", size=7.9, bold=True, color=PEACH_DEEP, font=FONT_MONO)], align="ctr")], CARD_WARM),
            ([Para([Run("1-3-4-11", size=7.9, font=FONT_MONO)])], CARD_WARM),
            ([Para([Run("intensity < 0 -> ValueError", size=7.9)])], CARD_WARM),
        ],
        [
            ([Para([Run("P3", size=7.9, bold=True, color=PEACH_DEEP, font=FONT_MONO)], align="ctr")], CARD_WHITE),
            ([Para([Run("1-3-5-6-11", size=7.9, font=FONT_MONO)])], CARD_WHITE),
            ([Para([Run("pue < 1.0 -> ValueError", size=7.9)])], CARD_WHITE),
        ],
        [
            ([Para([Run("P4", size=7.9, bold=True, color=SAGE_DEEP, font=FONT_MONO)], align="ctr")], CARD_WARM),
            ([Para([Run("1-3-5-7-8-10-11", size=7.9, font=FONT_MONO)])], CARD_WARM),
            ([Para([Run("includes_pue=True -> 43.6 g", size=7.9)])], CARD_WARM),
        ],
        [
            ([Para([Run("P5", size=7.9, bold=True, color=SAGE_DEEP, font=FONT_MONO)], align="ctr")], CARD_WHITE),
            ([Para([Run("1-3-5-7-9-10-11", size=7.9, font=FONT_MONO)])], CARD_WHITE),
            ([Para([Run("includes_pue=False -> 47.96 g", size=7.9)])], CARD_WHITE),
        ],
    ]
    s.add_table(0.55, 5.54, [0.56, 1.85, 3.14], [0.24] + [0.228] * 5, path_rows, pads=(0.04, 0.04, 0.01, 0.01))

    # Right panel: Native editable Control Flow Graph (CFG)
    s.add_rect(6.30, 1.16, 6.48, 5.76, fill=CARD_WHITE, border=BORDER_STONE, rounded=True, radius=5000)
    s.add_textbox(
        6.48,
        1.24,
        4.2,
        0.24,
        [Para([Run("CONTROL FLOW GRAPH (11 NODES, 14 EDGES)", size=8.6, bold=True, color=BLUE_DEEP)])],
    )

    # Node centers inside right panel (x: 6.4..12.6, y: 1.5..6.8)
    cfg_nodes = {
        1: (8.45, 1.82, "decision"),
        2: (9.65, 2.50, "error"),
        3: (8.00, 2.74, "decision"),
        4: (9.20, 3.42, "error"),
        5: (7.55, 3.66, "decision"),
        6: (8.75, 4.34, "error"),
        7: (7.10, 4.58, "decision"),
        8: (6.68, 5.42, "stmt"),
        9: (7.56, 5.42, "stmt"),
        10: (7.12, 6.08, "stmt"),
        11: (8.45, 6.56, "stmt"),
    }
    ow, oh = 0.50, 0.34

    # Draw arrows first
    def cfg_arrow(u: int, v: int, lbl: str = "", ldx: float = 0.0, ldy: float = 0.0) -> None:
        x1, y1, _ = cfg_nodes[u]
        x2, y2, _ = cfg_nodes[v]
        dx, dy = x2 - x1, y2 - y1
        dist = (dx * dx + dy * dy) ** 0.5
        s.add_arrow(
            x1 + dx / dist * 0.24,
            y1 + dy / dist * 0.20,
            x2 - dx / dist * 0.26,
            y2 - dy / dist * 0.21,
            color=TEXT_CHARCOAL,
            pt=1.2,
        )
        if lbl:
            mx, my = (x1 + x2) / 2 + ldx, (y1 + y2) / 2 + ldy
            s.add_textbox(mx - 0.45, my - 0.12, 0.90, 0.22, [Para([Run(lbl, size=7.6, color=TEXT_SLATE)], align="ctr")])

    cfg_arrow(1, 2, "E < 0", 0.30, -0.10)
    cfg_arrow(1, 3, "no", -0.25, -0.05)
    cfg_arrow(3, 4, "I < 0", 0.30, -0.10)
    cfg_arrow(3, 5, "no", -0.25, -0.05)
    cfg_arrow(5, 6, "PUE < 1", 0.36, -0.10)
    cfg_arrow(5, 7, "no", -0.25, -0.05)
    cfg_arrow(7, 8, "flag=T", -0.34, -0.04)
    cfg_arrow(7, 9, "no", 0.26, -0.04)
    cfg_arrow(8, 10)
    cfg_arrow(9, 10)
    cfg_arrow(10, 11)

    # Curved return-to-exit edges from error nodes 2, 4, 6 -> 11
    s.add_quad_curve_arrow(9.68, 2.68, 9.95, 4.95, 8.68, 6.46, color=TEXT_SLATE, pt=1.15)
    s.add_quad_curve_arrow(9.22, 3.60, 9.42, 5.20, 8.66, 6.44, color=TEXT_SLATE, pt=1.15)
    s.add_quad_curve_arrow(8.76, 4.52, 8.95, 5.60, 8.58, 6.41, color=TEXT_SLATE, pt=1.15)

    # Draw oval nodes on top
    for nid, (nx, ny, kind) in cfg_nodes.items():
        if kind == "decision":
            s.add_oval(nx, ny, ow + 0.10, oh + 0.08, fill=SAGE_FILL, border=TEXT_CHARCOAL, border_pt=1.0)
            s.add_oval(
                nx,
                ny,
                ow,
                oh,
                fill=SAGE_FILL,
                border=TEXT_CHARCOAL,
                border_pt=1.0,
                paras=[Para([Run(str(nid), size=8.8, bold=True, color=SAGE_DEEP)], align="ctr", space_after=0)],
            )
        elif kind == "error":
            s.add_oval(
                nx,
                ny,
                ow,
                oh,
                fill=PEACH_FILL,
                border=PEACH_DEEP,
                border_pt=1.35,
                dash="dot",
                paras=[Para([Run(str(nid), size=8.8, bold=True, color=PEACH_DEEP)], align="ctr", space_after=0)],
            )
        else:
            s.add_oval(
                nx,
                ny,
                ow,
                oh,
                fill=BLUE_FILL,
                border=BLUE_DEEP,
                border_pt=1.1,
                paras=[Para([Run(str(nid), size=8.8, bold=True, color=BLUE_DEEP)], align="ctr", space_after=0)],
            )

    # CFG Key table on right side of CFG panel
    key_rows = [
        [
            ([Para([Run("Node", size=8.0, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL),
            ([Para([Run("Meaning / Symbol", size=8.0, bold=True, color=TEXT_SLATE)])], LAV_FILL),
        ],
        [
            ([Para([Run("1,3,5,7", size=7.8, bold=True, color=SAGE_DEEP, font=FONT_MONO)], align="ctr")], CARD_WHITE),
            ([Para([Run("Decision D1–D4 (double oval)", size=7.8)])], CARD_WHITE),
        ],
        [
            ([Para([Run("2, 4, 6", size=7.8, bold=True, color=PEACH_DEEP, font=FONT_MONO)], align="ctr")], CARD_WARM),
            ([Para([Run("raise ValueError (dotted oval)", size=7.8)])], CARD_WARM),
        ],
        [
            ([Para([Run("8 / 9", size=7.8, bold=True, color=BLUE_DEEP, font=FONT_MONO)], align="ctr")], CARD_WHITE),
            ([Para([Run("eff_pue = 1.0 / = pue", size=7.8)])], CARD_WHITE),
        ],
        [
            ([Para([Run("10", size=7.8, bold=True, color=BLUE_DEEP, font=FONT_MONO)], align="ctr")], CARD_WARM),
            ([Para([Run("energy_kwh & CO₂e return", size=7.8)])], CARD_WARM),
        ],
        [
            ([Para([Run("11", size=7.8, bold=True, color=BLUE_DEEP, font=FONT_MONO)], align="ctr")], CARD_WHITE),
            ([Para([Run("Exit node", size=7.8)])], CARD_WHITE),
        ],
    ]
    s.add_table(10.08, 1.56, [0.76, 1.78], [0.28] + [0.28] * 5, key_rows, pads=(0.04, 0.04, 0.02, 0.02))

    s.add_rect(
        10.08,
        3.42,
        2.54,
        1.10,
        fill=SAGE_FILL,
        border=SAGE_ACCENT,
        border_pt=0.7,
        paras=[
            Para([Run("100% BRANCH COVERAGE", size=7.8, bold=True, color=SAGE_DEEP)], space_after=3),
            Para(
                [
                    Run(
                        "5 basis paths P1–P5 execute every decision outcome and every statement at least once.",
                        size=8.0,
                        color=TEXT_CHARCOAL,
                    )
                ],
                space_after=0,
                line_spacing=115,
            ),
        ],
        pads=(0.09, 0.09, 0.06, 0.06),
    )

    return s


def build_slide_5() -> SlideBuilder:
    s = SlideBuilder(5)
    s.add_chrome(
        "05  ·  Black-Box Testing: BVA & Equivalence Partitioning",
        "Black-Box Testing of calculate_operational_carbon()",
        tag="All Boundaries & Classes Covered",
        tag_fill=SAGE_FILL,
        tag_fg=SAGE_DEEP,
    )

    # Top parameter boundary summary bar
    s.add_rect(
        0.55,
        1.16,
        12.23,
        0.54,
        fill=CARD_WHITE,
        border=BORDER_STONE,
        paras=[
            Para(
                [
                    Run("Inputs & Nominal Baseline:  ", size=9.2, bold=True, color=BLUE_DEEP),
                    Run("energy_wh >= 0 (min 0)   |   ", size=9.0, color=TEXT_CHARCOAL, font=FONT_MONO),
                    Run("intensity >= 0 (min 0)   |   ", size=9.0, color=TEXT_CHARCOAL, font=FONT_MONO),
                    Run("pue >= 1.0 (min 1.0)   |   ", size=9.0, color=TEXT_CHARCOAL, font=FONT_MONO),
                    Run("energy_includes_pue in {False, True}", size=9.0, color=TEXT_CHARCOAL, font=FONT_MONO),
                    Run("   (Nominal: 100 Wh, 436, 1.1)", size=8.8, italic=True, color=TEXT_SLATE),
                ],
                align="ctr",
                space_after=0,
            )
        ],
        pads=(0.10, 0.10, 0.04, 0.04),
    )

    # Left panel: A. Boundary Value Analysis (BVA)
    s.add_rect(0.55, 1.82, 6.00, 4.34, fill=CARD_WHITE, border=BORDER_STONE, rounded=True, radius=5000)
    s.add_textbox(
        0.72,
        1.90,
        5.65,
        0.26,
        [Para([Run("A. BOUNDARY VALUE ANALYSIS (BVA: BELOW / ON / ABOVE)", size=8.8, bold=True, color=BLUE_DEEP)])],
    )

    bva_data = [
        ("B1", "Below energy", "-0.001", "436", "1.1", "False", "ValueError", False),
        ("B2", "On energy", "0", "436", "1.1", "False", "0.0 g", True),
        ("B3", "Above energy", "0.001", "436", "1.1", "False", "0.0004796 g", True),
        ("B4", "Below intensity", "100", "-0.001", "1.1", "False", "ValueError", False),
        ("B5", "On intensity", "100", "0", "1.1", "False", "0.0 g", True),
        ("B6", "Above intensity", "100", "0.001", "1.1", "False", "0.00011 g", True),
        ("B7", "Below PUE", "100", "436", "0.999", "False", "ValueError", False),
        ("B8", "On PUE", "100", "436", "1.0", "False", "43.6 g", True),
        ("B9", "Above PUE", "100", "436", "1.001", "False", "43.6436 g", True),
        ("B12", "Large energy", "1,000,000", "436", "1.1", "False", "479,600 g", True),
    ]
    bva_rows = [
        [
            ([Para([Run("ID", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], BLUE_FILL),
            ([Para([Run("Boundary Case", size=7.8, bold=True, color=TEXT_SLATE)])], BLUE_FILL),
            ([Para([Run("Wh", size=7.8, bold=True, color=TEXT_SLATE)], align="r")], BLUE_FILL),
            ([Para([Run("g/kWh", size=7.8, bold=True, color=TEXT_SLATE)], align="r")], BLUE_FILL),
            ([Para([Run("PUE", size=7.8, bold=True, color=TEXT_SLATE)], align="r")], BLUE_FILL),
            ([Para([Run("Flag", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], BLUE_FILL),
            ([Para([Run("Expected", size=7.8, bold=True, color=TEXT_SLATE)], align="r")], BLUE_FILL),
        ]
    ]
    for tid, case, wh, inten, pue, flg, exp, ok in bva_data:
        bg = CARD_WHITE if ok else PEACH_FILL
        exp_c = SAGE_DEEP if ok else PEACH_DEEP
        bva_rows.append(
            [
                ([Para([Run(tid, size=7.7, bold=True, font=FONT_MONO)], align="ctr")], bg),
                ([Para([Run(case, size=7.7)])], bg),
                ([Para([Run(wh, size=7.6, font=FONT_MONO)], align="r")], bg),
                ([Para([Run(inten, size=7.6, font=FONT_MONO)], align="r")], bg),
                ([Para([Run(pue, size=7.6, font=FONT_MONO)], align="r")], bg),
                ([Para([Run(flg, size=7.5, font=FONT_MONO)], align="ctr")], bg),
                ([Para([Run(exp, size=7.7, bold=True, color=exp_c, font=FONT_MONO)], align="r")], bg),
            ]
        )
    s.add_table(
        0.70,
        2.22,
        [0.42, 1.38, 0.84, 0.68, 0.56, 0.58, 1.24],
        [0.32] + [0.335] * 10,
        bva_rows,
        pads=(0.04, 0.04, 0.01, 0.01),
    )

    # Right panel: B. Equivalence Class Partitioning
    s.add_rect(6.72, 1.82, 6.06, 4.34, fill=CARD_WHITE, border=BORDER_STONE, rounded=True, radius=5000)
    s.add_textbox(
        6.88,
        1.90,
        5.74,
        0.26,
        [Para([Run("B. EQUIVALENCE CLASS PARTITIONING (ALL 8 CLASSES + ERROR)", size=8.8, bold=True, color=LAV_DEEP)])],
    )

    ec_data = [
        ("EC1", "energy < 0", "Invalid", "(-0.001, 436, 1.1, F)", "ValueError", False),
        ("EC2", "energy >= 0", "Valid", "(100, 436, 1.1, F)", "47.96 g", True),
        ("EC3", "intensity < 0", "Invalid", "(100, -0.001, 1.1, F)", "ValueError", False),
        ("EC4", "intensity >= 0", "Valid", "(100, 436, 1.1, F)", "47.96 g", True),
        ("EC5", "pue < 1.0 (flag F)", "Invalid", "(100, 436, 0.999, F)", "ValueError", False),
        ("EC6", "pue < 1.0 (flag T, B11)", "Invalid", "(100, 436, 0.5, T)", "ValueError", False),
        ("EC7", "pue >= 1.0, flag=False", "Valid", "(100, 436, 3.0, F)", "130.8 g", True),
        ("EC8", "pue >= 1.0, flag=True (B13)", "Valid", "(100, 436, 1.1, T)", "43.6 g", True),
    ]
    ec_rows = [
        [
            ([Para([Run("Class", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL),
            ([Para([Run("Input Partition", size=7.8, bold=True, color=TEXT_SLATE)])], LAV_FILL),
            ([Para([Run("Type", size=7.8, bold=True, color=TEXT_SLATE)], align="ctr")], LAV_FILL),
            ([Para([Run("Representative (E, I, PUE, Flag)", size=7.8, bold=True, color=TEXT_SLATE)])], LAV_FILL),
            ([Para([Run("Expected", size=7.8, bold=True, color=TEXT_SLATE)], align="r")], LAV_FILL),
        ]
    ]
    for cid, part, ctype, rep, exp, ok in ec_data:
        is_b13 = "B13" in part
        bg = SAGE_FILL if is_b13 else (CARD_WHITE if ok else PEACH_FILL)
        tc = SAGE_DEEP if ok else PEACH_DEEP
        ec_rows.append(
            [
                ([Para([Run(cid, size=7.7, bold=True, font=FONT_MONO)], align="ctr")], bg),
                ([Para([Run(part, size=7.7, bold=is_b13)])], bg),
                ([Para([Run(ctype, size=7.7, bold=True, color=tc)], align="ctr")], bg),
                ([Para([Run(rep, size=7.5, font=FONT_MONO)])], bg),
                ([Para([Run(exp, size=7.7, bold=True, color=tc, font=FONT_MONO)], align="r")], bg),
            ]
        )

    s.add_table(
        6.88,
        2.22,
        [0.54, 1.66, 0.64, 1.94, 0.96],
        [0.32] + [0.42] * 8,
        ec_rows,
        pads=(0.04, 0.04, 0.01, 0.01),
    )

    # Bottom coverage summary bar
    s.add_rect(
        0.55,
        6.28,
        12.23,
        0.64,
        fill=SAGE_FILL,
        border=SAGE_ACCENT,
        border_pt=0.8,
        paras=[
            Para(
                [
                    Run("Testing Coverage Summary:  ", size=9.6, bold=True, color=SAGE_DEEP),
                    Run(
                        "100% statement & branch coverage of calculate_operational_carbon() across all 5 white-box basis paths, BVA triples (0, 0, 1.0), and all 8 equivalence classes — including B13 (includes_pue=True with valid PUE -> 43.6 g, preventing double-counting).",
                        size=9.2,
                        color=TEXT_CHARCOAL,
                    ),
                ],
                space_after=0,
            )
        ],
        pads=(0.15, 0.15, 0.06, 0.06),
    )

    return s


def write_pptx(slides: list[SlideBuilder], out_path: Path) -> None:
    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.slideMaster+xml"/>',
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.slideLayout+xml"/>',
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
    ]
    for i in range(1, len(slides) + 1):
        content_types.append(
            f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.slide+xml"/>'
        )
    content_types.append("</Types>")

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
        "</Relationships>"
    )

    sld_id_lst = "".join(
        f'<p:sldId id="{256 + i}" r:id="rId{i + 2}"/>' for i in range(len(slides))
    )
    presentation_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f"<p:sldIdLst>{sld_id_lst}</p:sldIdLst>"
        f'<p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}" type="screen16x9"/>'
        '<p:notesSz cx="6858000" cy="9144000"/>'
        "</p:presentation>"
    )

    pres_rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>',
    ]
    for i in range(1, len(slides) + 1):
        pres_rels.append(
            f'<Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>'
        )
    pres_rels.append(
        f'<Relationship Id="rId{len(slides) + 2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>'
    )
    pres_rels.append("</Relationships>")

    theme_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="CarbonLensPastel">'
        "<a:themeElements>"
        '<a:clrScheme name="CarbonLensPastel">'
        f'<a:dk1><a:srgbClr val="{TEXT_CHARCOAL}"/></a:dk1>'
        f'<a:lt1><a:srgbClr val="{BG_IVORY}"/></a:lt1>'
        f'<a:dk2><a:srgbClr val="{BLUE_DEEP}"/></a:dk2>'
        f'<a:lt2><a:srgbClr val="{CARD_WARM}"/></a:lt2>'
        f'<a:accent1><a:srgbClr val="{SAGE_ACCENT}"/></a:accent1>'
        f'<a:accent2><a:srgbClr val="{BLUE_ACCENT}"/></a:accent2>'
        f'<a:accent3><a:srgbClr val="{LAV_ACCENT}"/></a:accent3>'
        f'<a:accent4><a:srgbClr val="{PEACH_ACCENT}"/></a:accent4>'
        f'<a:accent5><a:srgbClr val="{TEXT_SLATE}"/></a:accent5>'
        f'<a:accent6><a:srgbClr val="{SAGE_DEEP}"/></a:accent6>'
        f'<a:hlink><a:srgbClr val="{BLUE_DEEP}"/></a:hlink>'
        f'<a:folHlink><a:srgbClr val="{LAV_DEEP}"/></a:folHlink>'
        "</a:clrScheme>"
        '<a:fontScheme name="CarbonLensFonts">'
        f'<a:majorFont><a:latin typeface="{FONT_HEAD}"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
        f'<a:minorFont><a:latin typeface="{FONT_SANS}"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>'
        "</a:fontScheme>"
        '<a:fmtScheme name="CarbonLensFmt"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
        '<a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        '<a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        '<a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
        '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle>'
        '<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
        '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>'
        "</a:fmtScheme></a:themeElements></a:theme>"
    )

    master_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="FAF8F3"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
        '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        "</p:spTree></p:cSld>"
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
        'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
        "</p:sldMaster>"
    )
    master_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>'
        "</Relationships>"
    )
    layout_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">'
        '<p:cSld name="Blank"><p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        "</p:spTree></p:cSld>"
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
        "</p:sldLayout>"
    )
    layout_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'
        "</Relationships>"
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("ppt/presentation.xml", presentation_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", "".join(pres_rels))
        zf.writestr("ppt/theme/theme1.xml", theme_xml)
        zf.writestr("ppt/slideMasters/slideMaster1.xml", master_xml)
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", master_rels)
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", layout_xml)
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", layout_rels)
        for idx, sb in enumerate(slides, start=1):
            s_xml, r_xml = sb.to_xml()
            zf.writestr(f"ppt/slides/slide{idx}.xml", s_xml)
            zf.writestr(f"ppt/slides/_rels/slide{idx}.xml.rels", r_xml)

    print(f"Wrote presentation: {out_path} ({out_path.stat().st_size:,} bytes)")


def main() -> None:
    slides = [build_slide_1(), build_slide_2(), build_slide_3(), build_slide_4(), build_slide_5()]
    write_pptx(slides, OUT_PPTX)


if __name__ == "__main__":
    main()
