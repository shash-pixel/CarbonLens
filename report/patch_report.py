"""Patch the CarbonLens UCS503L project report PDF with targeted corrections.

Modifies ONLY the explicitly requested sections/diagrams while preserving all
other pages, fonts, styles, layout, and content byte-for-byte via PDF
incremental update:
1. Page 14 (obj 43): Replace Figure 6.3 Sequence Diagram with redrawn UML diagram.
2. Page 20 (obj 66): Update 'AoN and CPM' heading to 'AOA and CPM'.
3. Page 21 (obj 67, 68, 2668): Clarify slack note ('C, E, F and K') and insert
   Figure 7.1a Activity-on-Arrow (AOA) diagram in the lower half of Page 21.
4. Page 22 (obj 70, 72): Replace Figure 7.1 AON diagram with Figure 7.1b
   Critical Path Method (CPM) diagram showing ES, EF, LS, LF, and Float.
5. Page 28 (obj 86): Replace Figure 9.1 Control Flow Graph with redrawn CFG.
6. Page 29 (obj 89): Update Black-box Equivalence Class Testing table with an
   explicit `includes_pue` column and the missing `B13` valid `includes_pue=True`
   test case, keeping Section 9.4 cleanly on Page 29.
"""

from __future__ import annotations

import argparse
import re
import zlib
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
DIAGRAMS_DIR = ROOT / "diagrams"
DEFAULT_BASELINE_PDF = Path(
    r"C:/Users/mahaj/.gemini/antigravity/brain/553bb653-6778-4e4e-b78e-c6fb266ac5bc/.user_uploaded/media_1796195806176_afb9a98f.pdf"
)
DEFAULT_OUTPUT_PDF = ROOT / "CarbonLens_Project_Report.pdf"


def get_latest_obj(pdf_bytes: bytes, obj_id: int) -> bytes:
    """Return the latest body of `<obj_id> 0 obj ... endobj`."""
    pattern = rb"(?:^|\n)" + str(obj_id).encode() + rb"\s+0\s+obj\b(.*?)endobj"
    matches = list(re.finditer(pattern, pdf_bytes, re.S))
    if not matches:
        raise ValueError(f"Object {obj_id} not found in PDF.")
    return matches[-1].group(1)


def decompress_stream(obj_body: bytes) -> str:
    """Decompress a FlateDecode PDF stream into latin1 text."""
    stream_bytes = obj_body.split(b"stream\n", 1)[1].rsplit(b"\nendstream", 1)[0]
    return zlib.decompress(stream_bytes).decode("latin1")


def make_stream_obj(obj_id: int, raw_bytes: bytes, extra_dict: str = "") -> bytes:
    """Serialize a compressed FlateDecode stream object."""
    comp = zlib.compress(raw_bytes, level=9)
    extra = f"\n{extra_dict.strip()}" if extra_dict.strip() else ""
    header = (
        f"{obj_id} 0 obj\n"
        f"<</Length {len(comp)}\n"
        f"/Filter /FlateDecode{extra}>>\n"
        f"stream\n"
    ).encode("latin1")
    return header + comp + b"\nendstream\nendobj\n"


def make_image_obj(obj_id: int, png_path: Path) -> tuple[bytes, int, int]:
    """Convert a PNG to a DeviceRGB FlateDecode PDF Image XObject."""
    with Image.open(png_path) as img:
        rgb = img.convert("RGB")
        w, h = rgb.size
        raw = rgb.tobytes()
    extra = (
        f"/Type /XObject\n"
        f"/Subtype /Image\n"
        f"/Width {w}\n"
        f"/Height {h}\n"
        f"/ColorSpace /DeviceRGB\n"
        f"/BitsPerComponent 8"
    )
    return make_stream_obj(obj_id, raw, extra), w, h


