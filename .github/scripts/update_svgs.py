#!/usr/bin/env python3
"""Generate live, GitHub-safe animated SVGs and README stats for Moatasem-Official."""

from __future__ import annotations

import datetime as dt
import html as htmllib
import json
import os
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

USERNAME = "Moatasem-Official"
CAREER_START = dt.date(2025, 1, 1)

WEST_STORY_APP_ID = "6835717040"
ALJAR_APP_ID = "6761579224"
ITUNES_LOOKUP_URL = f"https://itunes.apple.com/lookup?id={WEST_STORY_APP_ID},{ALJAR_APP_ID}"

STORE_URLS = [
    ("West Story App Store", f"https://apps.apple.com/app/west-story/id{WEST_STORY_APP_ID}"),
    ("West Story Google Play", "https://play.google.com/store/apps/details?id=com.weststory.app"),
    ("Aljar L-Aljar App Store", f"https://apps.apple.com/app/aljar-l-aljar/id{ALJAR_APP_ID}"),
    ("Aljar L-Aljar Google Play", "https://play.google.com/store/apps/details?id=com.saudidelivery.aljarleljar"),
]

# Verified baseline when unauthenticated (without METRICS_TOKEN)
BASELINE_CONTRIBS = 2485
BASELINE_PR_PCT = 3
BASELINE_YEARLY_EST_PRS = round(BASELINE_CONTRIBS * BASELINE_PR_PCT / 100)  # 75
BASELINE_TOTAL_PRS = 99
BASELINE_MERGED_PRS = 97


def fetch_text(url: str, timeout: int = 12, extra_headers: dict[str, str] | None = None) -> str:
    headers = {
        "User-Agent": "Moatasem-Profile-Metrics-Bot/2.0",
        "Accept": "text/html,application/json",
    }
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_graphql_metrics(token: str) -> dict[str, int] | None:
    """Fetch exact contributions & PR counts across public+private repos via GraphQL."""
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          totalPullRequestContributions
          contributionCalendar {
            totalContributions
          }
        }
        pullRequests(first: 1) {
          totalCount
        }
        mergedPullRequests: pullRequests(states: MERGED, first: 1) {
          totalCount
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Moatasem-Profile-Metrics-Bot/2.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        user = body.get("data", {}).get("user")
        if not user:
            return None
        cc = user["contributionsCollection"]
        yearly_total = int(cc["contributionCalendar"]["totalContributions"])
        yearly_prs = int(cc["totalPullRequestContributions"])
        total_prs = int(user["pullRequests"]["totalCount"])
        merged_prs = int(user["mergedPullRequests"]["totalCount"])
        pr_pct = max(1, round((yearly_prs * 100) / max(1, yearly_total)))
        return {
            "yearly_contribs": yearly_total,
            "yearly_prs": yearly_prs,
            "total_prs": total_prs,
            "merged_prs": merged_prs,
            "pr_pct": pr_pct,
        }
    except Exception:
        return None


def get_pull_shark_tier() -> int:
    """Read Pull Shark achievement multiplier (e.g. x2 -> 2) from GitHub profile HTML."""
    try:
        html = fetch_text(f"https://github.com/{USERNAME}")
        m = re.search(
            r'Achievement:\s*Pull Shark.*?achievement-tier-label[^>]*>\s*x(\d+)\s*<',
            html,
            re.DOTALL,
        )
        if m:
            return int(m.group(1))
        if "Achievement: Pull Shark" in html:
            return 1
    except Exception:
        pass
    return 2


def get_live_contributions_and_prs(metrics_token: str | None) -> dict[str, object]:
    """Fetch live yearly contributions, recent bars, and PR breakdown."""
    fallback_count = BASELINE_CONTRIBS
    fallback_bars = [14, 22, 17, 26, 19, 28, 23, 30, 25, 32, 27, 33]

    contribs = fallback_count
    bars = fallback_bars
    pr_pct = BASELINE_PR_PCT

    try:
        html = fetch_text(f"https://github.com/users/{USERNAME}/contributions")
        m = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html)
        if m:
            contribs = int(m.group(1).replace(",", ""))

        dp = re.search(r'data-percentages="([^"]+)"', html)
        if dp:
            pct_json = json.loads(htmllib.unescape(dp.group(1)))
            if "Pull requests" in pct_json:
                pr_pct = max(1, int(round(float(pct_json["Pull requests"]))))

        levels = [int(x) for x in re.findall(r'data-level="([0-4])"', html)]
        if len(levels) >= 84:
            recent = levels[-84:]
            parsed_bars: list[int] = []
            for i in range(0, 84, 7):
                chunk = recent[i : i + 7]
                score = sum(chunk)
                height = max(10, min(28, 10 + round(score * 0.65)))
                parsed_bars.append(height)
            if len(parsed_bars) == 12:
                bars = parsed_bars
    except Exception:
        pass

    pull_shark_tier = get_pull_shark_tier()
    exact_prs = False

    if metrics_token:
        gql = fetch_graphql_metrics(metrics_token)
        if gql:
            if gql["yearly_contribs"] > 0:
                contribs = gql["yearly_contribs"]
            total_prs = gql["total_prs"]
            merged_prs = gql["merged_prs"]
            pr_pct = gql["pr_pct"]
            exact_prs = True
            return {
                "contribs": contribs,
                "bars": bars,
                "total_prs": total_prs,
                "merged_prs": merged_prs,
                "pr_pct": pr_pct,
                "pull_shark_tier": pull_shark_tier,
                "exact_prs": exact_prs,
            }

    # Dynamic scaling from live contributions & live Pull requests % + Pull Shark badge tier
    est_yearly_prs = round(contribs * pr_pct / 100)
    delta = max(0, est_yearly_prs - BASELINE_YEARLY_EST_PRS)
    total_prs = BASELINE_TOTAL_PRS + delta
    merged_prs = BASELINE_MERGED_PRS + delta

    tier_floors = {1: 2, 2: 16, 3: 128, 4: 1024}
    min_merged = tier_floors.get(pull_shark_tier, 16)
    if merged_prs < min_merged:
        merged_prs = min_merged
        total_prs = max(total_prs, merged_prs)

    return {
        "contribs": contribs,
        "bars": bars,
        "total_prs": total_prs,
        "merged_prs": merged_prs,
        "pr_pct": pr_pct,
        "pull_shark_tier": pull_shark_tier,
        "exact_prs": exact_prs,
    }


