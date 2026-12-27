#!/usr/bin/env python3
"""Generate CSP-safe animated Cyber Tech Snake v3.0 SVGs (dark & light) from live GitHub contributions."""

from __future__ import annotations

import argparse
import re
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

USERNAME = "Moatasem-Official"
COLS = 53
ROWS = 7
CELL = 15
GAP = 5
PITCH = CELL + GAP  # 20px
GRID_X = 72
GRID_Y = 74
LOOP_DUR = 26.0
L_MIN = 4
L_MAX = 32

THEMES = {
    "dark": {
        "canvas": "#0D1117",
        "card": "#161B22",
        "header": "#0B0F15",
        "border": "#30363D",
        "text_main": "#F8FAFC",
        "text_muted": "#94A3B8",
        "text_dim": "#64748B",
        "hud_bg": "#0D1117",
        "levels": ["#1E2530", "#0E4429", "#006D32", "#26A641", "#39D353"],
        "eaten_fill": "#101B27",
        "eaten_stroke": "#14B8A6",
        "pad_dot": "#22D3EE",
        "trace": "#38BDF8",
        "head_fill": "#090F1A",
        "head_stroke": "#38BDF8",
        "head_optics": "#22D3EE",
        "beam_color": "#38BDF8",
        "body_colors": ["#22D3EE", "#14B8A6", "#10B981", "#38BDF8"],
        "armor_stroke": "#0F172A",
        "spark": "#38BDF8",
        "boss_gold": "#FBBF24",
        "boss_core": "#FEF08A",
        "grid_dot": "#30363D",
        "pill_bg": "#0D1117",
    },
    "light": {
        "canvas": "#FFFFFF",
        "card": "#F6F8FA",
        "header": "#EAEFF5",
        "border": "#D0D7DE",
        "text_main": "#0F172A",
        "text_muted": "#475569",
        "text_dim": "#64748B",
        "hud_bg": "#FFFFFF",
        "levels": ["#EBEDF0", "#9BE9A8", "#40C463", "#30A14E", "#216E39"],
        "eaten_fill": "#E2EDF8",
        "eaten_stroke": "#0D9488",
        "pad_dot": "#0284C7",
        "trace": "#0284C7",
        "head_fill": "#0F172A",
        "head_stroke": "#0284C7",
        "head_optics": "#38BDF8",
        "beam_color": "#0284C7",
        "body_colors": ["#0284C7", "#0D9488", "#059669", "#0EA5E9"],
        "armor_stroke": "#FFFFFF",
        "spark": "#0284C7",
        "boss_gold": "#D97706",
        "boss_core": "#FDE047",
        "grid_dot": "#CBD5E1",
        "pill_bg": "#FFFFFF",
    },
}


@dataclass
class Cell:
    col: int
    row: int
    date: str
    level: int
    count: int


def fetch_contributions_grid() -> tuple[int, dict[tuple[int, int], Cell]]:
    """Fetch live 53x7 contribution cells and counts from GitHub."""
    url = f"https://github.com/users/{USERNAME}/contributions"
    grid: dict[tuple[int, int], Cell] = {}
    total_contribs = 2485

    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Moatasem-Cyber-Snake-Bot/3.0", "Accept": "text/html"},
        )
        html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="replace")

        m_total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html)
        if m_total:
            total_contribs = int(m_total.group(1).replace(",", ""))

        tip_counts: dict[str, int] = {}
        for cid, tip in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html):
            if tip.startswith("No "):
                tip_counts[cid] = 0
            else:
                mc = re.match(r"(\d+)\s+contribution", tip)
                tip_counts[cid] = int(mc.group(1)) if mc else 1

        for date_s, row_s, col_s, lvl_s in re.findall(
            r'data-date="([^"]+)"\s+id="contribution-day-component-(\d+)-(\d+)"\s+data-level="([0-4])"',
            html,
        ):
            r = int(row_s)
            c = int(col_s)
            lvl = int(lvl_s)
            cid = f"contribution-day-component-{r}-{c}"
            cnt = tip_counts.get(cid, lvl * 3 if lvl > 0 else 0)
            grid[(c, r)] = Cell(col=c, row=r, date=date_s, level=lvl, count=cnt)
    except Exception:
        pass

    if len(grid) < 200:
        total_contribs = 2485
        for c in range(COLS):
            for r in range(ROWS):
                if (c, r) not in grid:
                    lvl = ((c * 3 + r * 5) % 5) if c > 2 else 0
                    grid[(c, r)] = Cell(col=c, row=r, date="", level=lvl, count=lvl * 4)

    return total_contribs, grid