class FontEncoder:
    """Encode Unicode strings using an embedded CIDFont's ToUnicode & /W tables."""

    def __init__(self, pdf_bytes: bytes, font_obj_id: int) -> None:
        fo = get_latest_obj(pdf_bytes, font_obj_id)
        tu_id = int(re.search(rb"/ToUnicode\s+(\d+)\s+0\s+R", fo).group(1))
        df_id = int(re.search(rb"/DescendantFonts\s*\[(\d+)\s+0\s+R\]", fo).group(1))

        # Parse ToUnicode CMap
        utxt = decompress_stream(get_latest_obj(pdf_bytes, tu_id))
        self.char_to_gid: dict[str, int] = {}
        for sec in re.findall(r"beginbfchar(.*?)endbfchar", utxt, re.S):
            for gid_hex, uni_hex in re.findall(r"<([0-9A-Fa-f]+)>\s+<([0-9A-Fa-f]+)>", sec):
                self.char_to_gid[chr(int(uni_hex, 16))] = int(gid_hex, 16)
        for sec in re.findall(r"beginbfrange(.*?)endbfrange", utxt, re.S):
            for s_hex, e_hex, u_hex in re.findall(
                r"<([0-9A-Fa-f]+)>\s+<([0-9A-Fa-f]+)>\s+<([0-9A-Fa-f]+)>", sec
            ):
                s_i, e_i, u_i = int(s_hex, 16), int(e_hex, 16), int(u_hex, 16)
                for k in range(e_i - s_i + 1):
                    self.char_to_gid[chr(u_i + k)] = s_i + k

        # Parse /W array and /DW
        dfo = get_latest_obj(pdf_bytes, df_id).decode("latin1")
        dw_m = re.search(r"/DW\s+([\d.]+)", dfo)
        self.default_w = float(dw_m.group(1)) if dw_m else 500.0
        w_start = dfo.find("/W [")
        if w_start == -1:
            w_start = dfo.find("/W[")
        depth = 0
        w_end = w_start
        for idx in range(dfo.find("[", w_start), len(dfo)):
            if dfo[idx] == "[":
                depth += 1
            elif dfo[idx] == "]":
                depth -= 1
                if depth == 0:
                    w_end = idx
                    break
        w_sec = dfo[dfo.find("[", w_start) + 1 : w_end]
        tokens = re.findall(r"\[[^\]]*\]|\S+", w_sec)
        self.widths: dict[int, float] = {}
        i = 0
        while i < len(tokens):
            c1 = int(tokens[i])
            if tokens[i + 1].startswith("["):
                arr = [float(x) for x in tokens[i + 1][1:-1].split()]
                for k, w in enumerate(arr):
                    self.widths[c1 + k] = w
                i += 2
            else:
                c2 = int(tokens[i + 1])
                w = float(tokens[i + 2])
                for c in range(c1, c2 + 1):
                    self.widths[c] = w
                i += 3

    def text_ops(
        self,
        text: str,
        font_name: str,
        font_size: float,
        x: float,
        y: float,
        space_scale: float = 1.18,
    ) -> str:
        """Emit a BT..ET block positioning every glyph with exact /W advance."""
        lines = [
            "BT",
            f"/{font_name} {font_size:g} Tf",
            f"1 0 0 -1 {x:g} {y:g} Tm",
        ]
        prev_adv: float | None = None
        for ch in text:
            if ch not in self.char_to_gid:
                raise KeyError(f"Character {ch!r} missing from font {font_name}")
            gid = self.char_to_gid[ch]
            w = self.widths.get(gid, self.default_w) * font_size / 1000.0
            if ch == " ":
                w *= space_scale
            if prev_adv is None:
                lines.append(f"<{gid:04X}> Tj")
            else:
                lines.append(f"{prev_adv:.6g} 0 Td <{gid:04X}> Tj")
            prev_adv = w
        lines.append("ET")
        return "\n".join(lines)