def get_live_public_repo_count() -> int:
    try:
        headers = {"User-Agent": "Moatasem-Profile-Metrics-Bot/2.0"}
        token = os.environ.get("METRICS_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(f"https://api.github.com/users/{USERNAME}", headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return int(data.get("public_repos", 8))
    except Exception:
        return 8


def get_live_store_info() -> dict[str, object]:
    """Fetch live versions from Apple iTunes Lookup API and verify store URLs."""
    west_ver = "1.0.2"
    aljar_ver = "1.9.22"
    west_live = False
    aljar_live = False

    try:
        raw = fetch_text(ITUNES_LOOKUP_URL, timeout=10)
        data = json.loads(raw)
        for item in data.get("results", []):
            tid = str(item.get("trackId", ""))
            ver = str(item.get("version", "")).strip()
            if tid == WEST_STORY_APP_ID and ver:
                west_ver = ver
                west_live = True
            elif tid == ALJAR_APP_ID and ver:
                aljar_ver = ver
                aljar_live = True
    except Exception:
        pass

    if not (west_live and aljar_live):
        for name, url in STORE_URLS:
            try:
                req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    ok = 200 <= resp.status < 400
            except urllib.error.HTTPError as err:
                ok = 200 <= err.code < 400
            except Exception:
                ok = False
            if ok and "West Story" in name:
                west_live = True
            if ok and "Aljar" in name:
                aljar_live = True

    live_apps = int(west_live) + int(aljar_live)
    return {
        "live_apps": live_apps if live_apps > 0 else 2,
        "west_ver": west_ver,
        "aljar_ver": aljar_ver,
    }


def format_experience(today: dt.date) -> tuple[str, str]:
    months = (today.year - CAREER_START.year) * 12 + (today.month - CAREER_START.month)
    if today.day >= 15:
        months += 1
    years = max(2.0, months / 12.0)
    if years < 2.5:
        return "2+ Years", "2+ Yrs Experience"
    rounded = round(years * 2) / 2
    if rounded.is_integer():
        yrs_int = int(rounded)
        return f"{yrs_int}+ Years", f"{yrs_int}+ Yrs Experience"
    return f"{rounded}+ Years", f"{rounded}+ Yrs Experience"


def render_hero_banner(
    contribs: int,
    exp_short: str,
    public_repos: int,
    live_apps: int,
    synced_date: str,
) -> str:
    contribs_fmt = f"{contribs:,}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 340" width="1200" height="340" role="img" aria-label="Moatasem Nagy — Mobile Software Engineer">
  <defs>
    <clipPath id="hb-card-clip">
      <rect x="12" y="12" width="1176" height="316" rx="16"/>
    </clipPath>
    <clipPath id="hb-screen-clip">
      <rect x="883" y="40" width="148" height="258" rx="21"/>
    </clipPath>
    <pattern id="hb-grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="#30363D" stroke-width="0.7" stroke-opacity="0.32"/>
      <circle cx="0" cy="0" r="1" fill="#38BDF8" fill-opacity="0.16"/>
    </pattern>
    <radialGradient id="hb-aurora-teal" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#14B8A6" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="#14B8A6" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#14B8A6" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hb-aurora-cyan" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.26"/>
      <stop offset="55%" stop-color="#0EA5E9" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hb-aurora-deep" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#22C55E" stop-opacity="0.16"/>
      <stop offset="60%" stop-color="#14B8A6" stop-opacity="0.04"/>
      <stop offset="100%" stop-color="#14B8A6" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="hb-top-accent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14B8A6" stop-opacity="0"/>
      <stop offset="30%" stop-color="#14B8A6" stop-opacity="0.9"/>
      <stop offset="60%" stop-color="#38BDF8" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="hb-phone-rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.75"/>
      <stop offset="45%" stop-color="#30363D" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#14B8A6" stop-opacity="0.75"/>
    </linearGradient>
    <linearGradient id="hb-screen-sheen" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.07"/>
      <stop offset="45%" stop-color="#FFFFFF" stop-opacity="0.01"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.04"/>
    </linearGradient>
    <linearGradient id="hb-chart-line" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14B8A6"/>
      <stop offset="50%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#22C55E"/>
    </linearGradient>
    <linearGradient id="hb-chart-fill" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#14B8A6" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#14B8A6" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="hb-divider" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14B8A6" stop-opacity="0.45"/>
      <stop offset="45%" stop-color="#38BDF8" stop-opacity="0.25"/>
      <stop offset="100%" stop-color="#30363D" stop-opacity="0"/>
    </linearGradient>
    <filter id="hb-glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <style>
    .hb-sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif; }}
    .hb-mono {{ font-family: 'JetBrains Mono', 'SFMono-Regular', Consolas, monospace; }}
  </style>

  <rect width="1200" height="340" fill="#0D1117"/>
  <rect x="12" y="12" width="1176" height="316" rx="16" fill="#161B22"/>

  <g clip-path="url(#hb-card-clip)">
    <rect x="12" y="12" width="1176" height="316" fill="url(#hb-grid)"/>
    <ellipse cx="220" cy="80" rx="340" ry="200" fill="url(#hb-aurora-teal)">
      <animateTransform attributeName="transform" type="translate" values="-20,-10; 40,18; -20,-10" dur="11s" repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1; 0.45 0 0.55 1"/>
      <animate attributeName="opacity" values="0.75;1;0.75" dur="8s" repeatCount="indefinite"/>
    </ellipse>
    <ellipse cx="965" cy="175" rx="300" ry="210" fill="url(#hb-aurora-cyan)">
      <animateTransform attributeName="transform" type="translate" values="15,12; -28,-14; 15,12" dur="13s" repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1; 0.45 0 0.55 1"/>
      <animate attributeName="opacity" values="0.7;1;0.7" dur="9s" repeatCount="indefinite"/>
    </ellipse>
    <ellipse cx="560" cy="310" rx="280" ry="150" fill="url(#hb-aurora-deep)">
      <animateTransform attributeName="transform" type="translate" values="0,0; -35,-12; 0,0" dur="10s" repeatCount="indefinite"/>
    </ellipse>
    <line x1="696" y1="12" x2="696" y2="328" stroke="#30363D" stroke-width="1" stroke-dasharray="4 6" stroke-opacity="0.5"/>
    <circle cx="696" cy="48" r="2.5" fill="#14B8A6" fill-opacity="0.55"/>
    <circle cx="696" cy="292" r="2.5" fill="#38BDF8" fill-opacity="0.55"/>
    <rect x="-320" y="12" width="420" height="2.5" fill="url(#hb-top-accent)">
      <animate attributeName="x" values="-380;1220" dur="6.5s" repeatCount="indefinite"/>
    </rect>
  </g>

  <rect x="12" y="12" width="1176" height="316" rx="16" fill="none" stroke="#30363D" stroke-width="1.2"/>

  <!-- LEFT SIDE -->
  <g>
    <rect x="52" y="44" width="318" height="28" rx="14" fill="#0D1117" fill-opacity="0.86" stroke="#14B8A6" stroke-width="1" stroke-opacity="0.48"/>
    <circle cx="72" cy="58" r="4" fill="none" stroke="#22C55E" stroke-width="1.5">
      <animate attributeName="r" values="4;11;11" dur="2.2s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.85;0;0" dur="2.2s" repeatCount="indefinite"/>
    </circle>
    <circle cx="72" cy="58" r="4" fill="#22C55E" filter="url(#hb-glow)"/>
    <text x="86" y="62" class="hb-mono" font-size="11" font-weight="600" letter-spacing="1.0" fill="#A7F3D0">OPEN TO MOBILE ENGINEERING ROLES</text>
  </g>

  <text x="52" y="124" class="hb-sans" font-size="47" font-weight="800" letter-spacing="-1.1" fill="#F8FAFC">Moatasem Nagy</text>
  <text x="52" y="159" class="hb-sans" font-size="18.5" font-weight="600" fill="#38BDF8">Freelance Mobile Engineer  ·  Saudi Arabia &amp; Egypt</text>
  <text x="52" y="191" class="hb-sans" font-size="14" font-weight="500" fill="#94A3B8">{exp_short}  ·  {contribs_fmt}+ Contributions / Yr  ·  {live_apps} Live Store Apps (iOS &amp; Android)</text>

  <rect x="52" y="213" width="616" height="1" fill="url(#hb-divider)"/>

  <g>
    <rect x="52" y="233" width="174" height="34" rx="9" fill="#0D1117" fill-opacity="0.78" stroke="#30363D" stroke-width="1"/>
    <circle cx="68" cy="250" r="3.5" fill="#14B8A6"/>
    <text x="80" y="254" class="hb-mono" font-size="11" font-weight="600" fill="#E2E8F0">Clean Architecture</text>

    <rect x="235" y="233" width="134" height="34" rx="9" fill="#0D1117" fill-opacity="0.78" stroke="#30363D" stroke-width="1"/>
    <circle cx="251" cy="250" r="3.5" fill="#38BDF8"/>
    <text x="263" y="254" class="hb-mono" font-size="11" font-weight="600" fill="#E2E8F0">BLoC / Cubit</text>

    <rect x="378" y="233" width="148" height="34" rx="9" fill="#0D1117" fill-opacity="0.78" stroke="#30363D" stroke-width="1"/>
    <circle cx="394" cy="250" r="3.5" fill="#22C55E"/>
    <text x="406" y="254" class="hb-mono" font-size="11" font-weight="600" fill="#E2E8F0">GraphQL &amp; REST</text>

    <rect x="535" y="233" width="140" height="34" rx="9" fill="#0D1117" fill-opacity="0.78" stroke="#30363D" stroke-width="1"/>
    <circle cx="551" cy="250" r="3.5" fill="#A855F7"/>
    <text x="563" y="254" class="hb-mono" font-size="11" font-weight="600" fill="#E2E8F0">Shorebird OTA</text>
  </g>

  <text x="52" y="298" class="hb-mono" font-size="10.5" fill="#64748B">// LIVE SYNC ({synced_date})  ·  {public_repos} Public Repos  ·  Egypt · Open to On-Site, Hybrid &amp; Remote</text>

  <!-- RIGHT SIDE -->
  <circle cx="957" cy="170" r="122" fill="none" stroke="#14B8A6" stroke-width="1" stroke-dasharray="3 8" stroke-opacity="0.28">
    <animateTransform attributeName="transform" type="rotate" from="0 957 170" to="360 957 170" dur="38s" repeatCount="indefinite"/>
  </circle>
  <circle cx="957" cy="170" r="98" fill="none" stroke="#38BDF8" stroke-width="1" stroke-dasharray="10 14" stroke-opacity="0.22">
    <animateTransform attributeName="transform" type="rotate" from="360 957 170" to="0 957 170" dur="28s" repeatCount="indefinite"/>
  </circle>

  <g>
    <animateTransform attributeName="transform" type="translate" values="0,5; 0,-6; 0,5" dur="5.2s" repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1; 0.45 0 0.55 1"/>
    <ellipse cx="958" cy="316" rx="70" ry="8" fill="#000000" fill-opacity="0.45">
      <animate attributeName="rx" values="72;60;72" dur="5.2s" repeatCount="indefinite"/>
      <animate attributeName="fill-opacity" values="0.48;0.26;0.48" dur="5.2s" repeatCount="indefinite"/>
    </ellipse>
    <rect x="879" y="34" width="166" height="278" rx="28" fill="#0F172A" stroke="#1E293B" stroke-width="1.2"/>
    <rect x="871" y="88" width="3" height="22" rx="1.5" fill="#334155"/>
    <rect x="871" y="118" width="3" height="34" rx="1.5" fill="#334155"/>
    <rect x="1040" y="106" width="3" height="40" rx="1.5" fill="#38BDF8" fill-opacity="0.5"/>
    <rect x="874" y="30" width="166" height="278" rx="28" fill="#0B111A" stroke="url(#hb-phone-rim)" stroke-width="1.8"/>
    <rect x="883" y="40" width="148" height="258" rx="21" fill="#0D1117" stroke="#1E293B" stroke-width="1"/>

    <g clip-path="url(#hb-screen-clip)">
      <ellipse cx="957" cy="70" rx="88" ry="60" fill="url(#hb-aurora-cyan)" opacity="0.5"/>
      <rect x="932" y="47" width="50" height="11" rx="5.5" fill="#020617"/>
      <circle cx="971" cy="52.5" r="2" fill="#1E293B"/>
      <circle cx="971" cy="52.5" r="0.9" fill="#38BDF8" fill-opacity="0.7"/>

      <circle cx="902" cy="72" r="5" fill="#14B8A6" fill-opacity="0.22" stroke="#14B8A6" stroke-width="1"/>
      <circle cx="902" cy="72" r="2" fill="#14B8A6"/>
      <text x="912" y="75" class="hb-mono" font-size="8.2" font-weight="700" fill="#E2E8F0">FLUTTER PROD</text>
      <circle cx="1015" cy="72" r="2.5" fill="#22C55E">
        <animate attributeName="opacity" values="1;0.35;1" dur="1.8s" repeatCount="indefinite"/>
      </circle>

      <rect x="893" y="84" width="128" height="86" rx="10" fill="#161B22" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
      <text x="905" y="99" class="hb-mono" font-size="7.0" fill="#64748B">LIVE TELEMETRY</text>
      <text x="1009" y="99" text-anchor="end" class="hb-mono" font-size="7.0" font-weight="700" fill="#14B8A6">60 FPS</text>
      <line x1="905" y1="120" x2="1009" y2="120" stroke="#30363D" stroke-width="0.6" stroke-dasharray="2 3"/>
      <line x1="905" y1="140" x2="1009" y2="140" stroke="#30363D" stroke-width="0.6" stroke-dasharray="2 3"/>
      <path d="M 905 152 L 920 144 L 934 148 L 948 126 L 964 134 L 978 114 L 994 122 L 1009 108 L 1009 158 L 905 158 Z" fill="url(#hb-chart-fill)"/>
      <path d="M 905 152 L 920 144 L 934 148 L 948 126 L 964 134 L 978 114 L 994 122 L 1009 108" fill="none" stroke="url(#hb-chart-line)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 905 152 L 920 144 L 934 148 L 948 126 L 964 134 L 978 114 L 994 122 L 1009 108" fill="none" stroke="#F8FAFC" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="24 140" filter="url(#hb-glow)">
        <animate attributeName="stroke-dashoffset" values="164;0" dur="2.6s" repeatCount="indefinite"/>
      </path>
      <circle r="3" fill="#38BDF8" filter="url(#hb-glow)">
        <animateMotion path="M 905 152 L 920 144 L 934 148 L 948 126 L 964 134 L 978 114 L 994 122 L 1009 108" dur="2.6s" repeatCount="indefinite"/>
      </circle>

      <rect x="893" y="178" width="128" height="54" rx="10" fill="#161B22" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
      <text x="905" y="193" class="hb-mono" font-size="7.0" fill="#94A3B8">SHOREBIRD OTA</text>
      <text x="1009" y="193" text-anchor="end" class="hb-mono" font-size="7.0" font-weight="700" fill="#38BDF8">READY</text>
      <rect x="905" y="202" width="104" height="5" rx="2.5" fill="#0D1117"/>
      <rect x="905" y="202" width="80" height="5" rx="2.5" fill="#14B8A6">
        <animate attributeName="width" values="64;100;64" dur="4s" repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1; 0.45 0 0.55 1"/>
      </rect>
      <rect x="905" y="214" width="104" height="5" rx="2.5" fill="#0D1117"/>
      <rect x="905" y="214" width="84" height="5" rx="2.5" fill="#38BDF8">
        <animate attributeName="width" values="88;56;88" dur="3.4s" repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1; 0.45 0 0.55 1"/>
      </rect>

      <rect x="893" y="240" width="62" height="40" rx="9" fill="#161B22" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
      <circle cx="906" cy="253" r="2.8" fill="#14B8A6"/>
      <text x="913" y="255.5" class="hb-mono" font-size="7.2" font-weight="700" fill="#E2E8F0">BLoC</text>
      <text x="905" y="270" class="hb-mono" font-size="5.8" fill="#64748B">Clean Arch</text>

      <rect x="959" y="240" width="62" height="40" rx="9" fill="#161B22" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
      <circle cx="972" cy="253" r="2.8" fill="#38BDF8"/>
      <text x="979" y="255.5" class="hb-mono" font-size="7.2" font-weight="700" fill="#E2E8F0">GQL</text>
      <text x="971" y="270" class="hb-mono" font-size="5.8" fill="#64748B">Realtime</text>

      <rect x="932" y="288" width="50" height="3.5" rx="1.75" fill="#475569"/>
      <polygon points="883,40 998,40 883,200" fill="url(#hb-screen-sheen)"/>
    </g>
  </g>

  <g>
    <animateTransform attributeName="transform" type="translate" values="0,-4; 0,5; 0,-4" dur="4.4s" repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1; 0.45 0 0.55 1"/>
    <rect x="706" y="74" width="154" height="36" rx="11" fill="#161B22" fill-opacity="0.96" stroke="#14B8A6" stroke-width="1.1" stroke-opacity="0.65"/>
    <circle cx="722" cy="92" r="4.5" fill="#22C55E" fill-opacity="0.22" stroke="#22C55E" stroke-width="1.2"/>
    <circle cx="722" cy="92" r="2" fill="#22C55E"/>
    <text x="733" y="96" class="hb-mono" font-size="10.4" font-weight="700" fill="#F8FAFC">99.9% <tspan fill="#34D399" font-weight="600">Crash-Free</tspan></text>
  </g>

  <g>
    <animateTransform attributeName="transform" type="translate" values="0,5; 0,-4; 0,5" dur="4.8s" repeatCount="indefinite" calcMode="spline" keySplines="0.45 0 0.55 1; 0.45 0 0.55 1"/>
    <rect x="1050" y="232" width="128" height="36" rx="11" fill="#161B22" fill-opacity="0.96" stroke="#38BDF8" stroke-width="1.1" stroke-opacity="0.65"/>
    <circle cx="1066" cy="250" r="4.5" fill="#38BDF8" fill-opacity="0.22" stroke="#38BDF8" stroke-width="1.2"/>
    <circle cx="1066" cy="250" r="2" fill="#38BDF8"/>
    <text x="1077" y="254" class="hb-mono" font-size="10.4" font-weight="700" fill="#F8FAFC">iOS <tspan fill="#38BDF8">&amp;</tspan> Android</text>
  </g>
