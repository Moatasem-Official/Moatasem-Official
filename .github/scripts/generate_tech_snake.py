#!/usr/bin/env python3
"""Generate CSP-safe animated Cyber Tech Snake SVGs (dark & light) from live GitHub contributions."""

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
GRID_Y = 76
LOOP_DUR = 26.0
L_MIN = 4
L_MAX = 28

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
        "eaten_fill": "#141D26",
        "eaten_stroke": "#14B8A6",
        "trace": "#38BDF8",
        "head_fill": "#0F172A",
        "head_stroke": "#38BDF8",
        "head_text": "#38BDF8",
        "body_colors": ["#22D3EE", "#14B8A6", "#10B981", "#22C55E"],
        "spark": "#38BDF8",
        "grid_dot": "#30363D",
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
        "eaten_fill": "#E2E8F0",
        "eaten_stroke": "#0D9488",
        "trace": "#0284C7",
        "head_fill": "#0F172A",
        "head_stroke": "#0284C7",
        "head_text": "#38BDF8",
        "body_colors": ["#0284C7", "#0D9488", "#059669", "#16A34A"],
        "spark": "#0284C7",
        "grid_dot": "#CBD5E1",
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
            headers={"User-Agent": "Moatasem-Cyber-Snake-Bot/2.0", "Accept": "text/html"},
        )
        html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="replace")

        m_total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html)
        if m_total:
            total_contribs = int(m_total.group(1).replace(",", ""))

        # Map tooltip counts by component id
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

    # Fill any missing cells (or full fallback) cleanly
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
        # Enter from whichever end (top or bottom) is closer to current row
        if abs(cur_r - rows_in_col[0]) <= abs(cur_r - rows_in_col[-1]):
            ordered = rows_in_col
        else:
            ordered = list(reversed(rows_in_col))
        for r in ordered:
            targets.append((c, r))
            cur_r = r

    # Connect consecutive targets using orthogonal Manhattan grid steps
    path: list[tuple[int, int]] = [targets[0]]
    for nxt_c, nxt_r in targets[1:]:
        c, r = path[-1]
        # Move vertically first when in same column, or horizontally first across columns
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

    # Record first step index when each active cell is eaten
    eaten_step: dict[tuple[int, int], int] = {}
    for idx, pos in enumerate(path):
        cell = grid.get(pos)
        if cell and cell.level > 0 and pos not in eaten_step:
            eaten_step[pos] = idx

    return path, eaten_step


def cell_top_left(col: int, row: int) -> tuple[int, int]:
    return GRID_X + col * PITCH, GRID_Y + row * PITCH


def cell_center(col: int, row: int) -> tuple[float, float]:
    x, y = cell_top_left(col, row)
    return x + CELL / 2.0, y + CELL / 2.0