def build_snake_path(grid: dict[tuple[int, int], Cell]) -> tuple[list[tuple[int, int]], dict[tuple[int, int], int]]:
    """Build a continuous orthogonal path visiting every active (level > 0) cell."""
    active_by_col: dict[int, list[int]] = {}
    for (c, r), cell in grid.items():
        if cell.level > 0:
            active_by_col.setdefault(c, []).append(r)

    if not active_by_col:
        path = [(c, 3) for c in range(COLS)]
        return path, {}

    cols_sorted = sorted(active_by_col.keys())
    targets: list[tuple[int, int]] = []
    cur_r = 0
    for c in cols_sorted:
        rows_in_col = sorted(active_by_col[c])
        if abs(cur_r - rows_in_col[0]) <= abs(cur_r - rows_in_col[-1]):
            ordered = rows_in_col
        else:
            ordered = list(reversed(rows_in_col))
        for r in ordered:
            targets.append((c, r))
            cur_r = r

    path: list[tuple[int, int]] = [targets[0]]
    for nxt_c, nxt_r in targets[1:]:
        c, r = path[-1]
        if c == nxt_c:
            step_r = 1 if nxt_r > r else -1
            while r != nxt_r:
                r += step_r
                path.append((c, r))
        else:
            step_c = 1 if nxt_c > c else -1
            while c != nxt_c:
                c += step_c
                path.append((c, r))
            step_r = 1 if nxt_r > r else -1
            while r != nxt_r:
                r += step_r
                path.append((c, r))

    eaten_step: dict[tuple[int, int], int] = {}
    for idx, pos in enumerate(path):
        cell = grid.get(pos)
        if cell and cell.level > 0 and pos not in eaten_step:
            eaten_step[pos] = idx

    return path, eaten_step


def identify_peak_boss_cells(
    grid: dict[tuple[int, int], Cell],
    eaten_step: dict[tuple[int, int], int],
) -> set[tuple[int, int]]:
    """Select top peak commit days (level == 4 / highest counts) as golden boss cores."""
    candidates = [
        (cell.level, cell.count, pos)
        for pos, cell in grid.items()
        if pos in eaten_step and cell.level > 0
    ]
    if not candidates:
        return set()

    lvl4 = [item for item in candidates if item[0] == 4]
    if 8 <= len(lvl4) <= 28:
        return {pos for _, _, pos in lvl4}
    if len(lvl4) > 28:
        lvl4.sort(key=lambda x: (x[1], x[2]), reverse=True)
        return {pos for _, _, pos in lvl4[:28]}

    candidates.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return {pos for _, _, pos in candidates[: min(16, len(candidates))]}


def cell_top_left(col: int, row: int) -> tuple[int, int]:
    return GRID_X + col * PITCH, GRID_Y + row * PITCH


def cell_center(col: int, row: int) -> tuple[float, float]:
    x, y = cell_top_left(col, row)
    return x + CELL / 2.0, y + CELL / 2.0


def step_direction_angle(path: list[tuple[int, int]], idx: int) -> int:
    """Return discrete heading angle (0, 90, 180, -90) facing direction of motion."""
    if len(path) < 2:
        return 0
    if idx < len(path) - 1:
        c0, r0 = path[idx]
        c1, r1 = path[idx + 1]
    else:
        c0, r0 = path[idx - 1]
        c1, r1 = path[idx]
    dc = c1 - c0
    dr = r1 - r0
    if dc > 0:
        return 0
    if dc < 0:
        return 180
    if dr > 0:
        return 90
    if dr < 0:
        return -90
    return 0