def patch_page20(pdf_bytes: bytes, f5: FontEncoder) -> bytes:
    """Update 'b. Project Planning (AoN and CPM)' -> '(AOA and CPM)' on Page 20."""
    txt = decompress_stream(get_latest_obj(pdf_bytes, 66))
    target_tm = "1 0 0 -1 1.5 19499 Tm"
    idx = txt.find(target_tm)
    if idx == -1:
        raise RuntimeError("Could not locate 'b. Project Planning' block on Page 20.")
    bt_start = txt.rfind("BT\n", 0, idx)
    et_end = txt.find("\nET\n", idx) + 3
    new_bt = f5.text_ops("b. Project Planning (AOA and CPM)", "F5", 16, 1.5, 19499)
    patched = txt[:bt_start] + new_bt + txt[et_end:]
    return make_stream_obj(66, patched.encode("latin1"))


def patch_page21(
    pdf_bytes: bytes,
    f6: FontEncoder,
    f30: FontEncoder,
    aoa_obj_id: int,
    aoa_w: int,
    aoa_h: int,
) -> tuple[bytes, bytes]:
    """Fix slack text and add Figure 7.1a AOA diagram to the bottom half of Page 21."""
    # Update Page 21 /Page object to register /X2668 and /F30
    p21_dict = get_latest_obj(pdf_bytes, 67).decode("latin1").strip()
    p21_dict = p21_dict.replace(
        "/ExtGState <</G3 3 0 R>>",
        f"/ExtGState <</G3 3 0 R>>\n/XObject <</X{aoa_obj_id} {aoa_obj_id} 0 R>>",
    )
    p21_dict = p21_dict.replace("/F7 7 0 R>>", "/F7 7 0 R\n/F30 30 0 R>>")
    p21_page_obj = f"67 0 obj\n{p21_dict}\nendobj\n".encode("latin1")

    txt = decompress_stream(get_latest_obj(pdf_bytes, 68))

    # 1) Fix '. C, E and K have slack and can slip without delaying the finish.'
    target_tm = "1 0 0 -1 104.203125 20163 Tm"
    idx = txt.find(target_tm)
    if idx == -1:
        raise RuntimeError("Could not locate slack sentence on Page 21.")
    bt_start = txt.rfind("BT\n", 0, idx)
    et_end = txt.find("\nET\n", idx) + 3
    new_bt = f6.text_ops(
        ". C, E, F and K have slack and can slip without delaying the finish.",
        "F6",
        16,
        104.203125,
        20163,
    )
    txt = txt[:bt_start] + new_bt + txt[et_end:]

    # 2) Insert Figure 7.1a AOA diagram + caption before running header/footer
    header_marker = "q\n0 62.5 2481.25 28.125 re"
    h_idx = txt.find(header_marker)
    if h_idx == -1:
        raise RuntimeError("Could not locate header marker on Page 21.")

    disp_w = 672.0
    disp_h = disp_w * aoa_h / aoa_w  # ~342 CSS px
    img_x = 1.5
    img_y = 20194.0
    cap_y = img_y + disp_h + 24.0

    caption_ops = f30.text_ops(
        "Figure 7.1a: Activity-on-Arrow (AOA) network; critical path in red.",
        "F30",
        16,
        1.5,
        cap_y,
    )
    aoa_block = (
        "q\n"
        "187.5 212.5 2105.4688 3063.6719 re\n"
        "W* n\n"
        "q\n"
        "3.1203704 0 0 3.1203704 187.5 -61071.574 cm\n"
        "/Artifact BMC\n"
        "q\n"
        f"{disp_w:g} 0 0 {-disp_h:g} {img_x:g} {img_y + disp_h:g} cm\n"
        f"/X{aoa_obj_id} Do\n"
        "Q\n"
        ".1216 .1176 .1137 RG .1216 .1176 .1137 rg\n"
        "/G3 gs\n"
        f"{caption_ops}\n"
        "EMC\n"
        "Q\n"
        "Q\n"
    )
    patched = txt[:h_idx] + aoa_block + txt[h_idx:]
    return p21_page_obj, make_stream_obj(68, patched.encode("latin1"))