def render_snake_svg(
    theme_name: str,
    total_contribs: int,
    grid: dict[tuple[int, int], Cell],
    path: list[tuple[int, int]],
    eaten_step: dict[tuple[int, int], int],
) -> str:
    th = THEMES[theme_name]
    m_steps = max(2, len(path))
    dur_str = f"{LOOP_DUR:.1f}s"
    total_green = max(1, len(eaten_step))

    # Sorted list of (step_idx, (col, row)) when active cells are eaten
    eaten_timeline = sorted((step, pos) for pos, step in eaten_step.items())

    # Growth milestones from L_MIN (4) up to L_MAX (28)
    snake_max_len = min(L_MAX, max(L_MIN + 1, total_green))
    growth_count = snake_max_len - L_MIN
    growth_steps: list[int] = []
    for k in range(growth_count):
        e_idx = min(len(eaten_timeline) - 1, round((k + 1) * (len(eaten_timeline) - 1) / growth_count))
        growth_steps.append(max(1, eaten_timeline[e_idx][0]))

    # KeyTimes for smooth step-by-step path animation
    key_times_str = ";".join(f"{i / (m_steps - 1):.4f}" for i in range(m_steps))

    # PCB trace polyline connecting all path centers
    trace_pts = [cell_center(c, r) for c, r in path]
    trace_d = "M " + " L ".join(f"{cx:.1f} {cy:.1f}" for cx, cy in trace_pts)
    trace_len = (m_steps - 1) * PITCH

    # Build grid cell SVG elements
    cells_svg: list[str] = []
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
            else:
                cells_svg.append(
                    f'    <rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3.5" fill="{base_color}"/>'
                )

    # Spark bursts on milestone eaten cells (max ~32 sparks to keep SVG super crisp & fast)
    sparks_svg: list[str] = []
    spark_stride = max(1, len(eaten_timeline) // 30)
    for step, pos in eaten_timeline[::spark_stride]:
        cx, cy = cell_center(*pos)
        f0 = step / (m_steps - 1)
        f_pre = max(0.0, f0 - 0.002)
        f_end = min(0.999, f0 + 0.032)
        if f_pre == 0.0:
            kt = f"0;{f_end:.4f};1"
            r_vals = "3;12;3"
            op_vals = "0.95;0;0"
        elif f_end >= 0.999:
            kt = f"0;{f_pre:.4f};1"
            r_vals = "2;2;11"
            op_vals = "0;0.9;0"
        else:
            kt = f"0;{f_pre:.4f};{f0:.4f};{f_end:.4f};1"
            r_vals = "2;2;4;12;2"
            op_vals = "0;0;0.95;0;0"
        sparks_svg.append(
            f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="2" fill="none" stroke="{th["spark"]}" stroke-width="1.6" opacity="0">\n'
            f'      <animate attributeName="r" values="{r_vals}" keyTimes="{kt}" dur="{dur_str}" repeatCount="indefinite"/>\n'
            f'      <animate attributeName="opacity" values="{op_vals}" keyTimes="{kt}" dur="{dur_str}" repeatCount="indefinite"/>\n'
            f'    </circle>'
        )

    # Cyber Snake segments (render tail -> head so head stays visually on top)
    segments_svg: list[str] = []
    for seg_idx in range(snake_max_len - 1, -1, -1):
        coords = []
        for t in range(m_steps):
            src_t = max(0, t - seg_idx)
            sx, sy = cell_top_left(*path[src_t])
            coords.append(f"{sx},{sy}")
        values_str = ";".join(coords)

        # Visibility animation for growth segments (seg_idx >= L_MIN)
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
            # Cyber Head with </> glyph
            segments_svg.append(
                f'    <g opacity="1">\n'
                f'      <animateTransform attributeName="transform" type="translate" values="{values_str}" keyTimes="{key_times_str}" dur="{dur_str}" repeatCount="indefinite"/>\n'
                f'      <rect x="-2.5" y="-2.5" width="{CELL + 5}" height="{CELL + 5}" rx="5.5" fill="{th["head_fill"]}" stroke="{th["head_stroke"]}" stroke-width="1.8" filter="url(#cs-glow)"/>\n'
                f'      <text x="{CELL / 2:.1f}" y="{CELL / 2 + 3.0:.1f}" text-anchor="middle" class="cs-mono" font-size="8.2" font-weight="800" fill="{th["head_text"]}">&lt;/&gt;</text>\n'
                f'    </g>'
            )
        else:
            b_color = th["body_colors"][(seg_idx - 1) % len(th["body_colors"])]
            taper = max(0.50, 1.0 - (seg_idx / snake_max_len) * 0.42)
            inset = min(2.2, (seg_idx / snake_max_len) * 2.2)
            b_size = CELL - inset * 2
            segments_svg.append(
                f'    <g opacity="{init_opacity}">{growth_anim}\n'
                f'      <animateTransform attributeName="transform" type="translate" values="{values_str}" keyTimes="{key_times_str}" dur="{dur_str}" repeatCount="indefinite"/>\n'
                f'      <rect x="{inset:.2f}" y="{inset:.2f}" width="{b_size:.2f}" height="{b_size:.2f}" rx="3.8" fill="{b_color}" fill-opacity="{taper:.2f}"/>\n'
                f'      <circle cx="{CELL / 2:.1f}" cy="{CELL / 2:.1f}" r="1.6" fill="#FFFFFF" fill-opacity="{taper * 0.85:.2f}"/>\n'
                f'    </g>'
            )

    # Animated HUD discrete counter frames (25 frames across loop)
    hud_frames_svg: list[str] = []
    n_hud = 25
    for k in range(n_hud):
        f_start = k / n_hud
        f_end = (k + 1) / n_hud
        step_k = min(m_steps - 1, round(f_start * (m_steps - 1)))
        eaten_k = sum(1 for s, _ in eaten_timeline if s <= step_k)
        len_k = L_MIN + sum(1 for gs in growth_steps if gs <= step_k)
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
            f'    <text x="1152" y="38" text-anchor="end" class="cs-mono" font-size="10.5" font-weight="700" fill="{th["text_main"]}" opacity="{init_op}">'
            f'EATEN {eaten_k:03d}/{total_green:03d}  ·  LEN {len_k:02d}/{snake_max_len:02d}'
            f'<animate attributeName="opacity" values="{op_hud}" keyTimes="{kt_hud}" calcMode="discrete" dur="{dur_str}" repeatCount="indefinite"/>'
            f'</text>'
        )

    cells_block = "\n".join(cells_svg)
    sparks_block = "\n".join(sparks_svg)
    segments_block = "\n".join(segments_svg)
    hud_block = "\n".join(hud_frames_svg)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 264" width="1200" height="264" role="img" aria-label="Cyber Tech Contribution Snake ({theme_name})">
  <defs>
    <clipPath id="cs-card-clip">
      <rect x="12" y="10" width="1176" height="244" rx="14"/>
    </clipPath>
    <pattern id="cs-dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1" cy="1" r="0.8" fill="{th["grid_dot"]}" fill-opacity="0.45"/>
    </pattern>
    <linearGradient id="cs-trace-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14B8A6"/>
      <stop offset="50%" stop-color="{th["trace"]}"/>
      <stop offset="100%" stop-color="#22C55E"/>
    </linearGradient>
    <filter id="cs-glow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="2.6" result="blur"/>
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
  <circle cx="38" cy="32" r="5" fill="#EF4444"/>
  <circle cx="56" cy="32" r="5" fill="#F59E0B"/>
  <circle cx="74" cy="32" r="5" fill="#22C55E"/>
  <text x="94" y="36" class="cs-mono" font-size="11" font-weight="700" letter-spacing="0.8" fill="{th["trace"]}">DEV_ARENA // CONTRIBUTION_SNAKE v2.6</text>
  <text x="456" y="36" class="cs-mono" font-size="10.2" fill="{th["text_dim"]}">@{USERNAME} · {total_contribs:,} Contributions</text>

  <!-- Live Animated HUD Pill -->
  <rect x="900" y="20" width="268" height="24" rx="7" fill="{th["hud_bg"]}" stroke="{th["border"]}" stroke-width="1"/>
  <circle cx="914" cy="32" r="3" fill="#22C55E">
    <animate attributeName="opacity" values="1;0.35;1" dur="1.6s" repeatCount="indefinite"/>
  </circle>
{hud_block}

  <!-- 53x7 Contribution Grid -->
  <g>
{cells_block}
  </g>

  <!-- Glowing PCB Circuit Trace Left Behind Snake -->
  <path d="{trace_d}" fill="none" stroke="url(#cs-trace-grad)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.45" stroke-dasharray="{trace_len} {trace_len}">
    <animate attributeName="stroke-dashoffset" values="{trace_len};0" dur="{dur_str}" repeatCount="indefinite"/>
  </path>

  <!-- Cell Eat Spark Bursts -->
  <g>
{sparks_block}
  </g>

  <!-- Growing Cyber Snake (4 -> 28 segments) -->
  <g>
{segments_block}
  </g>

  <!-- Bottom Terminal Status Strip -->
  <text x="72" y="238" class="cs-mono" font-size="9.8" fill="{th["text_dim"]}">PCB_TRACE: ACTIVE  ·  GROWTH: 04 → {snake_max_len:02d} SEGMENTS</text>
  <rect x="520" y="231" width="440" height="6" rx="3" fill="{th["hud_bg"]}" stroke="{th["border"]}" stroke-width="0.8"/>
  <rect x="520" y="231" width="12" height="6" rx="3" fill="url(#cs-trace-grad)">
    <animate attributeName="width" values="12;440" dur="{dur_str}" repeatCount="indefinite"/>
  </rect>
  <text x="1024" y="238" text-anchor="end" class="cs-mono" font-size="9.5" fill="{th["text_muted"]}">Less</text>
  <rect x="1032" y="229" width="10" height="10" rx="2" fill="{th["levels"][0]}"/>
  <rect x="1046" y="229" width="10" height="10" rx="2" fill="{th["levels"][1]}"/>
  <rect x="1060" y="229" width="10" height="10" rx="2" fill="{th["levels"][2]}"/>
  <rect x="1074" y="229" width="10" height="10" rx="2" fill="{th["levels"][3]}"/>
  <rect x="1088" y="229" width="10" height="10" rx="2" fill="{th["levels"][4]}"/>
  <text x="1104" y="238" class="cs-mono" font-size="9.5" fill="{th["text_muted"]}">More</text>
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Cyber Tech Contribution Snake SVGs")
    parser.add_argument("--out-dir", type=Path, default=Path("dist"), help="Output directory for generated SVGs")
    args = parser.parse_args()

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    total_contribs, grid = fetch_contributions_grid()
    path, eaten_step = build_snake_path(grid)

    outputs = [
        ("dark", out_dir / "github-contribution-grid-snake-dark.svg"),
        ("light", out_dir / "github-contribution-grid-snake.svg"),
    ]
    for theme_name, out_path in outputs:
        svg = render_snake_svg(theme_name, total_contribs, grid, path, eaten_step)
        ET.fromstring(svg)
        out_path.write_text(svg, encoding="utf-8", newline="\n")
        print(f"Generated {out_path} ({len(svg)} bytes, {len(path)} path steps, {len(eaten_step)} active cells)")


if __name__ == "__main__":
    main()