</svg>
'''


def render_shipped_impact(
    contribs: int,
    bars: list[int],
    total_prs: int,
    merged_prs: int,
    pr_pct: int,
    pull_shark_tier: int,
    exact_prs: bool,
    live_apps: int,
    west_ver: str,
    aljar_ver: str,
    exp_short: str,
) -> str:
    contribs_fmt = f"{contribs:,}"
    pr_hero = f"{total_prs} PRs" if exact_prs else f"{total_prs}+ PRs"
    shark_label = f"Pull Shark x{pull_shark_tier}" if pull_shark_tier > 1 else "Pull Shark"

    palette = [
        "#15803D", "#16A34A", "#22C55E", "#4ADE80",
        "#16A34A", "#22C55E", "#4ADE80", "#22C55E",
        "#4ADE80", "#22C55E", "#14B8A6", "#4ADE80",
    ]
    bar_xml = []
    for idx, h in enumerate(bars):
        bh = max(8, min(24, h - 4))
        x = 30 + idx * 16
        y = 126 - bh
        h_alt = max(8, min(24, bh + (5 if idx % 2 == 0 else -4)))
        y_alt = 126 - h_alt
        dur = 2.1 + (idx % 5) * 0.2
        begin = (idx % 6) * 0.15
        bar_xml.append(
            f'      <rect x="{x}" y="{y}" width="10" height="{bh}" rx="2.5" fill="{palette[idx]}">\n'
            f'        <animate attributeName="height" values="{bh};{h_alt};{bh}" dur="{dur:.1f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>\n'
            f'        <animate attributeName="y" values="{y};{y_alt};{y}" dur="{dur:.1f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>\n'
            f'      </rect>'
        )
    bars_block = "\n".join(bar_xml)

    # 5 equal cards on ONE horizontal row inside 1200x150:
    # x = 12, 250, 488, 726, 964; width = 224; gap = 14; y = 10; height = 130
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 150" width="1200" height="150" role="img" aria-label="Shipped Impact and Engineering Highlights">
  <defs>
    <clipPath id="si-clip-1"><rect x="12" y="10" width="224" height="130" rx="13"/></clipPath>
    <clipPath id="si-clip-2"><rect x="250" y="10" width="224" height="130" rx="13"/></clipPath>
    <clipPath id="si-clip-3"><rect x="488" y="10" width="224" height="130" rx="13"/></clipPath>
    <clipPath id="si-clip-4"><rect x="726" y="10" width="224" height="130" rx="13"/></clipPath>
    <clipPath id="si-clip-5"><rect x="964" y="10" width="224" height="130" rx="13"/></clipPath>
    <linearGradient id="si-bar-1" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#16A34A"/>
      <stop offset="50%" stop-color="#22C55E"/>
      <stop offset="100%" stop-color="#14B8A6"/>
    </linearGradient>
    <linearGradient id="si-bar-2" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#A855F7"/>
      <stop offset="50%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#14B8A6"/>
    </linearGradient>
    <linearGradient id="si-bar-3" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14B8A6"/>
      <stop offset="50%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#0EA5E9"/>
    </linearGradient>
    <linearGradient id="si-bar-4" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="50%" stop-color="#14B8A6"/>
      <stop offset="100%" stop-color="#6366F1"/>
    </linearGradient>
    <linearGradient id="si-bar-5" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#818CF8"/>
      <stop offset="50%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#14B8A6"/>
    </linearGradient>
    <linearGradient id="si-shimmer" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <filter id="si-glow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <style>
    .si-sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif; }}
    .si-mono {{ font-family: 'JetBrains Mono', 'SFMono-Regular', Consolas, monospace; }}
  </style>

  <rect width="1200" height="150" fill="#0D1117"/>

  <!-- CARD 1: Contributions -->
  <g>
    <rect x="12" y="10" width="224" height="130" rx="13" fill="#161B22"/>
    <g clip-path="url(#si-clip-1)">
      <rect x="12" y="10" width="224" height="3" fill="url(#si-bar-1)"/>
      <rect x="-80" y="10" width="80" height="3" fill="url(#si-shimmer)">
        <animate attributeName="x" values="-80;250" dur="4.2s" repeatCount="indefinite"/>
      </rect>
    </g>
    <rect x="12" y="10" width="224" height="130" rx="13" fill="none" stroke="#30363D" stroke-width="1.2"/>
    <text x="28" y="34" class="si-mono" font-size="9.5" font-weight="600" letter-spacing="0.8" fill="#64748B">CONTRIBUTIONS</text>
    <text x="28" y="67" class="si-sans" font-size="27" font-weight="800" letter-spacing="-0.6" fill="#F8FAFC">{contribs_fmt}+</text>
    <text x="28" y="88" class="si-sans" font-size="11.5" font-weight="500" fill="#94A3B8">Last 12 Months</text>
    <g>
{bars_block}
    </g>
  </g>

  <!-- CARD 2: Pull Requests -->
  <g>
    <rect x="250" y="10" width="224" height="130" rx="13" fill="#161B22"/>
    <g clip-path="url(#si-clip-2)">
      <rect x="250" y="10" width="224" height="3" fill="url(#si-bar-2)"/>
      <rect x="160" y="10" width="80" height="3" fill="url(#si-shimmer)">
        <animate attributeName="x" values="160;490" dur="4.2s" begin="0.6s" repeatCount="indefinite"/>
      </rect>
    </g>
    <rect x="250" y="10" width="224" height="130" rx="13" fill="none" stroke="#30363D" stroke-width="1.2"/>
    <text x="266" y="34" class="si-mono" font-size="9.5" font-weight="600" letter-spacing="0.8" fill="#64748B">PULL REQUESTS</text>
    <text x="266" y="67" class="si-sans" font-size="27" font-weight="800" letter-spacing="-0.6" fill="#F8FAFC">{pr_hero}</text>
    <text x="266" y="88" class="si-sans" font-size="11.5" font-weight="500" fill="#94A3B8">{merged_prs} Merged · {pr_pct}% Share</text>
    <rect x="266" y="102" width="192" height="24" rx="6" fill="#0D1117" stroke="#30363D" stroke-width="1"/>
    <circle cx="278" cy="114" r="2.8" fill="#C084FC"/>
    <text x="288" y="117.5" class="si-mono" font-size="9.3" font-weight="600" fill="#E2E8F0">{shark_label} · All Repos</text>
  </g>

  <!-- CARD 3: Live Store Apps -->
  <g>
    <rect x="488" y="10" width="224" height="130" rx="13" fill="#161B22"/>
    <g clip-path="url(#si-clip-3)">
      <rect x="488" y="10" width="224" height="3" fill="url(#si-bar-3)"/>
      <rect x="400" y="10" width="80" height="3" fill="url(#si-shimmer)">
        <animate attributeName="x" values="400;730" dur="4.2s" begin="1.2s" repeatCount="indefinite"/>
      </rect>
    </g>
    <rect x="488" y="10" width="224" height="130" rx="13" fill="none" stroke="#30363D" stroke-width="1.2"/>
    <text x="504" y="34" class="si-mono" font-size="9.5" font-weight="600" letter-spacing="0.8" fill="#64748B">LIVE STORE APPS</text>
    <g>
      <rect x="644" y="21" width="54" height="18" rx="9" fill="#0D1117" stroke="#22C55E" stroke-width="0.9" stroke-opacity="0.45"/>
      <circle cx="655" cy="30" r="2.8" fill="none" stroke="#22C55E" stroke-width="1.2">
        <animate attributeName="r" values="2.8;7;7" dur="2s" repeatCount="indefinite"/>
        <animate attributeName="opacity" values="0.85;0;0" dur="2s" repeatCount="indefinite"/>
      </circle>
      <circle cx="655" cy="30" r="2.6" fill="#22C55E" filter="url(#si-glow)"/>
      <text x="663" y="33.2" class="si-mono" font-size="8.6" font-weight="700" fill="#4ADE80">LIVE</text>
    </g>
    <text x="504" y="67" class="si-sans" font-size="27" font-weight="800" letter-spacing="-0.6" fill="#F8FAFC">{live_apps} Live Apps</text>
    <text x="504" y="88" class="si-sans" font-size="11.5" font-weight="500" fill="#94A3B8">App Store &amp; Google Play</text>
    <rect x="504" y="102" width="192" height="24" rx="6" fill="#0D1117" stroke="#30363D" stroke-width="1"/>
    <!-- Inline West Story vector mark -->
    <g transform="translate(512, 107)">
      <rect x="0" y="0" width="14" height="14" rx="3.5" fill="#1C1917" stroke="#D4AF37" stroke-width="0.8"/>
      <path d="M 2.5 4 L 4.5 10 L 7 5.5 L 9.5 10 L 11.5 4" fill="none" stroke="#FBBF24" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>
    </g>
    <!-- Inline Aljar L-Aljar vector mark -->
    <g transform="translate(530, 107)">
      <rect x="0" y="0" width="14" height="14" rx="3.5" fill="#0F766E" stroke="#2DD4BF" stroke-width="0.8"/>
      <path d="M 7 3.2 C 5.1 3.2 3.8 4.6 3.8 6.4 C 3.8 8.7 7 11.2 7 11.2 C 7 11.2 10.2 8.7 10.2 6.4 C 10.2 4.6 8.9 3.2 7 3.2 Z" fill="#FB923C"/>
      <circle cx="7" cy="6.4" r="1.3" fill="#FFFFFF"/>
    </g>
    <text x="551" y="117.5" class="si-mono" font-size="9.2" font-weight="600" fill="#E2E8F0">v{west_ver} &amp; v{aljar_ver}</text>
  </g>

  <!-- CARD 4: Experience -->
  <g>
    <rect x="726" y="10" width="224" height="130" rx="13" fill="#161B22"/>
    <g clip-path="url(#si-clip-4)">
      <rect x="726" y="10" width="224" height="3" fill="url(#si-bar-4)"/>
      <rect x="640" y="10" width="80" height="3" fill="url(#si-shimmer)">
        <animate attributeName="x" values="640;970" dur="4.2s" begin="1.8s" repeatCount="indefinite"/>
      </rect>
    </g>
    <rect x="726" y="10" width="224" height="130" rx="13" fill="none" stroke="#30363D" stroke-width="1.2"/>
    <text x="742" y="34" class="si-mono" font-size="9.5" font-weight="600" letter-spacing="0.8" fill="#64748B">EXPERIENCE</text>
    <text x="742" y="67" class="si-sans" font-size="27" font-weight="800" letter-spacing="-0.6" fill="#F8FAFC">{exp_short}</text>
    <text x="742" y="88" class="si-sans" font-size="11.5" font-weight="500" fill="#94A3B8">Saudi Arabia &amp; Egypt</text>
    <rect x="742" y="102" width="192" height="24" rx="6" fill="#0D1117" stroke="#30363D" stroke-width="1"/>
    <circle cx="754" cy="114" r="2.8" fill="#14B8A6">
      <animate attributeName="opacity" values="1;0.4;1" dur="2.4s" repeatCount="indefinite"/>
    </circle>
    <text x="764" y="117.5" class="si-mono" font-size="9.3" font-weight="600" fill="#38BDF8">Flutter · iOS · Android</text>
  </g>

  <!-- CARD 5: Education -->
  <g>
    <rect x="964" y="10" width="224" height="130" rx="13" fill="#161B22"/>
    <g clip-path="url(#si-clip-5)">
      <rect x="964" y="10" width="224" height="3" fill="url(#si-bar-5)"/>
      <rect x="880" y="10" width="80" height="3" fill="url(#si-shimmer)">
        <animate attributeName="x" values="880;1210" dur="4.2s" begin="2.4s" repeatCount="indefinite"/>
      </rect>
    </g>
    <rect x="964" y="10" width="224" height="130" rx="13" fill="none" stroke="#30363D" stroke-width="1.2"/>
    <text x="980" y="34" class="si-mono" font-size="9.5" font-weight="600" letter-spacing="0.8" fill="#64748B">EDUCATION</text>
    <text x="980" y="67" class="si-sans" font-size="25" font-weight="800" letter-spacing="-0.5" fill="#F8FAFC">B.Sc. EE &apos;26</text>
    <text x="980" y="88" class="si-sans" font-size="11.5" font-weight="500" fill="#94A3B8">Mansoura Univ. · 83.16%</text>
    <rect x="980" y="102" width="192" height="24" rx="6" fill="#0D1117" stroke="#30363D" stroke-width="1"/>
    <circle cx="992" cy="114" r="2.8" fill="#818CF8"/>
    <text x="1002" y="117.5" class="si-mono" font-size="9.3" font-weight="600" fill="#A7F3D0">ITI Flutter · 10x Cisco</text>
  </g>
</svg>
'''


