"""Generate publication-grade diagrams for the CarbonLens UCS503L project report.

Produces:
- report/diagrams/fig6_3_sequence.png : UML Sequence Diagram (UC-1)
- report/diagrams/fig7_1a_aoa.png     : Activity-on-Arrow (AOA) Project Network
- report/diagrams/fig7_1b_cpm.png     : Critical Path Method (CPM) Network
- report/diagrams/fig9_1_cfg.png      : Control Flow Graph (calculate_operational_carbon)
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle

OUT_DIR = Path(__file__).resolve().parent / "diagrams"

# Shared report-consistent palette
INK = "#1f1e1d"
MUTED = "#52514e"
BORDER = "#c9c5bc"
CRIT_RED = "#b5392a"
CRIT_FILL = "#fbe9e7"
SAGE_FILL = "#e6f2ea"
SAGE_BORDER = "#2f6b48"
BLUE_FILL = "#eef3fb"
BLUE_BORDER = "#2c5a8f"
NEUTRAL_FILL = "#f5f4f0"
WARN_RED = "#a83227"
WARN_FILL = "#fdf1ef"
RET_PURPLE = "#59418a"


def _setup_fig(width_px: int, height_px: int, dpi: int = 200) -> tuple[plt.Figure, plt.Axes]:
    fig = plt.figure(figsize=(width_px / dpi, height_px / dpi), dpi=dpi, facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor("white")
    ax.axis("off")
    return fig, ax


def draw_sequence_diagram(out_path: Path) -> None:
    """Draw Figure 6.3 UML Sequence Diagram following the reference UML notation."""
    fig, ax = _setup_fig(1900, 2000, dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 105)

    # Title
    ax.text(
        50,
        101.8,
        "Sequence diagram: one prompt is answered, estimated and stored",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color=INK,
        fontfamily="DejaVu Sans",
    )

    # Participants: (x, label, sublabel, is_actor_or_obj)
    participants = [
        (6.0, "User", ""),
        (18.0, "Streamlit\npage", "app.py"),
        (31.5, ":GeminiClient", ""),
        (44.5, "Gemini API", "external"),
        (57.5, "usage_\ntracker", ""),
        (71.0, ":Environmental\nEstimator", ""),
        (84.0, ":Request\nRepository", ""),
        (94.8, "SQLite", "db"),
    ]

    top_y = 95.2
    box_h = 5.4
    lifeline_bottom = 5.2

    # Draw participant boxes and dashed lifelines
    for px, label, sub in participants:
        bw = 10.4 if len(label) > 10 else 9.0
        if px == 6.0:
            bw = 7.0
        elif px == 94.8:
            bw = 7.4
        rect = FancyBboxPatch(
            (px - bw / 2, top_y - box_h / 2),
            bw,
            box_h,
            boxstyle="round,pad=0.2,rounding_size=0.35",
            facecolor=SAGE_FILL,
            edgecolor=SAGE_BORDER,
            linewidth=1.35,
            zorder=4,
        )
        ax.add_patch(rect)
        text_y = top_y + (0.45 if sub else 0.0)
        ax.text(
            px,
            text_y,
            label,
            ha="center",
            va="center",
            fontsize=8.3,
            fontweight="bold",
            color=INK,
            fontfamily="DejaVu Sans",
            zorder=5,
        )
        if sub:
            ax.text(
                px,
                top_y - 1.75,
                sub,
                ha="center",
                va="center",
                fontsize=6.8,
                color=MUTED,
                fontfamily="DejaVu Sans",
                zorder=5,
            )
        ax.plot(
            [px, px],
            [top_y - box_h / 2 - 0.2, lifeline_bottom],
            linestyle=(0, (5, 4)),
            color="#8a857d",
            linewidth=1.1,
            zorder=1,
        )

    # Activation bars: (x, y_top, y_bottom, width, fill)
    act_w = 1.5
    activations = [
        (6.0, 88.8, 10.5, act_w, "#eef7f1"),     # User session
        (18.0, 88.2, 11.2, act_w, "#eef7f1"),    # Streamlit page (handles entire UC-1)
        (31.5, 82.8, 69.5, act_w, "#eef7f1"),    # :GeminiClient
        (44.5, 78.2, 73.2, act_w, "#eef7f1"),    # Gemini API
        (57.5, 51.2, 31.8, act_w, "#eef7f1"),    # usage_tracker (main success path)
        (71.0, 47.0, 35.8, act_w, "#eef7f1"),    # :EnvironmentalEstimator
        (71.9, 44.0, 39.2, 1.15, "#d8ecdf"),     # nested self-call activation bar
        (84.0, 27.5, 16.0, act_w, "#eef7f1"),    # :RequestRepository
        (94.8, 23.5, 19.2, act_w, "#eef7f1"),    # SQLite
        # Alt block activations
        (57.5, 63.6, 59.8, 1.25, "#fdf1ef"),     # usage_tracker failed record
        (84.0, 59.6, 55.6, 1.25, "#fdf1ef"),     # :RequestRepository failed save
        (94.8, 58.2, 56.0, 1.25, "#fdf1ef"),     # SQLite failed insert
    ]
    for ax_x, yt, yb, w, fill in activations:
        ax.add_patch(
            Rectangle(
                (ax_x - w / 2, yb),
                w,
                yt - yb,
                facecolor=fill,
                edgecolor=SAGE_BORDER if fill != "#fdf1ef" else WARN_RED,
                linewidth=1.15,
                zorder=3,
            )
        )

    def msg(
        x1: float,
        x2: float,
        y: float,
        label: str,
        is_return: bool = False,
        color: str = INK,
        label_dx: float = 0.0,
        label_dy: float = 0.95,
        ha: str = "center",
    ) -> None:
        style = "-|>" if not is_return else "->"
        ls = "solid" if not is_return else (0, (5, 3))
        arrow = FancyArrowPatch(
            (x1, y),
            (x2, y),
            arrowstyle=style,
            mutation_scale=12,
            linestyle=ls,
            linewidth=1.35,
            color=color,
            zorder=6,
        )
        ax.add_patch(arrow)
        lx = (x1 + x2) / 2 + label_dx
        ax.text(
            lx,
            y + label_dy,
            label,
            ha=ha,
            va="bottom",
            fontsize=7.6,
            fontweight="bold" if not is_return else "normal",
            color=color,
            fontfamily="DejaVu Sans",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.92),
            zorder=7,
        )

    # Synchronous calls & returns (Main path + alt fragment)
    msg(6.75, 17.25, 88.0, "1: submit_prompt(prompt, model)", color=BLUE_BORDER)
    msg(18.75, 30.75, 82.5, "2: generate(prompt, model)", color=BLUE_BORDER)
    msg(32.25, 43.75, 78.0, "3: generate_content()", color=BLUE_BORDER)
    msg(43.75, 32.25, 73.5, "4: text + usage_metadata", is_return=True, color=SAGE_BORDER)
    msg(30.75, 18.75, 69.8, "5: ProviderResult, latency_ms", is_return=True, color=SAGE_BORDER)

    # alt combined fragment [API fails: ProviderError]
    alt_x, alt_y, alt_w, alt_h = 3.0, 52.8, 94.8, 15.0
    ax.add_patch(
        Rectangle(
            (alt_x, alt_y),
            alt_w,
            alt_h,
            facecolor="#fff8f7",
            edgecolor=WARN_RED,
            linewidth=1.2,
            linestyle="-",
            zorder=2,
        )
    )
    # UML pentagon tab
    ax.add_patch(
        FancyBboxPatch(
            (alt_x, alt_y + alt_h - 2.3),
            5.0,
            2.3,
            boxstyle="square,pad=0",
            facecolor="#fbe9e7",
            edgecolor=WARN_RED,
            linewidth=1.0,
            zorder=4,
        )
    )
    ax.text(alt_x + 2.5, alt_y + alt_h - 1.15, "alt", ha="center", va="center", fontsize=7.6, fontweight="bold", color=WARN_RED, zorder=5)
    ax.text(
        alt_x + 6.0,
        alt_y + alt_h - 1.15,
        "[API fails: ProviderError raised by :GeminiClient]",
        ha="left",
        va="center",
        fontsize=7.4,
        fontweight="bold",
        color=WARN_RED,
        bbox=dict(boxstyle="round,pad=0.1", facecolor="#fff8f7", edgecolor="none", alpha=0.95),
        zorder=5,
    )
    msg(18.75, 56.9, 63.0, "a1: build_failed_record(error)", color=WARN_RED, label_dx=-5.5, label_dy=0.55)
    msg(56.9, 18.75, 60.4, "a2: failed_record", is_return=True, color=WARN_RED, label_dx=-5.5, label_dy=0.35)
    msg(18.75, 83.4, 58.0, "a3: save(failed_record)", color=WARN_RED, label_dx=-8.0, label_dy=0.4)
    msg(84.65, 94.15, 57.6, "a4: INSERT", color=WARN_RED, label_dy=0.4)
    msg(94.15, 84.65, 56.0, "a5: ok", is_return=True, color=WARN_RED, label_dy=0.3)
    msg(17.25, 6.75, 54.4, "a6: error message", is_return=True, color=WARN_RED, label_dy=0.4)

    # Success path continues
    msg(18.75, 56.75, 50.6, "6: build_success_record(result, latency_ms)", color=BLUE_BORDER)
    msg(58.25, 70.25, 46.5, "7: estimate(model, tokens, latency)", color=BLUE_BORDER)

    # Self-call on :EnvironmentalEstimator (step 8)
    self_arrow = FancyArrowPatch(
        (71.75, 44.0),
        (72.45, 39.4),
        connectionstyle="arc3,rad=-1.15",
        arrowstyle="-|>",
        mutation_scale=11,
        linewidth=1.3,
        color=BLUE_BORDER,
        zorder=6,
    )
    ax.add_patch(self_arrow)
    ax.text(
        75.0,
        41.7,
        "8: pick pathway,\ncompute ranges",
        ha="left",
        va="center",
        fontsize=7.4,
        fontweight="bold",
        color=BLUE_BORDER,
        bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.9),
        zorder=7,
    )

    msg(70.25, 58.25, 36.2, "9: EnvironmentalEstimationResult", is_return=True, color=SAGE_BORDER)
    msg(56.75, 18.75, 32.1, "10: TrackedInference", is_return=True, color=SAGE_BORDER)
    msg(18.75, 83.25, 27.3, "11: save(record)", color=BLUE_BORDER, label_dx=-9.0)
    msg(84.75, 94.05, 23.3, "12: INSERT (no prompt)", color=BLUE_BORDER, label_dx=-0.5)
    msg(94.05, 84.75, 19.4, "13: ok", is_return=True, color=SAGE_BORDER)
    msg(83.25, 18.75, 16.2, "14: saved", is_return=True, color=SAGE_BORDER, label_dx=-9.0)
    msg(17.25, 6.75, 11.4, "15: response + cards", is_return=True, color=SAGE_BORDER)

    # UML Legend box
    leg_x, leg_y, leg_w, leg_h = 62.5, 1.5, 35.2, 7.6
    ax.add_patch(
        FancyBboxPatch(
            (leg_x, leg_y),
            leg_w,
            leg_h,
            boxstyle="round,pad=0.2,rounding_size=0.3",
            facecolor="#faf9f6",
            edgecolor=BORDER,
            linewidth=1.0,
            zorder=4,
        )
    )
    ax.add_patch(
        FancyArrowPatch((leg_x + 1.5, leg_y + 5.7), (leg_x + 6.5, leg_y + 5.7), arrowstyle="-|>", mutation_scale=10, linewidth=1.3, color=BLUE_BORDER, zorder=5)
    )
    ax.text(leg_x + 7.5, leg_y + 5.7, "call / stimulus (solid)", va="center", fontsize=7.2, color=INK, zorder=5)
    ax.add_patch(
        FancyArrowPatch((leg_x + 1.5, leg_y + 3.6), (leg_x + 6.5, leg_y + 3.6), arrowstyle="->", mutation_scale=10, linestyle=(0, (4, 3)), linewidth=1.3, color=SAGE_BORDER, zorder=5)
    )
    ax.text(leg_x + 7.5, leg_y + 3.6, "return message (dashed)", va="center", fontsize=7.2, color=INK, zorder=5)
    ax.add_patch(Rectangle((leg_x + 3.3, leg_y + 0.9), 1.4, 1.8, facecolor="#eef7f1", edgecolor=SAGE_BORDER, linewidth=1.1, zorder=5))
    ax.text(leg_x + 7.5, leg_y + 1.8, "activation bar (active execution)", va="center", fontsize=7.2, color=INK, zorder=5)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def draw_aoa_network(out_path: Path) -> None:
    """Draw Figure 7.1a Activity-on-Arrow (AOA) project network."""
    fig, ax = _setup_fig(2200, 1120, dpi=200)
    ax.set_xlim(0, 110)
    ax.set_ylim(0, 56)

    ax.text(
        55,
        53.2,
        "AOA project network: critical path 1-2-3-5-6-7-8-10-11-12-13 = 40 days (red)",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color=INK,
    )

    # Event coordinates (x, y), critical flag
    events = {
        1: (5.5, 26.0, True),
        2: (15.5, 26.0, True),
        3: (26.5, 26.0, True),
        4: (35.5, 35.5, False),
        5: (41.5, 26.0, True),
        6: (52.5, 26.0, True),
        7: (62.5, 26.0, True),
        8: (72.0, 26.0, True),
        9: (50.0, 7.0, False),
        10: (81.5, 26.0, True),
        11: (90.5, 26.0, True),
        12: (98.5, 26.0, True),
        13: (105.8, 26.0, True),
    }

    r_node = 2.15

    # Activities: (u, v, label, is_crit, is_dummy, rad, lx_off, ly_off)
    edges = [
        (1, 2, "A\nReq. (5)", True, False, 0.0, 0.0, 3.6),
        (2, 3, "B\nModels (3)", True, False, 0.0, 0.0, -3.9),
        (2, 6, "C: Gemini client (4)", False, False, -0.82, -1.5, 16.5),
        (3, 4, "F: Calc (2)", False, False, 0.0, -3.8, 1.8),
        (3, 5, "D: Calib. (3)", True, False, 0.0, 0.0, 2.7),
        (4, 5, "Dummy 1 (0)", False, True, 0.0, 4.4, 1.8),
        (5, 6, "G: Estimator (4)", True, False, 0.0, 0.0, -3.5),
        (6, 7, "H: Tracker (3)", True, False, 0.0, 0.0, 3.3),
        (7, 8, "I: DB/Repo (4)", True, False, 0.0, 0.0, -3.5),
        (8, 10, "J: Analytics (4)", True, False, 0.0, 0.0, 3.3),
        (3, 9, "E: Benchmarks (2)", False, False, 0.16, -2.5, -5.5),
        (9, 10, "Dummy 2 (0)", False, True, 0.18, 4.5, -4.6),
        (3, 10, "K: Frontend components (5)", False, False, 0.25, 2.0, -9.8),
        (10, 11, "L: Pages (6)", True, False, 0.0, 0.0, 3.3),
        (11, 12, "M: Test (5)", True, False, 0.0, 0.0, -3.5),
        (12, 13, "N: Docs (3)", True, False, 0.0, 0.0, 3.3),
    ]

    for u, v, label, is_crit, is_dummy, rad, lx_off, ly_off in edges:
        x1, y1, _ = events[u]
        x2, y2, _ = events[v]
        color = CRIT_RED if is_crit else MUTED
        ls = (0, (4, 3)) if is_dummy else "solid"
        lw = 2.2 if is_crit else 1.55
        arrow = FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>",
            mutation_scale=13,
            linestyle=ls,
            linewidth=lw,
            color=color,
            shrinkA=14,
            shrinkB=14,
            zorder=3,
        )
        ax.add_patch(arrow)

        mx, my = (x1 + x2) / 2 + lx_off, (y1 + y2) / 2 + ly_off
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=7.3,
            fontweight="bold" if is_crit else "normal",
            fontstyle="italic" if is_dummy else "normal",
            color=color,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.88),
            zorder=5,
        )

    # Event circular nodes
    for nid, (nx, ny, is_crit) in events.items():
        ax.add_patch(
            Circle(
                (nx, ny),
                r_node,
                facecolor=CRIT_FILL if is_crit else NEUTRAL_FILL,
                edgecolor=CRIT_RED if is_crit else MUTED,
                linewidth=1.8 if is_crit else 1.4,
                zorder=4,
            )
        )
        ax.text(
            nx,
            ny,
            str(nid),
            ha="center",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color=CRIT_RED if is_crit else INK,
            zorder=6,
        )

    # Legend box (top-right)
    leg_x, leg_y, leg_w, leg_h = 74.5, 40.5, 33.5, 9.6
    ax.add_patch(
        FancyBboxPatch(
            (leg_x, leg_y),
            leg_w,
            leg_h,
            boxstyle="round,pad=0.25,rounding_size=0.4",
            facecolor="#faf9f6",
            edgecolor=BORDER,
            linewidth=1.0,
            zorder=4,
        )
    )
    ax.add_patch(FancyArrowPatch((leg_x + 1.5, leg_y + 7.5), (leg_x + 6.5, leg_y + 7.5), arrowstyle="-|>", mutation_scale=10, linewidth=2.0, color=CRIT_RED, zorder=5))
    ax.text(leg_x + 7.6, leg_y + 7.5, "Critical activity (slack = 0)", va="center", fontsize=7.3, color=CRIT_RED, fontweight="bold", zorder=5)
    ax.add_patch(FancyArrowPatch((leg_x + 1.5, leg_y + 5.0), (leg_x + 6.5, leg_y + 5.0), arrowstyle="-|>", mutation_scale=10, linewidth=1.5, color=MUTED, zorder=5))
    ax.text(leg_x + 7.6, leg_y + 5.0, "Non-critical activity", va="center", fontsize=7.3, color=INK, zorder=5)
    ax.add_patch(FancyArrowPatch((leg_x + 1.5, leg_y + 2.5), (leg_x + 6.5, leg_y + 2.5), arrowstyle="-|>", mutation_scale=10, linestyle=(0, (4, 3)), linewidth=1.5, color=MUTED, zorder=5))
    ax.text(leg_x + 7.6, leg_y + 2.5, "Dummy activity (0 d, dependency)", va="center", fontsize=7.3, color=INK, zorder=5)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def draw_cpm_network(out_path: Path) -> None:
    """Draw Figure 7.1b Critical Path Method (CPM) network following the CPM Example style."""
    fig, ax = _setup_fig(2200, 2650, dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 120)

    ax.text(
        50,
        117.0,
        "CPM network: ES, EF, LS, LF & Float (total duration = 40 working days)",
        ha="center",
        va="center",
        fontsize=12.8,
        fontweight="bold",
        color=INK,
    )

    # Legend ("How to read an activity box" matching reference)
    lx, ly = 64.0, 103.0
    ax.add_patch(
        FancyBboxPatch(
            (lx, ly),
            33.0,
            11.0,
            boxstyle="round,pad=0.25,rounding_size=0.4",
            facecolor="#faf9f6",
            edgecolor=BORDER,
            linewidth=1.1,
            zorder=4,
        )
    )
    ax.text(lx + 16.5, ly + 9.4, "How to read a CPM box", ha="center", va="center", fontsize=8.0, fontweight="bold", color=INK, zorder=5)
    ax.text(lx + 19.5, ly + 6.8, "ID, duration (days)", ha="center", va="center", fontsize=7.3, fontweight="bold", color=CRIT_RED, zorder=5)
    # Mini 2x2 + float sample
    ax.add_patch(Rectangle((lx + 4.0, ly + 1.8), 4.6, 3.2, facecolor=CRIT_FILL, edgecolor=CRIT_RED, linewidth=1.0, zorder=5))
    ax.text(lx + 6.3, ly + 3.4, "Float", ha="center", va="center", fontsize=7.0, fontweight="bold", color=CRIT_RED, zorder=6)
    for r_i, (t1, t2) in enumerate([("ES", "EF"), ("LS", "LF")]):
        ry = ly + 3.4 if r_i == 0 else ly + 1.2
        for c_i, txt in enumerate((t1, t2)):
            rx = lx + 9.4 + c_i * 6.5
            ax.add_patch(Rectangle((rx, ry), 6.5, 2.2, facecolor="white", edgecolor=INK, linewidth=0.9, zorder=5))
            ax.text(rx + 3.25, ry + 1.1, txt, ha="center", va="center", fontsize=6.8, fontweight="bold", color=INK, zorder=6)
    ax.text(lx + 24.5, ly + 3.4, "0 = Critical", ha="left", va="center", fontsize=6.8, color=CRIT_RED, fontweight="bold", zorder=5)
    ax.text(lx + 24.5, ly + 1.6, ">0 = Slack", ha="left", va="center", fontsize=6.8, color=MUTED, zorder=5)

    # Event nodes (1..13) laid out cleanly top-to-bottom along x=43.0 spine
    events = {
        1: (43.0, 111.5, True),
        2: (43.0, 100.5, True),
        3: (43.0, 89.5, True),
        4: (71.5, 84.0, False),
        5: (43.0, 75.0, True),
        6: (43.0, 64.5, True),
        7: (43.0, 54.0, True),
        8: (43.0, 43.5, True),
        9: (12.0, 56.0, False),
        10: (43.0, 32.5, True),
        11: (43.0, 22.0, True),
        12: (43.0, 11.8, True),
        13: (43.0, 2.8, True),
    }

    def draw_cpm_box(
        cx: float,
        cy: float,
        title: str,
        es: int,
        ef: int,
        ls: int,
        lf: int,
        fl: int,
        is_crit: bool,
        anchor_xy: tuple[float, float] | None = None,
    ) -> None:
        # 2x2 grid + Float box on left
        cw, ch = 4.4, 2.25
        fw = 3.3
        fl_bg = CRIT_FILL if is_crit else "#2b2a28"
        fl_fg = CRIT_RED if is_crit else "white"
        fl_ec = CRIT_RED if is_crit else "#2b2a28"

        if anchor_xy is not None:
            ax.plot([anchor_xy[0], cx], [anchor_xy[1], cy], color=CRIT_RED if is_crit else MUTED, linestyle=":", linewidth=0.95, zorder=1)

        # Header text above box
        ax.text(
            cx + 0.5,
            cy + ch + 1.2,
            title,
            ha="center",
            va="center",
            fontsize=7.4,
            fontweight="bold",
            color=CRIT_RED if is_crit else INK,
            bbox=dict(boxstyle="round,pad=0.1", facecolor="white", edgecolor="none", alpha=0.92),
            zorder=7,
        )
        # Float box attached left
        ax.add_patch(
            Rectangle(
                (cx - cw - fw, cy - ch * 0.55),
                fw,
                ch * 1.1,
                facecolor=fl_bg,
                edgecolor=fl_ec,
                linewidth=1.2,
                zorder=6,
            )
        )
        ax.text(cx - cw - fw / 2, cy, str(fl), ha="center", va="center", fontsize=7.8, fontweight="bold", color=fl_fg, zorder=7)

        # 2x2 ES|EF / LS|LF grid
        vals = [(es, ef), (ls, lf)]
        for r_i, row in enumerate(vals):
            ry = cy if r_i == 0 else cy - ch
            for c_i, val in enumerate(row):
                rx = cx - cw + c_i * cw
                ax.add_patch(
                    Rectangle(
                        (rx, ry),
                        cw,
                        ch,
                        facecolor="#fff6f5" if is_crit else "#f6f5f2",
                        edgecolor=CRIT_RED if is_crit else "#4a4845",
                        linewidth=1.0,
                        zorder=6,
                    )
                )
                ax.text(rx + cw / 2, ry + ch / 2, str(val), ha="center", va="center", fontsize=7.4, fontweight="bold" if is_crit else "normal", color=INK, zorder=7)

    # Arrows: (u, v, rad, is_crit, is_dummy, box_spec)
    # box_spec = (bx, by, title, es, ef, ls, lf, fl, anchor_xy)
    arrows = [
        (1, 2, 0.0, True, False, (56.0, 106.0, "A, 5 (Requirements)", 0, 5, 0, 5, 0, (43.0, 106.0))),
        (2, 3, 0.0, True, False, (29.0, 95.0, "B, 3 (Domain models)", 5, 8, 5, 8, 0, (43.0, 95.0))),
        (2, 6, -2.75, False, False, (91.0, 80.5, "C, 4 (Gemini client)", 5, 9, 11, 15, 6, (88.5, 81.5))),
        (3, 5, 0.0, True, False, (55.0, 82.0, "D, 3 (CalibrationMgr)", 8, 11, 8, 11, 0, (43.0, 82.0))),
        (3, 4, 0.0, False, False, (62.5, 90.2, "F, 2 (Calculators)", 8, 10, 9, 11, 1, (57.2, 86.8))),
        (4, 5, -0.30, False, True, None),
        (5, 6, 0.0, True, False, (55.5, 69.5, "G, 4 (EnvEstimator)", 11, 15, 11, 15, 0, (43.0, 70.0))),
        (6, 7, 0.0, True, False, (55.5, 59.2, "H, 3 (Usage tracker)", 15, 18, 15, 18, 0, (43.0, 59.2))),
        (7, 8, 0.0, True, False, (55.5, 48.8, "I, 4 (Database/Repo)", 18, 22, 18, 22, 0, (43.0, 48.8))),
        (8, 10, 0.0, True, False, (55.5, 38.0, "J, 4 (Analytics svc)", 22, 26, 22, 26, 0, (43.0, 38.0))),
        (3, 9, 0.25, False, False, (13.0, 74.5, "E, 2 (BenchmarkMgr)", 8, 10, 24, 26, 16, (21.5, 74.5))),
        (9, 10, 0.16, False, True, None),
        (3, 10, 0.15, False, False, (26.5, 59.0, "K, 5 (Frontend comp.)", 8, 13, 21, 26, 13, (35.5, 59.0))),
        (10, 11, 0.0, True, False, (56.5, 27.2, "L, 6 (Streamlit pages)", 26, 32, 26, 32, 0, (43.0, 27.2))),
        (11, 12, 0.0, True, False, (56.5, 16.8, "M, 5 (Testing/refine)", 32, 37, 32, 37, 0, (43.0, 16.8))),
        (12, 13, 0.0, True, False, (56.5, 7.2, "N, 3 (Docs & report)", 37, 40, 37, 40, 0, (43.0, 7.2))),
    ]

    for u, v, rad, is_crit, is_dummy, box_spec in arrows:
        x1, y1, _ = events[u]
        x2, y2, _ = events[v]
        color = CRIT_RED if is_crit else MUTED
        arrow = FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>",
            mutation_scale=13,
            linestyle=(0, (5, 3)) if is_dummy else "solid",
            linewidth=2.2 if is_crit else 1.5,
            color=color,
            shrinkA=13,
            shrinkB=13,
            zorder=2,
        )
        ax.add_patch(arrow)
        if is_dummy:
            dname = "Dummy 1, 0" if u == 4 else "Dummy 2, 0"
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            off = (4.5, -3.3) if u == 4 else (-3.0, -3.8)
            ax.text(
                mx + off[0],
                my + off[1],
                dname,
                ha="center",
                va="center",
                fontsize=7.3,
                fontstyle="italic",
                color=MUTED,
                bbox=dict(boxstyle="round,pad=0.1", facecolor="white", edgecolor="none", alpha=0.85),
                zorder=6,
            )
        if box_spec is not None:
            bx, by, title, es, ef, ls, lf, fl, anchor_xy = box_spec
            draw_cpm_box(bx, by, title, es, ef, ls, lf, fl, is_crit, anchor_xy=anchor_xy)

    # Event nodes
    for nid, (nx, ny, is_crit) in events.items():
        ax.add_patch(
            Circle(
                (nx, ny),
                1.85,
                facecolor=CRIT_FILL if is_crit else NEUTRAL_FILL,
                edgecolor=CRIT_RED if is_crit else MUTED,
                linewidth=1.8 if is_crit else 1.4,
                zorder=8,
            )
        )
        ax.text(nx, ny, str(nid), ha="center", va="center", fontsize=8.4, fontweight="bold", color=CRIT_RED if is_crit else INK, zorder=9)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def draw_control_flow_graph(out_path: Path) -> None:
    """Draw Figure 9.1 Control Flow Graph matching the reference CFG notation."""
    fig, ax = _setup_fig(2006, 2012, dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)

    ax.text(
        50,
        96.5,
        "Control flow graph of calculate_operational_carbon()",
        ha="center",
        va="center",
        fontsize=12.8,
        fontweight="bold",
        color=INK,
    )

    # Node positions (x, y, kind):
    # kind: 'decision' (double oval), 'error' (dotted oval), 'stmt' (single oval)
    nodes = {
        1: (36.0, 88.0, "decision"),
        2: (55.0, 77.0, "error"),
        3: (29.0, 73.0, "decision"),
        4: (47.0, 62.0, "error"),
        5: (22.0, 58.0, "decision"),
        6: (39.0, 47.0, "error"),
        7: (16.0, 43.0, "decision"),
        8: (8.5, 29.5, "stmt"),
        9: (23.5, 29.5, "stmt"),
        10: (16.0, 17.5, "stmt"),
        11: (35.5, 5.5, "stmt"),
    }

    ow, oh = 7.4, 5.1

    # Edges: (u, v, label, rad, lx_off, ly_off)
    edges = [
        (1, 2, "energy < 0", 0.0, 4.8, 1.4),
        (1, 3, "no", 0.0, -2.5, 0.8),
        (3, 4, "intensity < 0", 0.0, 5.2, 1.4),
        (3, 5, "no", 0.0, -2.5, 0.8),
        (5, 6, "PUE < 1", 0.0, 4.2, 1.4),
        (5, 7, "no", 0.0, -2.5, 0.8),
        (7, 8, "includes_pue", 0.0, -5.2, 1.0),
        (7, 9, "no", 0.0, 3.0, 1.0),
        (8, 10, "", 0.0, 0.0, 0.0),
        (9, 10, "", 0.0, 0.0, 0.0),
        (10, 11, "", 0.0, 0.0, 0.0),
        (2, 11, "", -0.22, 0.0, 0.0),
        (4, 11, "", -0.15, 0.0, 0.0),
        (6, 11, "", -0.08, 0.0, 0.0),
    ]

    for u, v, label, rad, lx_off, ly_off in edges:
        x1, y1, kind1 = nodes[u]
        x2, y2, kind2 = nodes[v]
        arrow = FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>",
            mutation_scale=13,
            linewidth=1.55,
            color=INK,
            shrinkA=21 if kind1 == "decision" else 17,
            shrinkB=21 if kind2 == "decision" else 17,
            zorder=2,
        )
        ax.add_patch(arrow)
        if label:
            mx, my = (x1 + x2) / 2 + lx_off, (y1 + y2) / 2 + ly_off
            ax.text(
                mx,
                my,
                label,
                ha="center",
                va="center",
                fontsize=8.2,
                color=INK,
                bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.85),
                zorder=5,
            )

    # Draw oval nodes matching reference style
    for nid, (nx, ny, kind) in nodes.items():
        if kind == "decision":
            ax.add_patch(Ellipse((nx, ny), ow + 1.5, oh + 1.2, facecolor=SAGE_FILL, edgecolor=INK, linewidth=1.35, zorder=3))
            ax.add_patch(Ellipse((nx, ny), ow, oh, facecolor=SAGE_FILL, edgecolor=INK, linewidth=1.35, zorder=4))
        elif kind == "error":
            ax.add_patch(Ellipse((nx, ny), ow, oh, facecolor=WARN_FILL, edgecolor=WARN_RED, linestyle=(0, (2, 2)), linewidth=1.6, zorder=4))
        else:
            ax.add_patch(Ellipse((nx, ny), ow, oh, facecolor=BLUE_FILL, edgecolor=INK, linewidth=1.35, zorder=4))
        ax.text(nx, ny, str(nid), ha="center", va="center", fontsize=9.8, fontweight="bold", color=INK, zorder=6)

    # Key table (top-right matching original report style)
    kx, ky, kw, kh = 59.0, 62.5, 38.5, 29.0
    ax.add_patch(Rectangle((kx, ky), kw, kh, facecolor="white", edgecolor=BORDER, linewidth=1.1, zorder=4))
    ax.add_patch(Rectangle((kx, ky + kh - 4.4), kw, 4.4, facecolor="#f3f3f3", edgecolor=BORDER, linewidth=1.0, zorder=5))
    ax.text(kx + kw / 2, ky + kh - 2.2, "Key", ha="center", va="center", fontsize=8.8, fontweight="bold", color=INK, zorder=6)

    rows = [
        ("1, 3, 5, 7", "decision nodes D1–D4 (double oval)", "decision"),
        ("2, 4, 6", "raise ValueError (dotted oval)", "error"),
        ("8 / 9", "effective_pue = 1.0 / = pue", "stmt"),
        ("10", "compute energy_kwh & CO2e", "stmt"),
        ("11", "exit node", "stmt"),
    ]
    row_h = 4.1
    for i, (c1, c2, rkind) in enumerate(rows):
        ry = ky + kh - 4.4 - (i + 1) * row_h
        ax.add_patch(Rectangle((kx, ry), 11.2, row_h, facecolor="white", edgecolor=BORDER, linewidth=0.8, zorder=5))
        ax.add_patch(Rectangle((kx + 11.2, ry), kw - 11.2, row_h, facecolor="white", edgecolor=BORDER, linewidth=0.8, zorder=5))
        col_c = SAGE_BORDER if rkind == "decision" else (WARN_RED if rkind == "error" else BLUE_BORDER)
        ax.text(kx + 5.6, ry + row_h / 2, c1, ha="center", va="center", fontsize=7.8, fontweight="bold", color=col_c, zorder=6)
        ax.text(kx + 12.2, ry + row_h / 2, c2, ha="left", va="center", fontsize=7.6, color=INK, zorder=6)

    # Summary row
    sry = ky
    ax.add_patch(Rectangle((kx, sry), kw, kh - 4.4 - len(rows) * row_h, facecolor="#faf9f6", edgecolor=BORDER, linewidth=0.8, zorder=5))
    ax.text(kx + kw / 2, sry + (kh - 4.4 - len(rows) * row_h) / 2, "N = 11,  E = 14,  V(G) = 14 - 11 + 2 = 5", ha="center", va="center", fontsize=7.9, fontweight="bold", color=INK, zorder=6)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def main() -> None:
    draw_sequence_diagram(OUT_DIR / "fig6_3_sequence.png")
    draw_aoa_network(OUT_DIR / "fig7_1a_aoa.png")
    draw_cpm_network(OUT_DIR / "fig7_1b_cpm.png")
    draw_control_flow_graph(OUT_DIR / "fig9_1_cfg.png")
    print(f"Generated all 4 diagrams in {OUT_DIR}")


if __name__ == "__main__":
    main()
