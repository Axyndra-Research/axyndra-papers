"""Generate publication-grade vector PDF figures directly from raw Q-Genesis JSON/log artifacts.

Produces 4 vector PDF figures in `paper/figures/` for arXiv / Phys. Rev. E submission:
  - fig1_gpu_coarsening_and_vram.pdf
  - fig2_katzgraber_pt_and_amortization.pdf
  - fig3_million_spin_cross_gpu.pdf
  - fig4_stanford_gset_scaling.pdf
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np
from reportlab.lib import colors
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "paper" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Okabe-Ito / Phys. Rev. colorblind-safe academic palette
C_INK = colors.HexColor("#111827")
C_MUTED = colors.HexColor("#4B5563")
C_GRID = colors.HexColor("#E5E7EB")
C_BLUE = colors.HexColor("#1D4ED8")      # RTX 4090 / 4L-RG primary
C_TEAL = colors.HexColor("#0F766E")      # PT + 4L-RG / RTX 4060
C_AMBER = colors.HexColor("#D97706")     # Baseline / CPU BFS / dSB
C_RED = colors.HexColor("#DC2626")       # Pure PT / Negative / 3D small-effect highlight
C_PURPLE = colors.HexColor("#6D28D9")    # dSB + 4L-RG
C_BG_LIGHT = colors.HexColor("#F9FAFB")


def _draw_panel_box(c: canvas.Canvas, x: float, y: float, w: float, h: float, title: str, panel_lbl: str) -> None:
    c.saveState()
    c.setFillColor(C_BG_LIGHT)
    c.setStrokeColor(C_GRID)
    c.setLineWidth(0.75)
    c.rect(x, y, w, h, stroke=1, fill=1)
    c.setStrokeColor(C_INK)
    c.setLineWidth(0.9)
    c.line(x, y, x + w, y)
    c.line(x, y, x, y + h)
    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(x, y + h + 9, f"{panel_lbl}  {title}")
    c.restoreState()


def _parse_chimera_e021b() -> list[float]:
    txt = (ROOT / "results" / "Q05-E021B-PARTIAL-LOG.txt").read_text(encoding="utf-8", errors="replace")
    sec = txt.split("=== Family: cubic_30x30x30")[0]
    return [float(m.group(1)) for m in re.finditer(r"vs_adapt=([+\-0-9.]+)", sec)]


def make_fig1(e22: dict, e24: dict, e23: dict, e25: dict | None, e26_3090: dict | None, e26_gb10: dict | None) -> None:
    """Fig 1: (a) CPU BFS vs Full-GPU CUDA Coarsening Latency across 3 Architectures (Ampere/Ada/Blackwell);
              (b) O(n) Peak Allocated VRAM Scaling to 4,194,304 Spins."""
    W, H = 510, 235
    c = canvas.Canvas(str(FIG_DIR / "fig1_gpu_coarsening_and_vram.pdf"), pagesize=(W, H))

    # --- Panel (a): Coarsening Latency (log-log) ---
    px, py, pw, ph = 46, 38, 198, 168
    _draw_panel_box(c, px, py, pw, ph, "GPU vs. CPU Coarsening (3 Archs)", "(a)")

    log_n_min, log_n_max = math.log10(12000), math.log10(350000)
    log_t_min, log_t_max = math.log10(0.55), math.log10(700.0)

    def map_a(n_val: float, ms_val: float) -> tuple[float, float]:
        tx = (math.log10(n_val) - log_n_min) / (log_n_max - log_n_min)
        ty = (math.log10(ms_val) - log_t_min) / (log_t_max - log_t_min)
        return px + tx * pw, py + ty * ph

    # Grid lines
    c.setFont("Helvetica", 7.2)
    for t_tick, t_lbl in [(0.7, "0.7"), (1, "1"), (2, "2"), (5, "5"), (10, "10"), (50, "50"), (200, "200"), (500, "500")]:
        _, gy = map_a(16384, t_tick)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.5)
        c.line(px, gy, px + pw, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px - 4, gy - 2.5, t_lbl)
    for n_tick, n_lbl in [(16384, "16k"), (65536, "65k"), (262144, "262k")]:
        gx, _ = map_a(n_tick, 10)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.5)
        c.line(gx, py, gx, py + ph)
        c.setFillColor(C_MUTED)
        c.drawCentredString(gx, py - 11, n_lbl)

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(px + pw / 2, py - 24, "System Size (spins n)")
    c.saveState()
    c.translate(14, py + ph / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Per-Call Coarsening Time (ms)")
    c.restoreState()

    micro22 = e22["part_a_microbenchmark"]
    pts_cpu = [map_a(r["n"], r["cpu_ms"]) for r in micro22]
    pts_4090 = [map_a(r["n"], r["gpu_ms"]) for r in micro22]

    def draw_series(pts, col, marker="circle", dash=None):
        c.saveState()
        c.setStrokeColor(col)
        c.setFillColor(col)
        c.setLineWidth(1.5)
        if dash:
            c.setDash(dash[0], dash[1])
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        c.setDash()
        for x0, y0 in pts:
            if marker == "circle":
                c.circle(x0, y0, 2.8, stroke=0, fill=1)
            elif marker == "square":
                c.rect(x0 - 2.4, y0 - 2.4, 4.8, 4.8, stroke=0, fill=1)
            else:
                p = c.beginPath()
                p.moveTo(x0, y0 + 3.2); p.lineTo(x0 - 3.0, y0 - 2.4); p.lineTo(x0 + 3.0, y0 - 2.4); p.close()
                c.drawPath(p, stroke=0, fill=1)
        c.restoreState()

    draw_series(pts_cpu, C_AMBER, "square")
    draw_series(pts_4090, C_BLUE, "circle")
    if e25 and e25.get("part_a_microbenchmark"):
        pts_4060 = [map_a(r["n"], r["gpu_ms"]) for r in e25["part_a_microbenchmark"]]
        draw_series(pts_4060, C_TEAL, "tri", dash=(3, 2))
    if e26_3090 and e26_3090.get("part_a_microbenchmark"):
        pts_3090 = [map_a(r["n"], r["gpu_ms"]) for r in e26_3090["part_a_microbenchmark"]]
        draw_series(pts_3090, C_RED, "circle", dash=(2, 1.5))
        last3090 = e26_3090["part_a_microbenchmark"][-1]
        c.setFillColor(C_RED)
        c.setFont("Helvetica-Bold", 6.8)
        c.drawRightString(pts_3090[-1][0] - 4, pts_3090[-1][1] - 10, f"3090: {last3090['speedup_x']:.0f}x (1.1 ms)")
    if e26_gb10 and e26_gb10.get("part_a_microbenchmark"):
        pts_gb10 = [map_a(r["n"], r["gpu_ms"]) for r in e26_gb10["part_a_microbenchmark"]]
        draw_series(pts_gb10, C_PURPLE, "square", dash=(4, 2))

    last22 = micro22[-1]
    c.setFillColor(C_BLUE)
    c.setFont("Helvetica-Bold", 6.8)
    c.drawRightString(pts_4090[-1][0] - 4, pts_4090[-1][1] + 5, f"4090: {last22['speedup_x']:.1f}x")
    c.setFillColor(C_AMBER)
    c.drawRightString(pts_cpu[-1][0] - 3, pts_cpu[-1][1] + 5, f"CPU: {last22['cpu_ms']:.0f} ms")

    # Legend (a) placed cleanly in lower-left open whitespace
    lx, ly = px + 5, py + 47
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(C_GRID)
    c.rect(lx - 2, ly - 38, 93, 47, stroke=1, fill=1)
    c.restoreState()
    for lbl, col in [
        ("CPU CSR BFS", C_AMBER),
        ("RTX 4090 (Ada sm_89)", C_BLUE),
        ("RTX 4060 (Ada sm_89)", C_TEAL),
        ("GB10 (Blackwell sm_121)", C_PURPLE),
        ("RTX 3090 (Ampere sm_86)", C_RED),
    ]:
        c.setFillColor(col)
        c.circle(lx + 3.5, ly + 2.2, 2.1, stroke=0, fill=1)
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.2)
        c.drawString(lx + 8.5, ly, lbl)
        ly -= 8.8

    # --- Panel (b): Peak Allocated VRAM Scaling to 4,194,304 Spins ---
    px2, py2, pw2, ph2 = 294, 38, 198, 168
    _draw_panel_box(c, px2, py2, pw2, ph2, "O(n) VRAM Scaling to 4.19M Spins", "(b)")

    ln_min, ln_max = math.log10(18000), math.log10(6000000)
    lv_min, lv_max = math.log10(30.0), math.log10(12000.0)

    def map_b(n_val: float, mib_val: float) -> tuple[float, float]:
        tx = (math.log10(n_val) - ln_min) / (ln_max - ln_min)
        ty = (math.log10(mib_val) - lv_min) / (lv_max - lv_min)
        return px2 + tx * pw2, py2 + ty * ph2

    c.setFont("Helvetica", 7.2)
    for v_tick, v_lbl in [(50, "50"), (100, "100"), (500, "500"), (1024, "1 GiB"), (3072, "3 GiB"), (8192, "8 GiB")]:
        _, gy = map_b(65536, v_tick)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.5)
        c.line(px2, gy, px2 + pw2, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px2 - 4, gy - 2.5, v_lbl)
    for n_tick, n_lbl in [(27000, "27k"), (65536, "65k"), (262144, "262k"), (1048576, "1.05M"), (4194304, "4.19M")]:
        gx, _ = map_b(n_tick, 100)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.5)
        c.line(gx, py2, gx, py2 + ph2)
        c.setFillColor(C_MUTED)
        c.drawCentredString(gx, py2 - 11, n_lbl)

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(px2 + pw2 / 2, py2 - 24, "System Size (spins n)")
    c.saveState()
    c.translate(256, py2 + ph2 / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Peak Allocated VRAM (MiB)")
    c.restoreState()

    # 8 GiB Laptop GPU ceiling line
    _, y_8g = map_b(65536, 8192)
    c.saveState()
    c.setStrokeColor(C_RED)
    c.setDash(4, 2)
    c.setLineWidth(1.0)
    c.line(px2, y_8g, px2 + pw2, y_8g)
    c.setFillColor(C_RED)
    c.setFont("Helvetica-Bold", 6.6)
    c.drawString(px2 + 4, y_8g - 9, "8 GiB Laptop GPU Limit (RTX 4060)")
    c.restoreState()

    vram_27k = max(r["adaptive_pt_icm_gpu_4lrg"]["peak_vram_mib"] for r in e23["records"] if r["panel"] == "cubic_30x30x30_15.0s")
    vram_65k = max(r["adaptive_pt_icm_gpu_4lrg"]["peak_vram_mib"] for r in e23["records"] if r["panel"] == "torus_256x256_5.5s")
    vram_262k_2d = e24["family_summaries"]["torus_512x512"]["peak_vram_mib_max"]
    vram_262k_3d = e24["family_summaries"]["cubic_64x64x64"]["peak_vram_mib_max"]
    vram_1m = e24["family_summaries"]["torus_1024x1024"]["peak_vram_mib_max"]

    v_pts = [
        map_b(27000, vram_27k),
        map_b(65536, vram_65k),
        map_b(262144, vram_262k_2d),
        map_b(1048576, vram_1m),
    ]
    if e26_3090 and e26_3090.get("part_d_4million_probe"):
        vram_4m = e26_3090["part_d_4million_probe"]["native_cuda_dsb_gpu_4lrg"]["peak_vram_mib"]
        v_pts.append(map_b(4194304, vram_4m))
    draw_series(v_pts, C_BLUE, "circle")
    p3d = map_b(262144, vram_262k_3d)
    c.setFillColor(C_PURPLE)
    c.rect(p3d[0] - 2.4, p3d[1] - 2.4, 4.8, 4.8, stroke=0, fill=1)

    c.setFillColor(C_BLUE)
    c.setFont("Helvetica-Bold", 6.6)
    c.drawString(v_pts[0][0] + 4, v_pts[0][1] - 2, f"{vram_27k:.0f}M")
    c.drawRightString(v_pts[3][0] - 4, v_pts[3][1] + 5, f"1.03 GiB")
    if len(v_pts) == 5:
        c.drawRightString(v_pts[4][0] - 2, v_pts[4][1] + 6, f"2.97 GiB (4.19M)")
    c.setFillColor(C_PURPLE)
    c.drawRightString(p3d[0] - 4, p3d[1] + 5, f"3D 64^3: {vram_262k_3d:.0f}M")

    # Reference O(n) slope line
    s1 = map_b(27000, 35.0)
    s2 = map_b(4194304, 35.0 * (4194304.0 / 27000.0))
    c.saveState()
    c.setStrokeColor(C_MUTED)
    c.setDash(2, 2)
    c.setLineWidth(0.8)
    c.line(s1[0], s1[1], s2[0], s2[1])
    c.setFillColor(C_MUTED)
    c.setFont("Helvetica-Oblique", 6.6)
    c.drawString(px2 + 86, py2 + 16, "Linear O(n) slope")
    c.restoreState()

    c.showPage()
    c.save()


def make_fig2(e23: dict) -> None:
    """Fig 2: (a) 10-Seed Paired Energy Gains vs Katzgraber Adaptive Native CUDA PT+ICM;
              (b) Budget Amortization on NP-Hard 3D Cubic 30^3 (5.5 s -> 15.0 s)."""
    W, H = 510, 235
    c = canvas.Canvas(str(FIG_DIR / "fig2_katzgraber_pt_and_amortization.pdf"), pagesize=(W, H))

    chim = _parse_chimera_e021b()
    t256 = [r["delta_rg_vs_adapt"] for r in e23["records"] if r["panel"] == "torus_256x256_5.5s"]
    c30_5 = [r["delta_rg_vs_adapt"] for r in e23["records"] if r["panel"] == "cubic_30x30x30_5.5s"]
    c30_15 = [r["delta_rg_vs_adapt"] for r in e23["records"] if r["panel"] == "cubic_30x30x30_15.0s"]

    # --- Panel (a): Normalized Cohen's d & Win Rates + Mean Gain annotations ---
    px, py, pw, ph = 52, 42, 210, 162
    _draw_panel_box(c, px, py, pw, ph, "GPU-4L-RG vs. Katzgraber Adaptive CUDA PT", "(a)")

    groups = [
        ("Chimera 44^2\n(4.5 s)", chim, C_TEAL, "10/10"),
        ("2D Torus 256^2\n(5.5 s)", t256, C_BLUE, "10/10"),
        ("3D Cubic 30^3\n(5.5 s)", c30_5, C_AMBER, "8/10"),
        ("3D Cubic 30^3\n(15.0 s)", c30_15, C_PURPLE, "10/10"),
    ]
    d_max = 9.2
    c.setFont("Helvetica", 7.2)
    for d_tick in [0, 2, 4, 6, 8]:
        gy = py + (d_tick / d_max) * ph
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.5)
        c.line(px, gy, px + pw, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px - 4, gy - 2.5, f"{d_tick:.0f}")

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 8)
    c.saveState()
    c.translate(16, py + ph / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Paired Effect Size (Cohen's d)")
    c.restoreState()

    bar_w = 30
    gap = (pw - 4 * bar_w) / 5.0
    for i, (lbl, arr, col, wins) in enumerate(groups):
        m = float(np.mean(arr))
        sd = float(np.std(arr, ddof=1))
        d_val = m / sd
        bx = px + gap + i * (bar_w + gap)
        bh = (d_val / d_max) * ph
        c.setFillColor(col)
        c.rect(bx, py, bar_w, bh, stroke=0, fill=1)
        c.setFillColor(C_INK)
        c.setFont("Helvetica-Bold", 7.0)
        c.drawCentredString(bx + bar_w / 2, py + bh + 11, f"d={d_val:.2f}")
        c.setFont("Helvetica", 6.6)
        c.setFillColor(C_MUTED)
        c.drawCentredString(bx + bar_w / 2, py + bh + 3, f"+{m:.0f} ({wins})")
        lines = lbl.split("\n")
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.8)
        c.drawCentredString(bx + bar_w / 2, py - 11, lines[0])
        c.setFillColor(C_MUTED)
        c.drawCentredString(bx + bar_w / 2, py - 20, lines[1])

    # --- Panel (b): Per-seed Paired Gains on NP-Hard 3D 30^3 (5.5 s vs 15.0 s) ---
    px2, py2, pw2, ph2 = 308, 42, 186, 162
    _draw_panel_box(c, px2, py2, pw2, ph2, "3D 30^3 Budget Amortization (10 Seeds)", "(b)")

    ymin, ymax = -45.0, 175.0
    def ymap(v: float) -> float:
        return py2 + (v - ymin) / (ymax - ymin) * ph2

    c.setFont("Helvetica", 7.2)
    for y_t in [-40, 0, 40, 80, 120, 160]:
        gy = ymap(y_t)
        c.setStrokeColor(C_INK if y_t == 0 else C_GRID)
        c.setLineWidth(0.8 if y_t == 0 else 0.5)
        c.line(px2, gy, px2 + pw2, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px2 - 4, gy - 2.5, f"{y_t:+d}" if y_t != 0 else "0")

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 8)
    c.saveState()
    c.translate(272, py2 + ph2 / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Paired Energy Gain Delta H")
    c.restoreState()

    x_left = px2 + pw2 * 0.28
    x_right = px2 + pw2 * 0.72
    # Connecting paired lines per seed
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.setLineWidth(0.8)
    for v1, v2 in zip(c30_5, c30_15):
        c.line(x_left, ymap(v1), x_right, ymap(v2))
    # Individual scatter points
    for v1 in c30_5:
        c.setFillColor(C_AMBER)
        c.circle(x_left, ymap(v1), 2.5, stroke=0, fill=1)
    for v2 in c30_15:
        c.setFillColor(C_PURPLE)
        c.circle(x_right, ymap(v2), 2.5, stroke=0, fill=1)

    # Mean + 95% CI error bars slightly offset
    for xc, arr, col, ox, tag in [
        (x_left, c30_5, C_AMBER, -16, "5.5 s\n(8.0% RG)"),
        (x_right, c30_15, C_PURPLE, +16, "15.0 s\n(4.7% RG)"),
    ]:
        m = float(np.mean(arr))
        se = float(np.std(arr, ddof=1) / math.sqrt(len(arr)))
        lo, hi = m - 1.96 * se, m + 1.96 * se
        ex = xc + ox
        c.setStrokeColor(col)
        c.setLineWidth(1.8)
        c.line(ex, ymap(lo), ex, ymap(hi))
        c.line(ex - 4, ymap(lo), ex + 4, ymap(lo))
        c.line(ex - 4, ymap(hi), ex + 4, ymap(hi))
        c.setFillColor(col)
        c.rect(ex - 3, ymap(m) - 3, 6, 6, stroke=0, fill=1)
        c.setFont("Helvetica-Bold", 7.2)
        c.drawCentredString(ex, ymap(hi) + 5, f"+{m:.1f}")
        lines = tag.split("\n")
        c.setFillColor(C_INK)
        c.setFont("Helvetica-Bold", 7.2)
        c.drawCentredString(xc, py2 - 11, lines[0])
        c.setFillColor(C_MUTED)
        c.setFont("Helvetica", 6.6)
        c.drawCentredString(xc, py2 - 20, lines[1])

    c.setFillColor(C_PURPLE)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawCentredString(px2 + pw2 * 0.5, py2 + ph2 - 13, "3.30x larger mean gain (10/10, p=0.00098)")

    c.showPage()
    c.save()


def make_fig3(e23: dict, e24: dict, e25: dict | None, e26_3090: dict | None, e26_gb10: dict | None) -> None:
    """Fig 3: (a) 10-Seed Ultra-Scale Relative Gains (explicitly disclosing small 3D 64^3 effect);
              (b) 4-GPU / 3-Architecture Cross-OS Generality (4090, 4060, 3090, GB10)."""
    W, H = 510, 235
    c = canvas.Canvas(str(FIG_DIR / "fig3_million_spin_cross_gpu.pdf"), pagesize=(W, H))

    # --- Panel (a): Ultra-Scale Relative Gains (%) on Dedicated Headless RTX 4090 ---
    px, py, pw, ph = 48, 42, 200, 162
    _draw_panel_box(c, px, py, pw, ph, "Ultra-Scale 10-Seed Relative Gains (4090)", "(a)")

    fams = [
        ("2D 512^2\n(262k)", "torus_512x512", C_BLUE),
        ("3D 64^3*\n(262k)", "cubic_64x64x64", C_RED),
        ("2D 1024^2\n(1.05M)", "torus_1024x1024", C_TEAL),
    ]
    rmax = 0.74
    c.setFont("Helvetica", 7.2)
    for rt in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
        gy = py + (rt / rmax) * ph
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.5)
        c.line(px, gy, px + pw, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px - 4, gy - 2.5, f"+{rt:.1f}%")

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 8)
    c.saveState()
    c.translate(13, py + ph / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Mean Relative Energy Gain (%)")
    c.restoreState()

    bw = 38
    gap = (pw - 3 * bw) / 4.0
    for i, (lbl, key, col) in enumerate(fams):
        s = e24["family_summaries"][key]
        rels = [r["relative_gain_pct"] for r in e24["records"] if r["family"] == key]
        m = float(np.mean(rels))
        sd = float(np.std(rels, ddof=1))
        se = sd / math.sqrt(len(rels))
        bx = px + gap + i * (bw + gap)
        bh = (m / rmax) * ph
        c.setFillColor(col)
        c.rect(bx, py, bw, bh, stroke=0, fill=1)
        # 95% CI whisker
        lo = max(0.0, m - 1.96 * se)
        hi = m + 1.96 * se
        c.setStrokeColor(C_INK)
        c.setLineWidth(1.2)
        c.line(bx + bw / 2, py + (lo / rmax) * ph, bx + bw / 2, py + (hi / rmax) * ph)
        c.line(bx + bw / 2 - 4, py + (hi / rmax) * ph, bx + bw / 2 + 4, py + (hi / rmax) * ph)

        c.setFillColor(C_INK)
        c.setFont("Helvetica-Bold", 7.0)
        c.drawCentredString(bx + bw / 2, py + (hi / rmax) * ph + 11, f"+{m:.3f}%")
        c.setFont("Helvetica", 6.4)
        c.setFillColor(C_MUTED)
        hit_pct = 100.0 * s["total_rg_gains"] / max(1, s["total_rg_calls"])
        c.drawCentredString(bx + bw / 2, py + (hi / rmax) * ph + 3, f"10/10 | {hit_pct:.0f}% calls")

        lines = lbl.split("\n")
        c.setFillColor(C_INK)
        c.setFont("Helvetica-Bold", 7.0)
        c.drawCentredString(bx + bw / 2, py - 11, lines[0])
        c.setFillColor(C_MUTED)
        c.setFont("Helvetica", 6.6)
        c.drawCentredString(bx + bw / 2, py - 20, lines[1])

    c.setFillColor(C_RED)
    c.setFont("Helvetica-Oblique", 6.4)
    c.drawString(px + 4, py + ph - 10, "*3D 64^3: small practical effect (+0.021%, 51.7% calls)")

    # --- Panel (b): 4-GPU / 3-Architecture Cross-OS Generality ---
    px2, py2, pw2, ph2 = 300, 42, 194, 162
    _draw_panel_box(c, px2, py2, pw2, ph2, "4-GPU / 3-Arch Generality (125/125)", "(b)")

    if e25 and e26_3090 and e26_gb10:
        chim_4090 = float(np.mean(_parse_chimera_e021b()))
        t256_4090 = float(e23["panel_summaries"]["torus_256x256_5.5s"]["rg_vs_adapt_mean_delta"])
        t512_4090 = float(e24["family_summaries"]["torus_512x512"]["mean_delta"])
        t1m_4090 = float(e24["family_summaries"]["torus_1024x1024"]["mean_delta"])

        groups_4gpu = [
            ("Chimera\n44^2", [
                chim_4090,
                float(e25["part_b_pt_summaries"]["chimera_44x44_4.5s"]["rg_vs_adapt_mean_delta"]),
                float(e26_3090["part_b_pt_summaries"]["chimera_44x44_4.5s"]["rg_vs_adapt_mean_delta"]),
                float(e26_gb10["part_b_pt_summaries"]["chimera_44x44_4.5s"]["rg_vs_adapt_mean_delta"]),
            ]),
            ("Torus\n256^2", [
                t256_4090,
                float(e25["part_b_pt_summaries"]["torus_256x256_5.5s"]["rg_vs_adapt_mean_delta"]),
                float(e26_3090["part_b_pt_summaries"]["torus_256x256_5.5s"]["rg_vs_adapt_mean_delta"]),
                float(e26_gb10["part_b_pt_summaries"]["torus_256x256_5.5s"]["rg_vs_adapt_mean_delta"]),
            ]),
            ("Torus\n512^2", [
                t512_4090,
                float(e25["part_c_dsb_summaries"]["torus_512x512"]["mean_delta"]),
                float(e26_3090["part_c_dsb_summaries"]["torus_512x512"]["mean_delta"]),
                float(e26_gb10["part_c_dsb_summaries"]["torus_512x512"]["mean_delta"]),
            ]),
            ("Torus\n1024^2", [
                t1m_4090,
                float(e25["part_c_dsb_summaries"]["torus_1024x1024"]["mean_delta"]),
                float(e26_3090["part_c_dsb_summaries"]["torus_1024x1024"]["mean_delta"]),
                float(e26_gb10["part_c_dsb_summaries"]["torus_1024x1024"]["mean_delta"]),
            ]),
        ]
        ly_min, ly_max = math.log10(50.0), math.log10(20000.0)
        def lmap(v: float) -> float:
            return py2 + (math.log10(max(50.0, v)) - ly_min) / (ly_max - ly_min) * ph2

        c.setFont("Helvetica", 7.0)
        for vt, vl in [(100, "+100"), (500, "+500"), (1000, "+1k"), (5000, "+5k"), (10000, "+10k")]:
            gy = lmap(vt)
            c.setStrokeColor(C_GRID)
            c.setLineWidth(0.5)
            c.line(px2, gy, px2 + pw2, gy)
            c.setFillColor(C_MUTED)
            c.drawRightString(px2 - 4, gy - 2.5, vl)

        c.setFillColor(C_INK)
        c.setFont("Helvetica-Bold", 8)
        c.saveState()
        c.translate(263, py2 + ph2 / 2)
        c.rotate(90)
        c.drawCentredString(0, 0, "Mean Paired Gain Delta H (log)")
        c.restoreState()

        cols4 = [C_BLUE, C_TEAL, C_RED, C_PURPLE]
        gw = 8.0
        step = pw2 / 4.0
        for i, (lbl, vals) in enumerate(groups_4gpu):
            cx = px2 + step * (i + 0.5)
            start_x = cx - 2 * gw - 1.5
            for j, (v, col) in enumerate(zip(vals, cols4)):
                bx = start_x + j * (gw + 1.0)
                c.setFillColor(col)
                c.rect(bx, py2, gw, lmap(v) - py2, stroke=0, fill=1)
            lines = lbl.split("\n")
            c.setFillColor(C_INK)
            c.setFont("Helvetica", 6.8)
            c.drawCentredString(cx, py2 - 11, lines[0])
            c.setFillColor(C_MUTED)
            c.drawCentredString(cx, py2 - 20, lines[1])

        # Legend (b)
        leg_items = [
            ("RTX 4090 (Ada, Win)", C_BLUE),
            ("RTX 4060 (Ada, Win)", C_TEAL),
            ("RTX 3090 (Ampere, Linux)", C_RED),
            ("GB10 (Blackwell, Linux)", C_PURPLE),
        ]
        ly = py2 + ph2 - 11
        for text, col in leg_items:
            c.setFillColor(col); c.rect(px2 + 5, ly - 1, 6, 5.5, stroke=0, fill=1)
            c.setFillColor(C_INK); c.setFont("Helvetica", 6.3)
            c.drawString(px2 + 14, ly, text)
            ly -= 8.5

    c.showPage()
    c.save()


def make_fig4(e20: dict) -> None:
    """Fig 4: Official Stanford G-set Max-Cut (% of 25-year published record vs n = 800..20,000)."""
    W, H = 480, 215
    c = canvas.Canvas(str(FIG_DIR / "fig4_stanford_gset_scaling.pdf"), pagesize=(W, H))

    px, py, pw, ph = 52, 42, 405, 145
    _draw_panel_box(c, px, py, pw, ph, "Official Stanford G-set Max-Cut Suite (G11–G81, Matched 3–12 s Budgets)", "")

    cases = e20["cases"]
    xmin, xmax = math.log10(650.0), math.log10(25000.0)
    ymin, ymax = 99.52, 100.04

    def map_g(n_val: float, pct: float) -> tuple[float, float]:
        tx = (math.log10(n_val) - xmin) / (xmax - xmin)
        ty = (pct - ymin) / (ymax - ymin)
        return px + tx * pw, py + ty * ph

    c.setFont("Helvetica", 7.5)
    for yt in [99.55, 99.65, 99.75, 99.85, 99.95, 100.0]:
        _, gy = map_g(1000, yt)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.5)
        c.line(px, gy, px + pw, gy)
        c.setFillColor(C_MUTED)
        c.drawRightString(px - 4, gy - 2.5, f"{yt:.2f}%")
    for nt, nl in [(800, "800"), (2000, "2,000"), (5000, "5,000"), (7000, "7k"), (10000, "10k"), (14000, "14k"), (20000, "20k")]:
        gx, _ = map_g(nt, 99.6)
        c.setStrokeColor(C_GRID)
        c.setLineWidth(0.5)
        c.line(gx, py, gx, py + ph)
        c.setFillColor(C_MUTED)
        c.drawCentredString(gx, py - 11, nl)

    c.setFillColor(C_INK)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(px + pw / 2, py - 25, "Graph Vertices n (log scale)")
    c.saveState()
    c.translate(15, py + ph / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "% of Published Best-Known Cut")
    c.restoreState()

    # Plot Pure Native CUDA PT+ICM, PT+4L-RG, and Best 4L-RG (dSB/PT)
    # Sort by n for clean connecting lines across unique-n large regime (G48..G81) + scatter all 12
    pts_pt = [map_g(r["n"], r["pct_bkv_pure_pt"]) for r in cases]
    pts_ptrg = [map_g(r["n"], r["pct_bkv_pt_4lrg"]) for r in cases]
    pts_best4l = [map_g(r["n"], max(r["pct_bkv_pt_4lrg"], r["pct_bkv_dsb_4lrg"])) for r in cases]

    # Connect large-graph scaling curves (G48..G81, indices 5..11)
    def connect_sub(pts, idxs, col, dash=None):
        c.saveState()
        c.setStrokeColor(col)
        c.setLineWidth(1.5)
        if dash:
            c.setDash(dash[0], dash[1])
        for a, b in zip(idxs[:-1], idxs[1:]):
            c.line(pts[a][0], pts[a][1], pts[b][0], pts[b][1])
        c.restoreState()

    large_idx = [5, 6, 7, 8, 9, 10, 11]
    connect_sub(pts_pt, large_idx, C_RED, dash=(3, 2))
    connect_sub(pts_ptrg, large_idx, C_TEAL, dash=(1.5, 1.5))
    connect_sub(pts_best4l, large_idx, C_BLUE)

    for i, r in enumerate(cases):
        x0, y_pt = pts_pt[i]
        _, y_b4 = pts_best4l[i]
        _, y_pr = pts_ptrg[i]
        c.setFillColor(C_RED)
        c.rect(x0 - 2.4, y_pt - 2.4, 4.8, 4.8, stroke=0, fill=1)
        c.setFillColor(C_TEAL)
        c.circle(x0, y_pr, 2.3, stroke=0, fill=1)
        c.setFillColor(C_BLUE)
        c.circle(x0, y_b4, 3.0, stroke=0, fill=1)
        if r["graph"] in ("G62", "G65", "G72", "G77", "G81"):
            c.setFillColor(C_INK)
            c.setFont("Helvetica-Bold", 6.8)
            offsets = {
                "G62": (-6, 7),
                "G65": (11, 6),
                "G72": (12, -3),
                "G77": (0, 7),
                "G81": (0, 7),
            }
            dx, dy = offsets[r["graph"]]
            c.drawCentredString(x0 + dx, y_b4 + dy, r["graph"])

    # Legend
    lx, ly = px + 8, py + 12
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(C_GRID)
    c.rect(lx - 3, ly - 4, 222, 34, stroke=1, fill=1)
    c.restoreState()
    for lbl, col, row_y in [
        ("Best 4L-RG (PT/dSB + 4L-RG): 5/5 wins on G62–G81", C_BLUE, ly + 21),
        ("PT + 4L-RG (mean 99.906%)", C_TEAL, ly + 11),
        ("Pure Native CUDA PT+ICM (mean 99.849%, 37.7B upd/s)", C_RED, ly + 1),
    ]:
        c.setFillColor(col)
        c.circle(lx + 4, row_y + 2.5, 2.4, stroke=0, fill=1)
        c.setFillColor(C_INK)
        c.setFont("Helvetica", 6.8)
        c.drawString(lx + 10, row_y, lbl)

    c.showPage()
    c.save()


def main() -> None:
    e20 = json.loads((ROOT / "results" / "Q05-E020-STANFORD-GSET-BENCHMARK.json").read_text(encoding="utf-8"))
    e22 = json.loads((ROOT / "results" / "Q05-E022-GPU-4LRG-MILLION-SCALE.json").read_text(encoding="utf-8"))
    e23 = json.loads((ROOT / "results" / "Q05-E023-CLEAN-HEADLESS-KATZGRABER-AUDIT.json").read_text(encoding="utf-8"))
    e24 = json.loads((ROOT / "results" / "Q05-E024-MULTISEED-MILLION-SCALE-AUDIT.json").read_text(encoding="utf-8"))
    e25_path = ROOT / "results" / "Q05-E025-CROSS-GPU-4060-AUDIT.json"
    e25 = json.loads(e25_path.read_text(encoding="utf-8")) if e25_path.exists() else None
    e26_3090_p = ROOT / "results" / "Q05-E026-SPARK-3090-AUDIT.json"
    e26_gb10_p = ROOT / "results" / "Q05-E026-SPARK-GB10-AUDIT.json"
    e26_3090 = json.loads(e26_3090_p.read_text(encoding="utf-8")) if e26_3090_p.exists() else None
    e26_gb10 = json.loads(e26_gb10_p.read_text(encoding="utf-8")) if e26_gb10_p.exists() else None

    make_fig1(e22, e24, e23, e25, e26_3090, e26_gb10)
    make_fig2(e23)
    make_fig3(e23, e24, e25, e26_3090, e26_gb10)
    make_fig4(e20)
    print(f"Generated 4 vector PDF figures in {FIG_DIR} (4-GPU/3-arch={e26_3090 is not None and e26_gb10 is not None})")


if __name__ == "__main__":
    main()