def patch_page22(pdf_bytes: bytes, f30: FontEncoder, cpm_w: int, cpm_h: int) -> bytes:
    """Update Page 22 CPM image aspect ratio and Figure 7.1b caption."""
    txt = decompress_stream(get_latest_obj(pdf_bytes, 72))

    # Preserve original width 2093.7686 and adjust height to match cpm_w x cpm_h
    orig_w = 2093.7686
    new_h = orig_w * cpm_h / cpm_w
    txt = re.sub(
        r"2093\.7686 0 0 -2583\.6667 193\.74074 2796\.1667 cm",
        f"{orig_w:.4f} 0 0 {-new_h:.4f} 193.74074 {212.5 + new_h:.4f} cm",
        txt,
    )

    target_tm = "1 0 0 -1 1.5 21478 Tm"
    idx = txt.find(target_tm)
    if idx == -1:
        raise RuntimeError("Could not locate Figure 7.1 caption on Page 22.")
    bt_start = txt.rfind("BT\n", 0, idx)
    et_end = txt.find("\nET\n", idx) + 3
    new_bt = f30.text_ops(
        "Figure 7.1b: Critical Path Method (CPM) network; critical path in red.",
        "F30",
        16,
        1.5,
        21478,
    )
    patched = txt[:bt_start] + new_bt + txt[et_end:]
    return make_stream_obj(72, patched.encode("latin1"))


def _shift_y_in_chunk(chunk: str, y_min: float, y_max: float, delta: float) -> str:
    """Shift Tm and re Y-coordinates within [y_min, y_max] by delta."""

    def repl_tm(m: re.Match[str]) -> str:
        x_s, y_s = m.group(1), m.group(2)
        y_val = float(y_s)
        if y_min <= y_val <= y_max:
            return f"1 0 0 -1 {x_s} {y_val + delta:g} Tm"
        return m.group(0)

    def repl_re(m: re.Match[str]) -> str:
        x_s, y_s, w_s, h_s = m.group(1), m.group(2), m.group(3), m.group(4)
        y_val = float(y_s)
        if y_min <= y_val <= y_max:
            return f"{x_s} {y_val + delta:g} {w_s} {h_s} re"
        return m.group(0)

    chunk = re.sub(r"1 0 0 -1 ([\d.-]+) ([\d.-]+) Tm", repl_tm, chunk)
    chunk = re.sub(r"^([\d.-]+) ([\d.-]+) ([\d.-]+) ([\d.-]+) re$", repl_re, chunk, flags=re.M)
    return chunk