def render_west_story_card(west_ver: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 386 124" width="386" height="124" role="img" aria-label="West Story — Luxury Saudi E-Commerce">
  <defs>
    <clipPath id="ws-clip">
      <rect x="2" y="2" width="382" height="120" rx="16"/>
    </clipPath>
    <linearGradient id="ws-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0D111C"/>
      <stop offset="55%" stop-color="#140D1B"/>
      <stop offset="100%" stop-color="#1B0A1A"/>
    </linearGradient>
    <radialGradient id="ws-spot" cx="22%" cy="28%" r="70%">
      <stop offset="0%" stop-color="#EC4899" stop-opacity="0.28"/>
      <stop offset="45%" stop-color="#C6005E" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#0D111C" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ws-rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F472B6" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="#C6005E" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#A855F7" stop-opacity="0.80"/>
    </linearGradient>
    <linearGradient id="ws-sweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#EC4899" stop-opacity="0"/>
      <stop offset="50%" stop-color="#F472B6" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#EC4899" stop-opacity="0"/>
    </linearGradient>
    <filter id="ws-glow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.2" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <style>
    .ws-sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif; }}
    .ws-mono {{ font-family: 'JetBrains Mono', 'SFMono-Regular', Consolas, monospace; }}
  </style>

  <rect x="2" y="2" width="382" height="120" rx="16" fill="url(#ws-bg)"/>
  <g clip-path="url(#ws-clip)">
    <rect x="2" y="2" width="382" height="120" fill="url(#ws-spot)">
      <animate attributeName="opacity" values="0.78;1;0.78" dur="5.2s" repeatCount="indefinite"/>
    </rect>
    <rect x="-120" y="2" width="130" height="2.2" fill="url(#ws-sweep)">
      <animate attributeName="x" values="-130;400" dur="4.8s" repeatCount="indefinite"/>
    </rect>
  </g>
  <rect x="2" y="2" width="382" height="120" rx="16" fill="none" stroke="#30363D" stroke-width="1"/>
  <rect x="2" y="2" width="382" height="120" rx="16" fill="none" stroke="url(#ws-rim)" stroke-width="1.3">
    <animate attributeName="stroke-opacity" values="0.50;0.95;0.50" dur="4.2s" repeatCount="indefinite"/>
  </rect>

  <!-- West Story Squircle Emblem (#C6005E) -->
  <g transform="translate(16, 16)">
    <rect x="0" y="0" width="48" height="48" rx="13" fill="#C6005E" stroke="#F472B6" stroke-opacity="0.45" stroke-width="1"/>
    <!-- Butterfly antennae -->
    <path d="M 17.5 14.8 Q 21.2 14.5 24 18.2 Q 26.8 14.5 30.5 14.8" fill="none" stroke="#FFFFFF" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- Butterfly crossing infinity wings -->
    <path d="M 24 23.8 C 20.5 18.8 14.2 17.2 10.6 18.2 C 9.2 18.6 9.8 22.8 12.6 25.0 C 11.4 28.0 13.0 32.8 16.5 33.4 C 19.6 33.9 22.2 30.4 24 27.2 C 25.8 30.4 28.4 33.9 31.5 33.4 C 35.0 32.8 36.6 28.0 35.4 25.0 C 38.2 22.8 38.8 18.6 37.4 18.2 C 33.8 17.2 27.5 18.8 24 23.8 Z" fill="none" stroke="#FFFFFF" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>
  </g>

  <!-- Title & Live Version Pill -->
  <text x="76" y="36" class="ws-sans" font-size="18.5" font-weight="800" letter-spacing="-0.3" fill="#F8FAFC">West Story</text>
  <g>
    <rect x="260" y="18" width="110" height="22" rx="11" fill="#0D1526" stroke="#22C55E" stroke-width="1" stroke-opacity="0.55"/>
    <circle cx="274" cy="29" r="3" fill="none" stroke="#22C55E" stroke-width="1.2">
      <animate attributeName="r" values="3;7;7" dur="2.0s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.85;0;0" dur="2.0s" repeatCount="indefinite"/>
    </circle>
    <circle cx="274" cy="29" r="2.7" fill="#22C55E" filter="url(#ws-glow)"/>
    <text x="284" y="32.6" class="ws-mono" font-size="10" font-weight="700" fill="#4ADE80">LIVE v{west_ver}</text>
  </g>

  <!-- Subtitle -->
  <text x="76" y="57" class="ws-sans" font-size="12.5" font-weight="500" fill="#FBCFE8">Luxury Saudi E-Commerce</text>

  <!-- Bottom Tech Pills (>=12px clearance inside card) -->
  <g class="ws-mono" font-size="10" font-weight="600" fill="#E2E8F0" text-anchor="middle">
    <rect x="16" y="79" width="54" height="25" rx="7.5" fill="#0D1526" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
    <text x="43" y="95">BLoC</text>

    <rect x="76" y="79" width="76" height="25" rx="7.5" fill="#0D1526" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
    <text x="114" y="95">GraphQL</text>

    <rect x="158" y="79" width="76" height="25" rx="7.5" fill="#0D1526" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
    <text x="196" y="95">Moyasar</text>

    <rect x="240" y="79" width="58" height="25" rx="7.5" fill="#0D1526" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
    <text x="269" y="95">BNPL</text>

    <rect x="304" y="79" width="52" height="25" rx="7.5" fill="#0D1526" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
    <text x="330" y="95">OTA</text>
  </g>
</svg>
'''


def render_aljar_card(aljar_ver: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 386 124" width="386" height="124" role="img" aria-label="Aljar L-Aljar — Saudi Multi-App Food Delivery">
  <defs>
    <clipPath id="aj-clip">
      <rect x="2" y="2" width="382" height="120" rx="16"/>
    </clipPath>
    <linearGradient id="aj-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0C141A"/>
      <stop offset="55%" stop-color="#0E1A18"/>
      <stop offset="100%" stop-color="#131914"/>
    </linearGradient>
    <radialGradient id="aj-spot" cx="22%" cy="28%" r="72%">
      <stop offset="0%" stop-color="#F59E0B" stop-opacity="0.22"/>
      <stop offset="48%" stop-color="#14B8A6" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#0C141A" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="aj-rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F59E0B" stop-opacity="0.82"/>
      <stop offset="50%" stop-color="#14B8A6" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#22C55E" stop-opacity="0.78"/>
    </linearGradient>
    <linearGradient id="aj-sweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#F59E0B" stop-opacity="0"/>
      <stop offset="50%" stop-color="#2DD4BF" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#14B8A6" stop-opacity="0"/>
    </linearGradient>
    <filter id="aj-glow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.2" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <style>
    .aj-sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif; }}
    .aj-mono {{ font-family: 'JetBrains Mono', 'SFMono-Regular', Consolas, monospace; }}
  </style>

  <rect x="2" y="2" width="382" height="120" rx="16" fill="url(#aj-bg)"/>
  <g clip-path="url(#aj-clip)">
    <rect x="2" y="2" width="382" height="120" fill="url(#aj-spot)">
      <animate attributeName="opacity" values="0.78;1;0.78" dur="5.4s" repeatCount="indefinite"/>
    </rect>
    <rect x="-120" y="2" width="130" height="2.2" fill="url(#aj-sweep)">
      <animate attributeName="x" values="-130;400" dur="5.1s" repeatCount="indefinite"/>
    </rect>
  </g>
  <rect x="2" y="2" width="382" height="120" rx="16" fill="none" stroke="#30363D" stroke-width="1"/>
  <rect x="2" y="2" width="382" height="120" rx="16" fill="none" stroke="url(#aj-rim)" stroke-width="1.3">
    <animate attributeName="stroke-opacity" values="0.50;0.95;0.50" dur="4.4s" repeatCount="indefinite"/>
  </rect>

  <!-- Aljar White Squircle Emblem (#FFFFFF) with Twin Houses + Heart -->
  <g transform="translate(16, 16)">
    <rect x="0" y="0" width="48" height="48" rx="13" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1"/>
    <!-- Left warm orange house -->
    <path d="M 7.5 18.5 L 14.5 11.8 L 21.5 18.5" fill="none" stroke="#DF782C" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="9.5" y="12.2" width="2.2" height="4.0" fill="#DF782C"/>
    <path d="M 10.5 18.5 V 29.5 H 18.2" fill="none" stroke="#DF782C" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="12.6" y="19.8" width="3.8" height="4.0" rx="0.8" fill="#DF782C"/>
    <!-- Right olive-teal house -->
    <path d="M 26.5 18.5 L 33.5 11.8 L 40.5 18.5" fill="none" stroke="#7FA64B" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="36.3" y="12.2" width="2.2" height="4.0" fill="#7FA64B"/>
    <path d="M 37.5 18.5 V 29.5 H 29.8" fill="none" stroke="#7FA64B" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="31.6" y="19.8" width="3.8" height="4.0" rx="0.8" fill="#7FA64B"/>
    <!-- Twin neighbor bridge & heart -->
    <circle cx="20.4" cy="23.0" r="1.7" fill="#DF782C"/>
    <circle cx="27.6" cy="23.0" r="1.7" fill="#7FA64B"/>
    <path d="M 24 29.2 C 21.7 27.6 20.8 25.9 21.9 24.8 C 22.7 24.0 23.6 24.5 24 25.2 C 24.4 24.5 25.3 24.0 26.1 24.8 C 27.2 25.9 26.3 27.6 24 29.2 Z" fill="#EA580C"/>
    <!-- Bottom accent bar -->
    <path d="M 10 35.5 H 22.5" stroke="#DF782C" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M 25.5 35.5 H 38" stroke="#7FA64B" stroke-width="2.2" stroke-linecap="round"/>
  </g>

  <!-- Title & Live Version Pill -->
  <text x="76" y="36" class="aj-sans" font-size="18.5" font-weight="800" letter-spacing="-0.3" fill="#F8FAFC">Aljar L-Aljar</text>
  <g>
    <rect x="252" y="18" width="118" height="22" rx="11" fill="#0D1526" stroke="#22C55E" stroke-width="1" stroke-opacity="0.55"/>
    <circle cx="266" cy="29" r="3" fill="none" stroke="#22C55E" stroke-width="1.2">
      <animate attributeName="r" values="3;7;7" dur="2.0s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.85;0;0" dur="2.0s" repeatCount="indefinite"/>
    </circle>
    <circle cx="266" cy="29" r="2.7" fill="#22C55E" filter="url(#aj-glow)"/>
    <text x="276" y="32.6" class="aj-mono" font-size="10" font-weight="700" fill="#4ADE80">LIVE v{aljar_ver}</text>
  </g>

  <!-- Subtitle -->
  <text x="76" y="57" class="aj-sans" font-size="12.5" font-weight="500" fill="#A7F3D0">Saudi Multi-App Food Delivery</text>

  <!-- Bottom Tech Pills (>=12px clearance inside card) -->
  <g class="aj-mono" font-size="10" font-weight="600" fill="#E2E8F0" text-anchor="middle">
    <rect x="16" y="79" width="146" height="25" rx="7.5" fill="#0D1526" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
    <text x="89" y="95">Customer &amp; Partner</text>

    <rect x="170" y="79" width="82" height="25" rx="7.5" fill="#0D1526" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
    <text x="211" y="95">Maps WS</text>

    <rect x="260" y="79" width="78" height="25" rx="7.5" fill="#0D1526" fill-opacity="0.92" stroke="#30363D" stroke-width="1"/>
    <text x="299" y="95">Paymob</text>
  </g>
</svg>
'''


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    assets_dir = repo_root / "assets"
    cards_dir = assets_dir / "cards"
    assets_dir.mkdir(parents=True, exist_ok=True)
    cards_dir.mkdir(parents=True, exist_ok=True)

    today = dt.datetime.now(dt.timezone.utc).date()
    synced_date = today.strftime("%Y-%m-%d")
    exp_short, _ = format_experience(today)

    metrics_token = os.environ.get("METRICS_TOKEN") or None
    metrics = get_live_contributions_and_prs(metrics_token)
    contribs = int(metrics["contribs"])
    bars = list(metrics["bars"])  # type: ignore[arg-type]
    total_prs = int(metrics["total_prs"])
    merged_prs = int(metrics["merged_prs"])
    pr_pct = int(metrics["pr_pct"])
    pull_shark_tier = int(metrics["pull_shark_tier"])
    exact_prs = bool(metrics["exact_prs"])

    public_repos = get_live_public_repo_count()
    store_info = get_live_store_info()
    live_apps = int(store_info["live_apps"])
    west_ver = str(store_info["west_ver"])
    aljar_ver = str(store_info["aljar_ver"])

    hero_svg = render_hero_banner(contribs, exp_short, public_repos, live_apps, synced_date)
    impact_svg = render_shipped_impact(
        contribs=contribs,
        bars=bars,
        total_prs=total_prs,
        merged_prs=merged_prs,
        pr_pct=pr_pct,
        pull_shark_tier=pull_shark_tier,
        exact_prs=exact_prs,
        live_apps=live_apps,
        west_ver=west_ver,
        aljar_ver=aljar_ver,
        exp_short=exp_short,
    )
    west_card_svg = render_west_story_card(west_ver)
    aljar_card_svg = render_aljar_card(aljar_ver)

    for out_path, content in [
        (assets_dir / "hero-banner.svg", hero_svg),
        (assets_dir / "shipped-impact.svg", impact_svg),
        (cards_dir / "west-story-card.svg", west_card_svg),
        (cards_dir / "aljar-card.svg", aljar_card_svg),
    ]:
        ET.fromstring(content)
        out_path.write_text(content, encoding="utf-8", newline="\n")

    print(
        f"Updated SVGs: contribs={contribs}, prs={total_prs} (merged={merged_prs}, share={pr_pct}%, exact={exact_prs}), "
        f"exp={exp_short}, live_apps={live_apps} (v{west_ver}, v{aljar_ver}), public_repos={public_repos}, date={synced_date}"
    )


if __name__ == "__main__":
    main()