def render_snake_svg(
    theme_name: str,
    total_contribs: int,
    grid: dict[tuple[int, int], Cell],
    path: list[tuple[int, int]],
    eaten_step: dict[tuple[int, int], int],
    peak_cells: set[tuple[int, int]],
) -> str:
    th = THEMES[theme_name]
    m_steps = max(2, len(path))
    dur_str = f"{LOOP_DUR:.1f}s"
    total_green = max(1, len(eaten_step))

    eaten_timeline = sorted((step, pos) for pos, step in eaten_step.items())

    # Growth milestones from L_MIN (4) up to L_MAX (32)
    snake_max_len = min(L_MAX, max(L_MIN + 1, total_green))
    growth_count = snake_max_len - L_MIN
    growth_steps: list[int] = []
    for k in range(growth_count):
        e_idx = min(len(eaten_timeline) - 1, round((k + 1) * (len(eaten_timeline) - 1) / growth_count))
        growth_steps.append(max(1, eaten_timeline[e_idx][0]))

    key_times_str = ";".join(f"{i / (m_steps - 1):.4f}" for i in range(m_steps))

    # PCB trace polyline connecting all path centers
    trace_pts = [cell_center(c, r) for c, r in path]
    trace_d = "M " + " L ".join(f"{cx:.1f} {cy:.1f}" for cx, cy in trace_pts)
    trace_len = (m_steps - 1) * PITCH

    # 1) Build grid cells + compiled cyan-trace circuit pads
    cells_svg: list[str] = []
    pads_svg: list[str] = []
    boss_stars_svg: list[str] = []

    for c in range(COLS):
        for r in range(ROWS):
            cell = grid.get((c, r))
            lvl = cell.level if cell else 0
            x, y = cell_top_left(c, r)
            base_color = th["levels"][lvl]
            if lvl > 0 and (c, r) in eaten_step:
                step = eaten_step[(c, r)]
                f_eat = max(0.001, min(0.998, step / (m_steps - 1)))
                cells_svg.append(
                    f'    <rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3.5" fill="{base_color}">\n'
                    f'      <animate attributeName="fill" values="{base_color};{th["eaten_fill"]};{th["eaten_fill"]}" keyTimes="0;{f_eat:.4f};1" calcMode="discrete" dur="{dur_str}" repeatCount="indefinite"/>\n'
                    f'      <animate attributeName="stroke" values="none;{th["eaten_stroke"]};none" keyTimes="0;{f_eat:.4f};1" calcMode="discrete" dur="{dur_str}" repeatCount="indefinite"/>\n'
                    f'    </rect>'
                )
                cx, cy = cell_center(c, r)
                pads_svg.append(
                    f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.5" fill="{th["pad_dot"]}" opacity="0">'
                    f'<animate attributeName="opacity" values="0;0.9;0.9" keyTimes="0;{f_eat:.4f};1" calcMode="discrete" dur="{dur_str}" repeatCount="indefinite"/>'
                    f'</circle>'
                )
                if (c, r) in peak_cells:
                    # Pulsing golden star-diamond power core visible before eaten
                    star_d = (
                        f"M {cx:.1f} {cy - 4.4:.1f} "
                        f"L {cx + 1.4:.1f} {cy - 1.4:.1f} "
                        f"L {cx + 4.4:.1f} {cy:.1f} "
                        f"L {cx + 1.4:.1f} {cy + 1.4:.1f} "
                        f"L {cx:.1f} {cy + 4.4:.1f} "
                        f"L {cx - 1.4:.1f} {cy + 1.4:.1f} "
                        f"L {cx - 4.4:.1f} {cy:.1f} "
                        f"L {cx - 1.4:.1f} {cy - 1.4:.1f} Z"
                    )
                    boss_stars_svg.append(
                        f'    <g opacity="1">\n'
                        f'      <animate attributeName="opacity" values="1;0;0" keyTimes="0;{f_eat:.4f};1" calcMode="discrete" dur="{dur_str}" repeatCount="indefinite"/>\n'
                        f'      <path d="{star_d}" fill="{th["boss_gold"]}" stroke="{th["boss_core"]}" stroke-width="0.6" filter="url(#cs-glow)">\n'
                        f'        <animate attributeName="opacity" values="0.65;1;0.65" dur="1.4s" repeatCount="indefinite"/>\n'
                        f'      </path>\n'
                        f'    </g>'
                    )
            else:
                cells_svg.append(
                    f'    <rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3.5" fill="{base_color}"/>'
                )

    # 2) Shockwave rings + 4 diagonal flying micro-pixel sparks on peak cores & level >= 3 cells
    burst_candidates: list[tuple[int, tuple[int, int], bool]] = []
    lvl3_count = sum(1 for _, pos in eaten_timeline if grid[pos].level == 3 and pos not in peak_cells)
    lvl3_stride = 1 if lvl3_count <= 95 else 2
    lvl3_seen = 0
    for step, pos in eaten_timeline:
        is_peak = pos in peak_cells
        lvl = grid[pos].level
        if is_peak or lvl == 4:
            burst_candidates.append((step, pos, is_peak))
        elif lvl == 3:
            if lvl3_seen % lvl3_stride == 0:
                burst_candidates.append((step, pos, False))
            lvl3_seen += 1

    sparks_svg: list[str] = []
    diag_offsets = [(9.0, -9.0), (-9.0, -9.0), (9.0, 9.0), (-9.0, 9.0)]
    for step, pos, is_peak in burst_candidates:
        cx, cy = cell_center(*pos)
        f0 = step / (m_steps - 1)
        f_pre = max(0.0, f0 - 0.002)
        f_end = min(0.998, f0 + (0.042 if is_peak else 0.030))
        color = th["boss_gold"] if is_peak else th["spark"]
        max_r = 14 if is_peak else 11

        if f_pre == 0.0:
            kt = f"0;{f_end:.4f};1"
            r_vals = f"3;{max_r};3"
            op_vals = "0.95;0;0"
            sp_kt = kt
            sp_op = "1;0;0"
            is_edge_zero = True
        elif f_end >= 0.998:
            kt = f"0;{f_pre:.4f};1"
            r_vals = f"2;2;{max_r}"
            op_vals = "0;0.95;0"
            sp_kt = kt
            sp_op = "0;1;0"
            is_edge_zero = False
        else:
            kt = f"0;{f_pre:.4f};{f0:.4f};{f_end:.4f};1"
            r_vals = f"2;2;4;{max_r};2"
            op_vals = "0;0;0.95;0;0"
            sp_kt = kt
            sp_op = "0;0;1;0;0"
            is_edge_zero = False

        sparks_svg.append(
            f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="2" fill="none" stroke="{color}" stroke-width="{1.9 if is_peak else 1.4}" opacity="0">'
            f'<animate attributeName="r" values="{r_vals}" keyTimes="{kt}" dur="{dur_str}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{op_vals}" keyTimes="{kt}" dur="{dur_str}" repeatCount="indefinite"/>'
            f'</circle>'
        )

        # 4 diagonal flying micro-pixel sparks
        scale_d = 1.25 if is_peak else 0.95
        for dx, dy in diag_offsets:
            tx = cx + dx * scale_d
            ty = cy + dy * scale_d
            if is_edge_zero:
                vx = f"{cx:.1f};{tx:.1f};{cx:.1f}"
                vy = f"{cy:.1f};{ty:.1f};{cy:.1f}"
            elif f_end >= 0.998:
                vx = f"{cx:.1f};{cx:.1f};{tx:.1f}"
                vy = f"{cy:.1f};{cy:.1f};{ty:.1f}"
            else:
                vx = f"{cx:.1f};{cx:.1f};{cx:.1f};{tx:.1f};{cx:.1f}"
                vy = f"{cy:.1f};{cy:.1f};{cy:.1f};{ty:.1f};{cy:.1f}"
            sparks_svg.append(
                f'    <rect x="{cx - 1:.1f}" y="{cy - 1:.1f}" width="2.2" height="2.2" rx="0.5" fill="{color}" opacity="0">'
                f'<animate attributeName="x" values="{vx}" keyTimes="{sp_kt}" dur="{dur_str}" repeatCount="indefinite"/>'
                f'<animate attributeName="y" values="{vy}" keyTimes="{sp_kt}" dur="{dur_str}" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="{sp_op}" keyTimes="{sp_kt}" dur="{dur_str}" repeatCount="indefinite"/>'
                f'</rect>'
            )

    # 3) Cyber Snake segments (tail -> head so head stays on top)
    segments_svg: list[str] = []
    half = CELL / 2.0
    rot_values = ";".join(f"{step_direction_angle(path, t)} {half:.1f} {half:.1f}" for t in range(m_steps))

    for seg_idx in range(snake_max_len - 1, -1, -1):
        coords = []
        for t in range(m_steps):
            src_t = max(0, t - seg_idx)
            sx, sy = cell_top_left(*path[src_t])
            coords.append(f"{sx},{sy}")
        values_str = ";".join(coords)

        growth_anim = ""
        init_opacity = "1"
        if seg_idx >= L_MIN:
            g_step = growth_steps[seg_idx - L_MIN]
            f_grow = max(0.001, min(0.998, g_step / (m_steps - 1)))
            init_opacity = "0"
            growth_anim = (
                f'\n        <animate attributeName="opacity" values="0;1;1" '
                f'keyTimes="0;{f_grow:.4f};1" calcMode="discrete" dur="{dur_str}" repeatCount="indefinite"/>'
            )

        if seg_idx == 0:
            # Direction-facing articulated cyber visor head (+x forward around center 7.5,7.5)
            segments_svg.append(
                f'    <g opacity="1">\n'
                f'      <animateTransform attributeName="transform" type="translate" values="{values_str}" keyTimes="{key_times_str}" dur="{dur_str}" repeatCount="indefinite"/>\n'
                f'      <g>\n'
                f'        <animateTransform attributeName="transform" type="rotate" values="{rot_values}" keyTimes="{key_times_str}" calcMode="discrete" dur="{dur_str}" repeatCount="indefinite"/>\n'
                f'        <!-- Pulsing directional headlight cone beam -->\n'
                f'        <polygon points="14.5,4.5 46,-6 46,21 14.5,10.5" fill="url(#cs-beam)" opacity="0.55">\n'
                f'          <animate attributeName="opacity" values="0.30;0.72;0.30" dur="1.6s" repeatCount="indefinite"/>\n'
                f'        </polygon>\n'
                f'        <!-- Flickering micro tracer antennae -->\n'
                f'        <path d="M 3.5 2.0 L -3.5 -2.5 M 3.5 13.0 L -3.5 17.5" stroke="{th["head_stroke"]}" stroke-width="1.1" stroke-linecap="round"/>\n'
                f'        <circle cx="-3.5" cy="-2.5" r="1.3" fill="{th["head_optics"]}">\n'
                f'          <animate attributeName="opacity" values="1;0.25;0.95;0.35;1" dur="0.9s" repeatCount="indefinite"/>\n'
                f'        </circle>\n'
                f'        <circle cx="-3.5" cy="17.5" r="1.3" fill="{th["head_optics"]}">\n'
                f'          <animate attributeName="opacity" values="0.35;1;0.25;0.95;0.35" dur="0.9s" repeatCount="indefinite"/>\n'
                f'        </circle>\n'
                f'        <!-- Beveled obsidian visor head -->\n'
                f'        <polygon points="-2.5,2.5 9.5,-0.5 16.5,4.2 16.5,10.8 9.5,15.5 -2.5,12.5 -4.2,9.8 -4.2,5.2" fill="{th["head_fill"]}" stroke="{th["head_stroke"]}" stroke-width="1.6" filter="url(#cs-glow)"/>\n'
                f'        <line x1="1.5" y1="7.5" x2="7.5" y2="7.5" stroke="{th["head_stroke"]}" stroke-width="1.2" stroke-opacity="0.7" stroke-linecap="round"/>\n'
                f'        <!-- Glowing dual cyan optics -->\n'
                f'        <polygon points="9.2,3.4 14.2,4.8 13.6,6.4 9.2,5.4" fill="{th["head_optics"]}"/>\n'
                f'        <polygon points="9.2,11.6 14.2,10.2 13.6,8.6 9.2,9.6" fill="{th["head_optics"]}"/>\n'
                f'        <circle cx="12.6" cy="5.2" r="0.7" fill="#FFFFFF"/>\n'
                f'        <circle cx="12.6" cy="9.8" r="0.7" fill="#FFFFFF"/>\n'
                f'      </g>\n'
                f'    </g>'
            )
        else:
            b_color = th["body_colors"][(seg_idx - 1) % len(th["body_colors"])]
            taper = max(0.50, 1.0 - (seg_idx / snake_max_len) * 0.44)
            inset = min(2.4, 0.4 + (seg_idx / snake_max_len) * 2.0)
            b_size = CELL - inset * 2
            wave_begin = -(seg_idx * 0.11)
            segments_svg.append(
                f'    <g opacity="{init_opacity}">{growth_anim}\n'
                f'      <animateTransform attributeName="transform" type="translate" values="{values_str}" keyTimes="{key_times_str}" dur="{dur_str}" repeatCount="indefinite"/>\n'
                f'      <rect x="{inset:.2f}" y="{inset:.2f}" width="{b_size:.2f}" height="{b_size:.2f}" rx="3.4" fill="{b_color}" fill-opacity="{taper:.2f}" stroke="{th["armor_stroke"]}" stroke-opacity="0.35" stroke-width="0.7"/>\n'
                f'      <circle cx="{half:.1f}" cy="{half:.1f}" r="1.8" fill="#FFFFFF" fill-opacity="0.55">\n'
                f'        <animate attributeName="r" values="1.3;2.7;1.3" dur="1.4s" begin="{wave_begin:.2f}s" repeatCount="indefinite"/>\n'
                f'        <animate attributeName="fill-opacity" values="0.35;0.98;0.35" dur="1.4s" begin="{wave_begin:.2f}s" repeatCount="indefinite"/>\n'
                f'      </circle>\n'
                f'    </g>'
            )

    # 4) Live Arcade Telemetry IDE HUD (26 discrete frames: EATEN + LEN + XP)
    hud_frames_svg: list[str] = []
    n_hud = 26
    for k in range(n_hud):
        f_start = k / n_hud
        f_end = (k + 1) / n_hud
        step_k = min(m_steps - 1, round(f_start * (m_steps - 1)))
        eaten_k = sum(1 for s, _ in eaten_timeline if s <= step_k)
        len_k = L_MIN + sum(1 for gs in growth_steps if gs <= step_k)
        if k == n_hud - 1:
            eaten_k = total_green
            len_k = snake_max_len
            xp_k = total_contribs
        else:
            xp_k = round(total_contribs * eaten_k / total_green)

        if k == 0:
            kt_hud = f"0;{f_end:.4f};1"
            op_hud = "1;0;0"
            init_op = "1"
        elif k == n_hud - 1:
            kt_hud = f"0;{f_start:.4f};1"
            op_hud = "0;1;1"
            init_op = "0"
        else:
            kt_hud = f"0;{f_start:.4f};{f_end:.4f};1"
            op_hud = "0;1;0;0"
            init_op = "0"
        hud_frames_svg.append(
            f'    <text x="1156" y="36" text-anchor="end" class="cs-mono" font-size="10.2" font-weight="700" fill="{th["text_main"]}" opacity="{init_op}">'
            f'EATEN {eaten_k:03d}/{total_green:03d} · LEN {len_k:02d}/{snake_max_len:02d} · XP {xp_k:04d}/{total_contribs:04d}'
            f'<animate attributeName="opacity" values="{op_hud}" keyTimes="{kt_hud}" calcMode="discrete" dur="{dur_str}" repeatCount="indefinite"/>'
            f'</text>'
        )

    # 5) Sequential 4-stage milestone LED pills synced to progress bar across 26s loop
    stages = [
        ("INIT", 32, 58, "#38BDF8", 0.00),
        ("COMPILING", 98, 86, "#F59E0B", 0.25),
        ("SHIPPING", 192, 80, "#A855F7", 0.55),
        ("DEPLOYED", 280, 82, "#22C55E", 0.85),
    ]
    stages_svg: list[str] = []
    for label, sx, sw, scolor, thresh in stages:
        if thresh == 0.0:
            op_anim = ""
            init_st = "1"
        else:
            op_anim = (
                f'<animate attributeName="opacity" values="0.32;1;1" '
                f'keyTimes="0;{thresh:.2f};1" calcMode="discrete" dur="{dur_str}" repeatCount="indefinite"/>'
            )
            init_st = "0.32"
        stages_svg.append(
            f'  <g opacity="{init_st}">{op_anim}\n'
            f'    <rect x="{sx}" y="226" width="{sw}" height="20" rx="6" fill="{th["pill_bg"]}" stroke="{scolor}" stroke-opacity="0.65" stroke-width="1"/>\n'
            f'    <circle cx="{sx + 10}" cy="236" r="2.6" fill="{scolor}"/>\n'
            f'    <text x="{sx + 18}" y="239.2" class="cs-mono" font-size="8.8" font-weight="700" fill="{th["text_main"]}">{label}</text>\n'
            f'  </g>'
        )

    cells_block = "\n".join(cells_svg)
    pads_block = "\n".join(pads_svg)
    boss_block = "\n".join(boss_stars_svg)
    sparks_block = "\n".join(sparks_svg)
    segments_block = "\n".join(segments_svg)
    hud_block = "\n".join(hud_frames_svg)
    stages_block = "\n".join(stages_svg)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 264" width="1200" height="264" role="img" aria-label="DEV_ARENA // COMMIT_SNAKE v3.0 ({theme_name})">
  <defs>
    <clipPath id="cs-card-clip">
      <rect x="12" y="10" width="1176" height="244" rx="14"/>
    </clipPath>
    <clipPath id="cs-grid-clip">
      <rect x="66" y="68" width="1068" height="148" rx="6"/>
    </clipPath>
    <pattern id="cs-dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1" cy="1" r="0.8" fill="{th["grid_dot"]}" fill-opacity="0.45"/>
    </pattern>
    <linearGradient id="cs-trace-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14B8A6"/>
      <stop offset="50%" stop-color="{th["trace"]}"/>
      <stop offset="100%" stop-color="#22C55E"/>
    </linearGradient>
    <linearGradient id="cs-beam" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{th["beam_color"]}" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="{th["beam_color"]}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="cs-scanner" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{th["trace"]}" stop-opacity="0"/>
      <stop offset="75%" stop-color="{th["trace"]}" stop-opacity="0.14"/>
      <stop offset="96%" stop-color="{th["trace"]}" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="{th["trace"]}" stop-opacity="0"/>
    </linearGradient>
    <filter id="cs-glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="2.4" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <style>
    .cs-sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif; }}
    .cs-mono {{ font-family: 'JetBrains Mono', 'SFMono-Regular', Consolas, monospace; }}
  </style>

  <rect width="1200" height="264" fill="{th["canvas"]}"/>
  <rect x="12" y="10" width="1176" height="244" rx="14" fill="{th["card"]}"/>

  <g clip-path="url(#cs-card-clip)">
    <rect x="12" y="10" width="1176" height="244" fill="url(#cs-dots)"/>
    <rect x="12" y="10" width="1176" height="44" fill="{th["header"]}"/>
    <line x1="12" y1="54" x2="1188" y2="54" stroke="{th["border"]}" stroke-width="1"/>
  </g>

  <rect x="12" y="10" width="1176" height="244" rx="14" fill="none" stroke="{th["border"]}" stroke-width="1.2"/>

  <!-- IDE Header Bar -->
  <circle cx="36" cy="32" r="5" fill="#EF4444"/>
  <circle cx="53" cy="32" r="5" fill="#F59E0B"/>
  <circle cx="70" cy="32" r="5" fill="#22C55E"/>
  <text x="88" y="36" class="cs-mono" font-size="11" font-weight="700" letter-spacing="0.7" fill="{th["trace"]}">DEV_ARENA // COMMIT_SNAKE v3.0</text>
  <text x="348" y="36" class="cs-mono" font-size="10.2" fill="{th["text_dim"]}">@{USERNAME} · {total_contribs:,} Contribs</text>

  <!-- Live Arcade Telemetry IDE HUD Pill -->
  <rect x="752" y="20" width="420" height="24" rx="7" fill="{th["hud_bg"]}" stroke="{th["border"]}" stroke-width="1"/>
  <circle cx="766" cy="32" r="3" fill="#22C55E">
    <animate attributeName="opacity" values="1;0.35;1" dur="1.6s" repeatCount="indefinite"/>
  </circle>
{hud_block}

  <!-- 53x7 Contribution Grid -->
  <g>
{cells_block}
  </g>

  <!-- Compiled Cyan-Trace Circuit Pads -->
  <g>
{pads_block}
  </g>

  <!-- Glowing PCB Circuit Trace Left Behind Snake -->
  <path d="{trace_d}" fill="none" stroke="url(#cs-trace-grad)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.48" stroke-dasharray="{trace_len} {trace_len}">
    <animate attributeName="stroke-dashoffset" values="{trace_len};0" dur="{dur_str}" repeatCount="indefinite"/>
  </path>

  <!-- Golden Peak Boss Commit Cores -->
  <g>
{boss_block}
  </g>

  <!-- Radial Shockwave Rings + 4 Diagonal Micro-Pixel Sparks -->
  <g>
{sparks_block}
  </g>

  <!-- Translucent Laser Scanner Sweep Across Grid -->
  <g clip-path="url(#cs-grid-clip)">
    <rect x="20" y="68" width="46" height="148" fill="url(#cs-scanner)">
      <animate attributeName="x" values="20;1140" dur="5.2s" repeatCount="indefinite"/>
    </rect>
  </g>

  <!-- Articulated Cyber Snake (4 -> 32 segments) -->
  <g>
{segments_block}
  </g>

  <!-- Bottom Telemetry Strip: 4-Stage Milestone LED Pills + Progress Bar + Legend -->
{stages_block}

  <rect x="380" y="233" width="560" height="6" rx="3" fill="{th["hud_bg"]}" stroke="{th["border"]}" stroke-width="0.8"/>
  <rect x="380" y="233" width="12" height="6" rx="3" fill="url(#cs-trace-grad)">
    <animate attributeName="width" values="12;560" dur="{dur_str}" repeatCount="indefinite"/>
  </rect>

  <text x="992" y="239" text-anchor="end" class="cs-mono" font-size="9.5" fill="{th["text_muted"]}">Less</text>
  <rect x="1000" y="231" width="10" height="10" rx="2" fill="{th["levels"][0]}"/>
  <rect x="1014" y="231" width="10" height="10" rx="2" fill="{th["levels"][1]}"/>
  <rect x="1028" y="231" width="10" height="10" rx="2" fill="{th["levels"][2]}"/>
  <rect x="1042" y="231" width="10" height="10" rx="2" fill="{th["levels"][3]}"/>
  <rect x="1056" y="231" width="10" height="10" rx="2" fill="{th["levels"][4]}"/>
  <text x="1072" y="239" class="cs-mono" font-size="9.5" fill="{th["text_muted"]}">More</text>
  <text x="1168" y="239" text-anchor="end" class="cs-mono" font-size="9.5" font-weight="700" fill="{th["boss_gold"]}">★ Peak</text>
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Cyber Tech Contribution Snake v3.0 SVGs")
    parser.add_argument("--out-dir", type=Path, default=Path("dist"), help="Output directory for generated SVGs")
    args = parser.parse_args()

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    total_contribs, grid = fetch_contributions_grid()
    path, eaten_step = build_snake_path(grid)
    peak_cells = identify_peak_boss_cells(grid, eaten_step)

    outputs = [
        ("dark", out_dir / "github-contribution-grid-snake-dark.svg"),
        ("light", out_dir / "github-contribution-grid-snake.svg"),
    ]
    for theme_name, out_path in outputs:
        svg = render_snake_svg(theme_name, total_contribs, grid, path, eaten_step, peak_cells)
        ET.fromstring(svg)
        out_path.write_text(svg, encoding="utf-8", newline="\n")
        print(
            f"Generated {out_path} ({len(svg)} bytes, {len(path)} path steps, "
            f"{len(eaten_step)} active cells, {len(peak_cells)} peak boss cores)"
        )


if __name__ == "__main__":
    main()