def patch_page29(pdf_bytes: bytes, f6: FontEncoder) -> bytes:
    """Update Page 29 Equivalence Class / BVA table with includes_pue column and B13."""
    txt = decompress_stream(get_latest_obj(pdf_bytes, 89))
    lines = txt.splitlines()

    # Locate MCID 8 start (line with 'EMC' right before '/Table <</MCID 8 >>BDC')
    t8_idx = next(i for i, ln in enumerate(lines) if "/Table <</MCID 8 >>BDC" in ln)
    t107_idx = next(i for i, ln in enumerate(lines) if "/Table <</MCID 107 >>BDC" in ln)

    # Lines 0..t8_idx-3 end at 'ET' (line 940), followed by color line (941) and EMC (942)
    pre_table_lines = lines[: t8_idx - 2] + ["EMC", "Q", "Q"]
    # Lines from t107_idx-7 ('q\n187.5 212.5...') onward, dropping the stray EMC at t107_idx-1
    q_start = max(i for i in range(t8_idx, t107_idx) if lines[i] == "q")
    # Walk back one more 'q' for the outer clip q
    outer_q = max(i for i in range(t8_idx, q_start) if lines[i] == "q")
    post_table_lines = lines[outer_q : t107_idx - 1] + lines[t107_idx:]

    pre_str = _shift_y_in_chunk("\n".join(pre_table_lines), 28090.0, 28460.0, 12.0)
    post_str = _shift_y_in_chunk("\n".join(post_table_lines), 28090.0, 28460.0, 12.0)

    # Build clean 8-column B1..B13 table matching exact report styling
    # Columns: ID | Case | energy | intensity | PUE | includes_pue | Expected (g) | Result
    col_x = [2, 42, 234, 296, 360, 406, 498, 588, 646]
    headers = ["ID", "Case", "energy", "intensity", "PUE", "includes_pue", "Expected (g)", "Result"]
    rows = [
        ("B1", "below energy boundary", "-0.001", "436", "1.1", "False", "ValueError", "Pass"),
        ("B2", "on energy boundary", "0", "436", "1.1", "False", "0.0", "Pass"),
        ("B3", "above energy boundary", "0.001", "436", "1.1", "False", "0.0004796", "Pass"),
        ("B4", "below intensity boundary", "100", "-0.001", "1.1", "False", "ValueError", "Pass"),
        ("B5", "on intensity boundary", "100", "0", "1.1", "False", "0.0", "Pass"),
        ("B6", "above intensity boundary", "100", "0.001", "1.1", "False", "0.00011", "Pass"),
        ("B7", "below PUE boundary", "100", "436", "0.999", "False", "ValueError", "Pass"),
        ("B8", "on PUE boundary", "100", "436", "1.0", "False", "43.6", "Pass"),
        ("B9", "above PUE boundary", "100", "436", "1.001", "False", "43.6436", "Pass"),
        ("B10", "high PUE", "100", "436", "3.0", "False", "130.8", "Pass"),
        ("B11", "PUE 0.5 with includes_pue", "100", "436", "0.5", "True", "ValueError", "Pass"),
        ("B12", "large energy", "1,000,000", "436", "1.1", "False", "479,600", "Pass"),
        ("B13", "valid PUE, includes_pue=True", "100", "436", "1.1", "True", "43.6", "Pass"),
    ]

    top_y = 27690.0
    row_h = 27.5
    n_rows = 1 + len(rows)  # 14 rows -> total height 385 -> bottom 28075 (17px above 28092 -> 28109!)
    total_h = n_rows * row_h

    t_ops: list[str] = [
        "q",
        "187.5 212.5 2105.4688 3063.6719 re",
        "W* n",
        "q",
        "3.1203704 0 0 3.1203704 187.5 -85585.203 cm",
        "/Artifact BMC",
        "/G3 gs",
        # Header background fill (#f3f3f3)
        ".9529 .9529 .9529 RG .9529 .9529 .9529 rg",
        f"{col_x[0]} {top_y:g} {col_x[-1] - col_x[0]} {row_h:g} re",
        "f",
        # Grid borders (#e8e5dc)
        ".9098 .898 .8627 RG .9098 .898 .8627 rg",
    ]
    # Horizontal borders
    for r in range(n_rows + 1):
        ry = top_y + r * row_h
        t_ops.append(f"{col_x[0]} {ry:g} {col_x[-1] - col_x[0]} 1 re\nf")
    # Vertical borders
    for cx in col_x:
        t_ops.append(f"{cx} {top_y:g} 1 {total_h + 1:g} re\nf")

    # Header text (#52514e)
    t_ops.append(".3216 .3176 .3059 RG .3216 .3176 .3059 rg")
    hy = top_y + 18.5
    for c_idx, h_txt in enumerate(headers):
        t_ops.append(f6.text_ops(h_txt, "F6", 12.6, col_x[c_idx] + 6.0, hy))

    # Data rows (#1f1e1d)
    t_ops.append(".1216 .1176 .1137 RG .1216 .1176 .1137 rg")
    for r_idx, row in enumerate(rows, start=1):
        ry = top_y + r_idx * row_h + 18.5
        for c_idx, val in enumerate(row):
            t_ops.append(f6.text_ops(val, "F6", 12.6, col_x[c_idx] + 6.0, ry))

    t_ops.extend(["EMC", "Q", "Q"])

    final_stream = pre_str + "\n" + "\n".join(t_ops) + "\n" + post_str
    return make_stream_obj(89, final_stream.encode("latin1"))


