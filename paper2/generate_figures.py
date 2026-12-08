"""Generate 4 publication-grade vector PDF figures directly from Phase II raw JSON archives.

Outputs in `paper2/figures/`:
  - fig1_rewiring_phase_diagram.pdf
  - fig2_corrtunnel_expander_ablation.pdf
  - fig3_qscale_tts_and_cpp_bls.pdf
  - fig4_honest_failure_boundaries.pdf
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from reportlab.lib import colors
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "paper2" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Okabe-Ito / Phys. Rev. colorblind-safe academic palette
C_INK = colors.HexColor("#111827")
C_MUTED = colors.HexColor("#4B5563")
C_GRID = colors.HexColor("#E5E7EB")
C_BG = colors.HexColor("#F9FAFB")
C_BLUE = colors.HexColor("#1D4ED8")     # CorrCore / 4L-RG-v2 primary
C_TEAL = colors.HexColor("#0F766E")     # CorrTunnel / Spark 3090
C_AMBER = colors.HexColor("#D97706")    # 4L-RG-v1 / 20-Core OMP BLS
C_RED = colors.HexColor("#DC2626")      # Pure baseline / Negative / Exp fit
C_PURPLE = colors.HexColor("#6D28D9")   # CorrBridge / AdaRound
C_SLATE = colors.HexColor("#64748B")    # 1-core BLS / RTN


def _panel(c: canvas.Canvas, x: float, y: float, w: float, h: float, lbl: str, title: str) -> None:
    c.saveState()
    c.setFillColor(C_BG)
    c.setStrokeColor(C_GRID)
    c.setLineWidth(0.7)
    c.rect(x, y, w, h, stroke=1, fill=1)
    c.setStrokeColor(C_INK)
    c.setLineWidth(0.9)
    c.line(x, y, x + w, y)
    c.line(x, y, x, y + h)
    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 9.0)
    c.drawString(x, y + h + 8, f"{lbl}  {title}")
    c.restoreState()


def _dot(c: canvas.Canvas, x: float, y: float, col, r: float = 2.6, shape: str = "o") -> None:
    c.saveState()
    c.setFillColor(col)
    c.setStrokeColor(colors.white)
    c.setLineWidth(0.5)
    if shape == "o":
        c.circle(x, y, r, stroke=1, fill=1)
    elif shape == "s":
        c.rect(x - r, y - r, 2 * r, 2 * r, stroke=1, fill=1)
    elif shape == "t":
        p = c.beginPath()
        p.moveTo(x, y + r * 1.2)
        p.lineTo(x - r * 1.1, y - r)
        p.lineTo(x + r * 1.1, y - r)
        p.close()
        c.drawPath(p, stroke=1, fill=1)
    c.restoreState()


def make_fig1() -> None:
    d4090 = json.loads((ROOT / "results" / "Q06-E001-REWIRING-3D-4090.json").read_text(encoding="utf-8"))
    d3090 = json.loads((ROOT / "results" / "Q06-E001-REWIRING-2D-AND-3D32-SPARK3090.json").read_text(encoding="utf-8"))

    W, H = 516, 238
    c = canvas.Canvas(str(FIG_DIR / "fig1_rewiring_phase_diagram.pdf"), pagesize=(W, H))

    # --- Panel (a): 3D 64^3 dSB & 3D 32^3 PT Rewiring Crossover ---
    px, py, pw, ph = 46, 38, 200, 170
    _panel(c, px, py, pw, ph, "(a)", "3D Rewiring Phase Crossover (RTX 4090)")
    p_vals = [0.0, 0.01, 0.03, 0.10, 0.30, 1.0]
    p_pos = [0.0, 0.18, 0.36, 0.57, 0.78, 1.0]
    p_lbls = ["0", "0.01", "0.03", "0.10", "0.30", "1.0"]

    y_min, y_max = -0.08, 0.62
    def map_a(idx: int, val: float) -> tuple[float, float]:
        return px + p_pos[idx] * pw, py + (val - y_min) / (y_max - y_min) * ph

    c.setFont("Helvetica", 7.0)
    for yt in (-0.05, 0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60):
        _, gy = map_a(0, yt)
        c.setStrokeColor(C_RED if abs(yt) < 1e-9 else C_GRID)
        c.setLineWidth(0.85 if abs(yt) < 1e-9 else 0.45)
        if abs(yt) < 1e-9:
            c.setDash(3, 2)
        c.line(px, gy, px + pw, gy)
        c.setDash()
        c.setFillColor(C_MUTED)
        c.drawRightString(px - 4, gy - 2.3, f"{yt:+.2f}%")
    for idx, lbl in enumerate(p_lbls):
        gx, _ = map_a(idx, 0.0)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        c.line(gx, py, gx, py + ph)
        c.setFillColor(C_MUTED)
        c.drawCentredString(gx, py - 11, lbl)

    sw64 = d4090["panels"]["3d64_dsb"]["sweep"]
    sw32pt = d4090["panels"]["3d32_pt"]["sweep"]
    series_a = [
        ("3D 64^3 dSB: 4L-RG-v2", [x["v2_pct_gain"] for x in sw64], C_BLUE, "o", False),
        ("3D 64^3 dSB: 4L-RG-v1", [x["v1_pct_gain"] for x in sw64], C_AMBER, "s", True),
        ("3D 32^3 PT:  4L-RG-v2", [x["v2_pct_gain"] for x in sw32pt], C_TEAL, "t", False),
        ("3D 32^3 PT:  4L-RG-v1", [x["v1_pct_gain"] for x in sw32pt], C_RED, "s", True),
    ]
    for name, ys, col, shp, dashed in series_a:
        pts = [map_a(i, ys[i]) for i in range(6)]
        c.saveState()
        c.setStrokeColor(col)
        c.setLineWidth(1.5 if not dashed else 1.2)
        if dashed:
            c.setDash(3, 2)
        for i in range(5):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        c.restoreState()
        for x0, y0 in pts:
            _dot(c, x0, y0, col, r=2.6, shape=shp)

    # Annotate p*(v1) ~ 0.30
    x_star, y_star = map_a(4, 0.0)
    c.setFillColor(C_RED)
    c.setFont("Helvetica-Bold", 6.8)
    c.drawCentredString(x_star, y_star + 6, "p*(v1) ~ 0.29")

    # Legend (a)
    lx, ly = px + 88, py + ph - 14
    for i, (name, _, col, shp, dashed) in enumerate(series_a):
        yy = ly - i * 11
        c.setStrokeColor(col)
        c.setLineWidth(1.4)
        if dashed:
            c.setDash(2, 1.5)
        c.line(lx, yy + 2.5, lx + 12, yy + 2.5)
        c.setDash()
        _dot(c, lx + 6, yy + 2.5, col, r=2.0, shape=shp)
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.5)
        c.drawString(lx + 15, yy, name)

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 7.8)
    c.drawCentredString(px + pw / 2, py - 24, "Edge Rewiring Fraction  p_rewire  (exact deg & J preserved)")
    c.saveState()
    c.translate(12, py + ph / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Relative Energy Gain vs Pure (%)")
    c.restoreState()

    # --- Panel (b): Cross-GPU Replication & Modularity Decay ---
    px2, py2, pw2, ph2 = 296, 38, 200, 170
    _panel(c, px2, py2, pw2, ph2, "(b)", "Cross-GPU Replication & 2D Modularity Decay")
    y2_min, y2_max = 0.0, 1.45
    def map_b(idx: int, val: float) -> tuple[float, float]:
        return px2 + p_pos[idx] * pw2, py2 + (val - y2_min) / (y2_max - y2_min) * ph2

    c.setFont("Helvetica", 7.0)
    for yt in (0.0, 0.25, 0.50, 0.75, 1.00, 1.25):
        _, gy = map_b(0, yt)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        c.line(px2, gy, px2 + pw2, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px2 - 4, gy - 2.3, f"{yt:.2f}%")
    for idx, lbl in enumerate(p_lbls):
        gx, _ = map_b(idx, 0.0)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        c.line(gx, py2, gx, py2 + ph2)
        c.setFillColor(C_MUTED)
        c.drawCentredString(gx, py2 - 11, lbl)

    sw2d = d3090["panels"]["2d256_pt"]["sweep"]
    sw32_4090 = d4090["panels"]["3d32_dsb"]["sweep"]
    sw32_3090 = d3090["panels"]["3d32_dsb"]["sweep"]
    series_b = [
        ("2D 256^2 PT v2 (Spark 3090)", [x["v2_pct_gain"] for x in sw2d], C_TEAL, "o", False),
        ("2D 256^2 PT v1 (Spark 3090)", [x["v1_pct_gain"] for x in sw2d], C_AMBER, "s", True),
        ("3D 32^3 dSB v2 (RTX 4090)", [x["v2_pct_gain"] for x in sw32_4090], C_BLUE, "o", False),
        ("3D 32^3 dSB v2 (Spark 3090)", [x["v2_pct_gain"] for x in sw32_3090], C_PURPLE, "t", True),
    ]
    for name, ys, col, shp, dashed in series_b:
        pts = [map_b(i, ys[i]) for i in range(6)]
        c.saveState()
        c.setStrokeColor(col)
        c.setLineWidth(1.5 if not dashed else 1.2)
        if dashed:
            c.setDash(3, 2)
        for i in range(5):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        c.restoreState()
        for x0, y0 in pts:
            _dot(c, x0, y0, col, r=2.5, shape=shp)

    lx2, ly2 = px2 + 78, py2 + ph2 - 14
    for i, (name, _, col, shp, dashed) in enumerate(series_b):
        yy = ly2 - i * 11
        c.setStrokeColor(col)
        c.setLineWidth(1.4)
        if dashed:
            c.setDash(2, 1.5)
        c.line(lx2, yy + 2.5, lx2 + 12, yy + 2.5)
        c.setDash()
        _dot(c, lx2 + 6, yy + 2.5, col, r=2.0, shape=shp)
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.4)
        c.drawString(lx2 + 15, yy, name)

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 7.8)
    c.drawCentredString(px2 + pw2 / 2, py2 - 24, "Edge Rewiring Fraction  p_rewire  (Q: 0.87 -> 0.002)")
    c.save()


def make_fig2() -> None:
    d4090 = json.loads((ROOT / "results" / "Q06-E006-CORRTUNNEL-ABLATION-4090.json").read_text(encoding="utf-8"))
    d3090 = json.loads((ROOT / "results" / "Q06-E006-CORRTUNNEL-ABLATION-SPARK3090.json").read_text(encoding="utf-8"))
    d7 = json.loads((ROOT / "results" / "Q06-E007-SAT-XORSAT-QOBLIB-TRANSFER.json").read_text(encoding="utf-8"))

    W, H = 516, 244
    c = canvas.Canvas(str(FIG_DIR / "fig2_corrtunnel_expander_ablation.pdf"), pagesize=(W, H))

    # --- Panel (a): Normalized Gain Multiple over 4L-RG-v2 across ALL 7/7 Panels ---
    px, py, pw, ph = 52, 42, 206, 172
    _panel(c, px, py, pw, ph, "(a)", "CorrCore/Tunnel Gain Multiple over 4L-RG-v2 (7/7)")

    items = [
        ("3d32 p0.3 dSB (4090)", d4090["panels"]["3d32_p030_dsb"]["summary"], "corrcore", "p=.002"),
        ("6reg 16k PT (3090)", d3090["panels"]["6reg_16k_pt"]["summary"], "corrtunnel", "p=.037*"),
        ("3d32 p0.3 PT (3090)", d3090["panels"]["3d32_p030_pt"]["summary"], "corrcore", "p=.037*"),
        ("3d32 p1.0 PT (4090)", d4090["panels"]["3d32_p100_pt"]["summary"], "corrtunnel", "p=.020"),
        ("3reg 16k dSB (4090)", d4090["panels"]["3reg_16k_dsb"]["summary"], "corrcore", "p=.002"),
        ("Isl96 rim3 (3090)", d3090["panels"]["island96_rim3"]["summary"], "corrtunnel", "5/5"),
        ("Isl96 rim1 (3090)", d3090["panels"]["island96_rim1"]["summary"], "corrcore", "5/5"),
    ]
    # Horizontal bar chart of ratio = best_corr / v2 (log-capped at 10x)
    max_x = 11.2
    row_h = ph / len(items)
    # Draw 1.0x reference line
    x_one = px + (1.0 / max_x) * pw
    c.setStrokeColor(C_AMBER)
    c.setLineWidth(1.0)
    c.setDash(3, 2)
    c.line(x_one, py, x_one, py + ph)
    c.setDash()
    c.setFillColor(C_AMBER)
    c.setFont("Helvetica-Bold", 6.5)
    c.drawCentredString(x_one, py - 10, "1.0x (v2)")

    for xt in (2, 4, 6, 8, 10):
        gx = px + (xt / max_x) * pw
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        c.line(gx, py, gx, py + ph)
        c.setFillColor(C_MUTED)
        c.setFont("Helvetica", 6.8)
        c.drawCentredString(gx, py - 10, f"{xt}x")

    for i, (lbl, summ, best_arm, p_tag) in enumerate(items):
        cy = py + ph - (i + 0.5) * row_h
        v2_g = summ["vs_pure"]["v2"]["mean_diff"]
        cc_g = summ["vs_pure"][best_arm]["mean_diff"]
        ratio = cc_g / max(1e-6, v2_g)
        bar_w = min(pw - 24, (ratio / max_x) * pw)
        col = C_BLUE if best_arm == "corrcore" else C_TEAL
        c.setFillColor(col)
        c.rect(px, cy - 5.5, bar_w, 11, stroke=0, fill=1)
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.3)
        c.drawRightString(px - 3, cy - 2.2, lbl)
        c.setFont("Helvetica-Bold", 6.5)
        c.drawString(px + bar_w + 3, cy - 2.2, f"{ratio:.2f}x ({p_tag})")

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 7.6)
    c.drawCentredString(px + pw / 2, py - 24, "Gain Multiple Relative to 4L-RG-v2  (Blue=CorrCore, Teal=CorrTunnel)")

    # --- Panel (b): Combinatorial Transfer & Zero-Field vs Strong-Field Dispatch ---
    px2, py2, pw2, ph2 = 304, 42, 198, 172
    _panel(c, px2, py2, pw2, ph2, "(b)", "Combinatorial Transfer: h=0/Parity vs h!=0 MIS")

    tr_items = [
        ("3SAT n=500", d7["max3sat"]["max3sat_n500_a426"]["summary"]),
        ("3SAT n=2k", d7["max3sat"]["max3sat_n2000_a426"]["summary"]),
        ("3XOR n=1k", d7["max3xorsat"]["max3xorsat_n1000_a918"]["summary"]),
        ("3XOR n=2k", d7["max3xorsat"]["max3xorsat_n2000_a918"]["summary"]),
        ("trinity100", d7["qoblib_mis"]["socfb-trinity100"]["summary"]),
        ("haverford76", d7["qoblib_mis"]["socfb-haverford76"]["summary"]),
        ("sorrell7", d7["qoblib_mis"]["sorrell7"]["summary"]),
        ("R_1000", d7["qoblib_mis"]["R_1000_005_1"]["summary"]),
    ]
    v_min, v_max = -6.0, 5.5
    def map_bx(v: float) -> float:
        return px2 + (v - v_min) / (v_max - v_min) * pw2

    xz = map_bx(0.0)
    c.setStrokeColor(C_INK)
    c.setLineWidth(0.8)
    c.line(xz, py2, xz, py2 + ph2)
    for vt in (-4, -2, 0, 2, 4):
        gx = map_bx(vt)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        if vt != 0:
            c.line(gx, py2, gx, py2 + ph2)
        c.setFillColor(C_MUTED)
        c.setFont("Helvetica", 6.8)
        c.drawCentredString(gx, py2 - 10, f"{vt:+d}")

    rh2 = ph2 / len(tr_items)
    for i, (lbl, s) in enumerate(tr_items):
        cy = py2 + ph2 - (i + 0.5) * rh2
        v2_d = s["vs_pure"]["v2"]["mean_diff"]
        ct_d = s["vs_pure"]["corrtunnel"]["mean_diff"]
        # Top thin bar: v2 (amber); Bottom thin bar: CorrTunnel (teal)
        for dy, val, col in ((2.5, v2_d, C_AMBER), (-4.0, ct_d, C_TEAL)):
            x0 = min(xz, map_bx(val))
            w0 = max(0.8, abs(map_bx(val) - xz))
            c.setFillColor(col)
            c.rect(x0, cy + dy, w0, 5.2, stroke=0, fill=1)
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.4)
        c.drawRightString(px2 - 3, cy - 1.5, lbl)

    # Legend (b)
    c.setFillColor(C_AMBER)
    c.rect(px2 + 6, py2 + ph2 - 12, 8, 5, stroke=0, fill=1)
    c.setFillColor(C_INK)
    c.setFont("Helvetica", 6.4)
    c.drawString(px2 + 16, py2 + ph2 - 11.5, "4L-RG-v2")
    c.setFillColor(C_TEAL)
    c.rect(px2 + 6, py2 + ph2 - 21, 8, 5, stroke=0, fill=1)
    c.setFillColor(C_INK)
    c.drawString(px2 + 16, py2 + ph2 - 20.5, "CorrTunnel (gated)")

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 7.6)
    c.drawCentredString(px2 + pw2 / 2, py2 - 24, "Gain vs Pure AdaptPT (clauses or MIS vertices)")
    c.save()


def make_fig3() -> None:
    d3 = json.loads((ROOT / "results" / "Q06-E003-QSCALE-TTS-AND-CPP.json").read_text(encoding="utf-8"))
    d3b = json.loads((ROOT / "results" / "Q06-E003B-CPP-BLS-GSET-COMPARATOR.json").read_text(encoding="utf-8"))
    p3c = ROOT / "results" / "Q06-E003C-CPP-OMP20-BLS-GSET.json"
    d3c = json.loads(p3c.read_text(encoding="utf-8")) if p3c.exists() else None

    W, H = 516, 238
    c = canvas.Canvas(str(FIG_DIR / "fig3_qscale_tts_and_cpp_bls.pdf"), pagesize=(W, H))

    # --- Panel (a): Fixed-Quality TTS Scaling (2D 256x span + Held-out extrapolation) ---
    px, py, pw, ph = 46, 38, 200, 170
    _panel(c, px, py, pw, ph, "(a)", "Fixed-Quality TTS Scaling (2D 256x Span)")

    s2d = d3["series_2d_dsb"]["sizes"]
    ln_min, ln_max = math.log10(200), math.log10(85000)
    lt_min, lt_max = math.log10(0.03), math.log10(5.5)

    def map_a(nv: float, tv: float) -> tuple[float, float]:
        tx = (math.log10(nv) - ln_min) / (ln_max - ln_min)
        ty = (math.log10(max(0.03, tv)) - lt_min) / (lt_max - lt_min)
        return px + tx * pw, py + ty * ph

    # Shade held-out region (n >= 25,000)
    xh0, _ = map_a(24000, 1.0)
    c.saveState()
    c.setFillColor(colors.HexColor("#EFF6FF"))
    c.rect(xh0, py, px + pw - xh0, ph, stroke=0, fill=1)
    c.setFillColor(C_BLUE)
    c.setFont("Helvetica-Bold", 6.4)
    c.drawCentredString((xh0 + px + pw) / 2, py + ph - 10, "Held-Out")
    c.restoreState()

    c.setFont("Helvetica", 6.8)
    for tv in (0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0):
        _, gy = map_a(1000, tv)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        c.line(px, gy, px + pw, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px - 4, gy - 2.3, f"{tv:g}s")
    for nv, nl in ((256, "256"), (1024, "1k"), (4096, "4k"), (16384, "16k"), (65536, "65k")):
        gx, _ = map_a(nv, 0.1)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        c.line(gx, py, gx, py + ph)
        c.setFillColor(C_MUTED)
        c.drawCentredString(gx, py - 11, nl)

    # Plot Pure dSB & 4L-RG-v2 actuals
    pts_p = [map_a(r["n"], r["pure_mean_tts"]) for r in s2d]
    pts_v = [map_a(r["n"], r["v2_mean_tts"]) for r in s2d]
    for pts, col, shp in ((pts_p, C_RED, "s"), (pts_v, C_BLUE, "o")):
        c.setStrokeColor(col)
        c.setLineWidth(1.5)
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        for x0, y0 in pts:
            _dot(c, x0, y0, col, r=2.5, shape=shp)

    # Plot Exponential fit blowup on held-out for v2 (from JSON)
    exp_fit = d3["series_2d_dsb"]["scaling_fits_v2"]["exponential"]
    pl_fit = d3["series_2d_dsb"]["scaling_fits_v2"]["power_law"]
    ho_ns = [r["n"] for r in s2d if r["is_holdout"]]
    tr_last_n = [r["n"] for r in s2d if not r["is_holdout"]][-1]
    tr_last_v = [r["v2_mean_tts"] for r in s2d if not r["is_holdout"]][-1]
    exp_pts = [map_a(tr_last_n, tr_last_v)] + [map_a(nv, min(5.0, pv)) for nv, pv in zip(ho_ns, exp_fit["holdout_pred_tts"])]
    pl_pts = [map_a(tr_last_n, tr_last_v)] + [map_a(nv, pv) for nv, pv in zip(ho_ns, pl_fit["holdout_pred_tts"])]
    c.saveState()
    c.setStrokeColor(C_AMBER)
    c.setLineWidth(1.1)
    c.setDash(2, 2)
    for i in range(len(exp_pts) - 1):
        c.line(exp_pts[i][0], exp_pts[i][1], exp_pts[i + 1][0], exp_pts[i + 1][1])
    c.setStrokeColor(C_TEAL)
    for i in range(len(pl_pts) - 1):
        c.line(pl_pts[i][0], pl_pts[i][1], pl_pts[i + 1][0], pl_pts[i + 1][1])
    c.restoreState()

    # Legend (a)
    for i, (lbl, col, dash) in enumerate([
        ("Pure dSB (2D)", C_RED, False),
        ("dSB + 4L-RG-v2 (11.6-13.5x HO)", C_BLUE, False),
        ("v2 Exp fit (537% HO MAPE)", C_AMBER, True),
        ("v2 Power-law (35.9% HO MAPE)", C_TEAL, True),
    ]):
        yy = py + ph - 14 - i * 10.5
        c.setStrokeColor(col)
        c.setLineWidth(1.3)
        if dash:
            c.setDash(2, 1.5)
        c.line(px + 6, yy + 2.5, px + 18, yy + 2.5)
        c.setDash()
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.2)
        c.drawString(px + 21, yy, lbl)

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 7.8)
    c.drawCentredString(px + pw / 2, py - 24, "System Size  n  (log scale)")
    c.saveState()
    c.translate(12, py + ph / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Mean Time-to-Solution (s)")
    c.restoreState()

    # --- Panel (b): Stanford G-set External C++17 BLS (1-Core & 20-Core OMP) vs GPU 4L-RG ---
    px2, py2, pw2, ph2 = 296, 38, 200, 170
    _panel(c, px2, py2, pw2, ph2, "(b)", "Stanford G-set: C++17 BLS (1 & 20 Cores) vs 4L-RG")

    # Best 4L-RG values from Paper #1 verified table (G11..G81)
    rg_best = {
        "G11": 564, "G14": 3062, "G22": 13358, "G32": 1410, "G35": 7677, "G48": 6000,
        "G55": 10291, "G62": 4868, "G65": 5560, "G72": 6996, "G77": 9930, "G81": 14038,
    }
    rows_1c = d3b["results"]
    rows_20c = {r["graph"]: r for r in d3c["results"]} if d3c else {}
    gnames = [r["graph"] for r in rows_1c]

    y2_min, y2_max = 97.7, 100.15
    def map_b(idx: int, pct: float) -> tuple[float, float]:
        return px2 + (idx / (len(gnames) - 1)) * pw2, py2 + (pct - y2_min) / (y2_max - y2_min) * ph2

    c.setFont("Helvetica", 6.8)
    for yt in (98.0, 98.5, 99.0, 99.5, 100.0):
        _, gy = map_b(0, yt)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        c.line(px2, gy, px2 + pw2, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px2 - 4, gy - 2.3, f"{yt:.1f}%")
    for idx, gn in enumerate(gnames):
        gx, _ = map_b(idx, 98.0)
        if idx % 2 == 0 or idx == len(gnames) - 1:
            c.setFillColor(C_MUTED)
            c.setFont("Helvetica", 6.0)
            c.drawCentredString(gx, py2 - 10, gn)

    pts_rg = [map_b(i, 100.0 * rg_best[r["graph"]] / r["record"]) for i, r in enumerate(rows_1c)]
    pts_1c = [map_b(i, r["best_pct_record"]) for i, r in enumerate(rows_1c)]
    pts_20 = [map_b(i, rows_20c[r["graph"]]["best_pct_record"]) for i, r in enumerate(rows_1c)] if rows_20c else []

    s_list = [("GPU 4L-RG (RTX 4090)", pts_rg, C_BLUE, "o", False)]
    if pts_20:
        s_list.append(("20-Core OMP C++17 BLS", pts_20, C_AMBER, "t", False))
    s_list.append(("1-Core C++17 BLS", pts_1c, C_SLATE, "s", True))

    for _, pts, col, shp, dash in s_list:
        c.saveState()
        c.setStrokeColor(col)
        c.setLineWidth(1.5 if not dash else 1.1)
        if dash:
            c.setDash(3, 2)
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        c.restoreState()
        for x0, y0 in pts:
            _dot(c, x0, y0, col, r=2.3, shape=shp)

    for i, (lbl, _, col, shp, dash) in enumerate(s_list):
        yy = py2 + 30 - i * 10.5
        c.setStrokeColor(col)
        c.setLineWidth(1.3)
        if dash:
            c.setDash(2, 1.5)
        c.line(px2 + 6, yy + 2.5, px2 + 18, yy + 2.5)
        c.setDash()
        _dot(c, px2 + 12, yy + 2.5, col, r=2.0, shape=shp)
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.4)
        c.drawString(px2 + 21, yy, lbl)

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 7.8)
    c.drawCentredString(px2 + pw2 / 2, py2 - 24, "Stanford G-set Graph  (n = 800 .. 20,000, 3-12 s)")
    c.save()


def make_fig4() -> None:
    d4 = json.loads((ROOT / "results" / "Q06-E004B-QNEURAL-LLM-ROUNDING-CLEAN.json").read_text(encoding="utf-8"))

    W, H = 516, 238
    c = canvas.Canvas(str(FIG_DIR / "fig4_honest_failure_boundaries.pdf"), pagesize=(W, H))

    # --- Panel (a): Q-Neural Clean Negative on Qwen3.5 BF16 Layer 0 ---
    px, py, pw, ph = 48, 38, 198, 170
    _panel(c, px, py, pw, ph, "(a)", "Q-Neural Clean Negative (Qwen3.5 BF16 Layer 0)")

    # Plot Cal RelMSE vs log10(Wall_s) for in_proj_qkv_4bit & mlp_gate_proj_3bit
    case4 = d4["cases"]["in_proj_qkv_4bit"]
    lt_min, lt_max = math.log10(0.00005), math.log10(25.0)
    y_min, y_max = 0.0055, 0.0120

    def map_a(wt: float, mse: float) -> tuple[float, float]:
        tx = (math.log10(max(0.00008, wt)) - lt_min) / (lt_max - lt_min)
        ty = (mse - y_min) / (y_max - y_min)
        return px + tx * pw, py + ty * ph

    c.setFont("Helvetica", 6.8)
    for ym in (0.006, 0.007, 0.008, 0.009, 0.010, 0.011):
        _, gy = map_a(0.01, ym)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        c.line(px, gy, px + pw, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px - 4, gy - 2.3, f"{ym:.3f}")
    for wt, wl in ((0.0001, "0.1ms"), (0.01, "10ms"), (0.1, "0.1s"), (1.0, "1s"), (10.0, "10s")):
        gx, _ = map_a(wt, 0.008)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.45)
        c.line(gx, py, gx, py + ph)
        c.setFillColor(C_MUTED)
        c.drawCentredString(gx, py - 11, wl)

    methods = [
        ("RTN", max(0.0001, case4["rtn"]["wall_s"]), case4["rtn"]["cal_rel_mse"], C_SLATE, "s", 6, 4),
        ("GPTQ", case4["gptq"]["wall_s"], case4["gptq"]["cal_rel_mse"], C_AMBER, "t", -14, 7),
        ("RTN+CD (0.07s)", case4["rtn_plus_cd"]["wall_s"], case4["rtn_plus_cd"]["cal_rel_mse"], C_TEAL, "o", -18, -11),
        ("AdaRound", case4["adaround"]["wall_s"], case4["adaround"]["cal_rel_mse"], C_PURPLE, "s", -14, 7),
        ("AEG-QUBO (0/192!)", case4["aeg_qubo_clean"]["wall_s"], case4["aeg_qubo_clean"]["cal_rel_mse"], C_RED, "o", -62, 8),
    ]
    # Horizontal dashed line showing RTN+CD == AEG-QUBO floor
    _, y_floor = map_a(0.07, case4["rtn_plus_cd"]["cal_rel_mse"])
    c.setStrokeColor(C_RED)
    c.setDash(3, 2)
    c.setLineWidth(0.9)
    c.line(map_a(case4["rtn_plus_cd"]["wall_s"], 0.00653)[0], y_floor, map_a(case4["aeg_qubo_clean"]["wall_s"], 0.00653)[0], y_floor)
    c.setDash()
    c.setFillColor(C_RED)
    c.setFont("Helvetica-Bold", 6.5)
    c.drawCentredString(px + pw * 0.68, y_floor + 4, "163x slower, 0/192 gain")

    for lbl, wt, mse, col, shp, dx, dy in methods:
        x0, y0 = map_a(wt, mse)
        _dot(c, x0, y0, col, r=3.3, shape=shp)
        c.setFillColor(col)
        c.setFont("Helvetica-Bold", 6.6)
        c.drawString(x0 + dx, y0 + dy, lbl)

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 7.8)
    c.drawCentredString(px + pw / 2, py - 24, "Wall-Clock Time (log scale, Spark RTX 3090)")
    c.saveState()
    c.translate(12, py + ph / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "4-bit in_proj_qkv Cal RelMSE")
    c.restoreState()

    # --- Panel (b): Complete Computational Phase Map (4 Verified Regimes) ---
    px2, py2, pw2, ph2 = 296, 38, 200, 170
    _panel(c, px2, py2, pw2, ph2, "(b)", "Empirical Computational Phase Map (Q-Genesis II)")

    # 4 clean quadrant regime boxes
    hw, hh = pw2 / 2, ph2 / 2
    quads = [
        (px2, py2 + hh, colors.HexColor("#DBEAFE"), C_BLUE, "Regime I: Spatial / Modular", "2D, 3D (64^3: 29.3x), Chimera,", "G62-G81, socfb-trinity100", "Winner: 4L-RG-v2"),
        (px2 + hw, py2 + hh, colors.HexColor("#CCFBF1"), C_TEAL, "Regime II: Zero-Field Expander", "Rewired p=0.3..1.0 (9.58x v2),", "3/6-reg expanders, 3XORSAT", "Winner: CorrCore / Tunnel"),
        (px2, py2, colors.HexColor("#FEF3C7"), C_AMBER, "Regime III: Convex / Dense PSD", "LLM PTQ Hessians (0/192),", "unfrustrated quadratic bowls", "Winner: RTN+CD / GPTQ"),
        (px2 + hw, py2, colors.HexColor("#FEE2E2"), C_RED, "Regime IV: Unstructured Random", "Dense SK, C500-9, R_1000,", "large 3SAT n=2k", "Winner: AEG Self-Gate -> Pure"),
    ]
    for qx, qy, bg, fg, t1, l1, l2, win in quads:
        c.saveState()
        c.setFillColor(bg)
        c.setStrokeColor(colors.white)
        c.setLineWidth(1.5)
        c.rect(qx + 1, qy + 1, hw - 2, hh - 2, stroke=1, fill=1)
        c.setFillColor(fg)
        c.setFont("Helvetica-Bold", 6.7)
        c.drawString(qx + 5, qy + hh - 13, t1)
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.0)
        c.drawString(qx + 5, qy + hh - 27, l1)
        c.drawString(qx + 5, qy + hh - 37, l2)
        c.setFillColor(fg)
        c.setFont("Helvetica-Bold", 6.3)
        c.drawString(qx + 5, qy + 9, win)
        c.restoreState()

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 7.6)
    c.drawCentredString(px2 + pw2 / 2, py2 - 14, "Spatial Locality / Modularity (High -> Low)")
    c.saveState()
    c.translate(px2 - 10, py2 + ph2 / 2)
    c.rotate(90)
    c.setFont("Helvetica-Bold", 7.6)
    c.drawCentredString(0, 0, "Frustrated Domain Barriers (Low -> High)")
    c.restoreState()
    c.save()


def main() -> None:
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    print("Generated all 4 Paper #2 vector PDFs in", FIG_DIR)


if __name__ == "__main__":
    main()