def build_patched_pdf(baseline_pdf: Path, output_pdf: Path) -> None:
    """Append updated objects as a PDF 1.7 incremental update."""
    base_bytes = baseline_pdf.read_bytes()
    prev_xref = int(re.search(rb"startxref\s+(\d+)\s+%%EOF\s*$", base_bytes).group(1))
    orig_size = int(re.findall(rb"/Size\s+(\d+)", base_bytes)[-1])

    f5 = FontEncoder(base_bytes, 5)
    f6 = FontEncoder(base_bytes, 6)
    f30 = FontEncoder(base_bytes, 30)

    aoa_obj_id = orig_size  # 2668
    obj43, _, _ = make_image_obj(43, DIAGRAMS_DIR / "fig6_3_sequence.png")
    obj2668, aoa_w, aoa_h = make_image_obj(aoa_obj_id, DIAGRAMS_DIR / "fig7_1a_aoa.png")
    obj70, cpm_w, cpm_h = make_image_obj(70, DIAGRAMS_DIR / "fig7_1b_cpm.png")
    obj86, _, _ = make_image_obj(86, DIAGRAMS_DIR / "fig9_1_cfg.png")

    obj66 = patch_page20(base_bytes, f5)
    obj67, obj68 = patch_page21(base_bytes, f6, f30, aoa_obj_id, aoa_w, aoa_h)
    obj72 = patch_page22(base_bytes, f30, cpm_w, cpm_h)
    obj89 = patch_page29(base_bytes, f6)

    updates: list[tuple[int, bytes]] = [
        (43, obj43),
        (66, obj66),
        (67, obj67),
        (68, obj68),
        (70, obj70),
        (72, obj72),
        (86, obj86),
        (89, obj89),
        (aoa_obj_id, obj2668),
    ]

    out = bytearray(base_bytes)
    if not out.endswith(b"\n"):
        out.extend(b"\n")

    offsets: dict[int, int] = {}
    for oid, obj_bytes in updates:
        offsets[oid] = len(out)
        out.extend(obj_bytes)

    xref_offset = len(out)
    xref_lines = ["xref\n"]
    # Group contiguous object IDs into xref subsections
    sorted_ids = sorted(offsets.keys())
    groups: list[list[int]] = []
    for oid in sorted_ids:
        if not groups or oid != groups[-1][-1] + 1:
            groups.append([oid])
        else:
            groups[-1].append(oid)

    for grp in groups:
        xref_lines.append(f"{grp[0]} {len(grp)}\n")
        for oid in grp:
            xref_lines.append(f"{offsets[oid]:010d} 00000 n \n")

    new_size = max(orig_size, aoa_obj_id + 1)
    trailer = (
        f"trailer\n"
        f"<</Size {new_size}\n"
        f"/Root 2596 0 R\n"
        f"/Info 1 0 R\n"
        f"/Prev {prev_xref}>>\n"
        f"startxref\n"
        f"{xref_offset}\n"
        f"%%EOF\n"
    )
    out.extend("".join(xref_lines).encode("latin1"))
    out.extend(trailer.encode("latin1"))

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    output_pdf.write_bytes(bytes(out))
    print(f"Wrote patched report PDF: {output_pdf} ({len(out):,} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Patch CarbonLens PDF report.")
    parser.add_argument("--input", type=Path, default=DEFAULT_BASELINE_PDF)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PDF)
    args = parser.parse_args()
    build_patched_pdf(args.input, args.output)


if __name__ == "__main__":
    main()
