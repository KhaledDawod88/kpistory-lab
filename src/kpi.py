#!/usr/bin/env python3
"""KPI Explainer Lab: turn a KPI table into a plain-language report.

Input is a CSV (date, region, kpi columns). The repo ships SYNTHETIC mock data only.
Usage:
  python src/kpi.py --generate            # write data/mock_kpi.csv (seeded, synthetic)
  python src/kpi.py                       # build out/report.html + out/kpi-card.svg
  python src/kpi.py --csv my.csv --rules config/kpi_rules.json --out out
"""
import argparse, csv, json, os, random, statistics, datetime as dt
import html, textwrap
FONT = "Segoe UI, Helvetica, Arial, sans-serif"

def esc(s):
    return html.escape(str(s), quote=True)

def wrap(s, width):
    return textwrap.wrap(str(s), width=width, break_long_words=False) or [""]

def text(x, y, s, size=32, fill="#fff", weight=400, width=None, lh=1.3, anchor="start"):
    """Draw text; wrap to `width` characters if given. Returns (svg, next_y)."""
    lines = wrap(s, width) if width else [str(s)]
    out = []
    for i, ln in enumerate(lines):
        out.append(f'<text x="{x}" y="{round(y + i * size * lh)}" font-family="{FONT}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(ln)}</text>')
    return "".join(out), round(y + len(lines) * size * lh)

def fit_width(s, px, size, factor=0.55):
    """Characters per line that fit in `px` pixels at `size` font size."""
    return max(8, int(px / (size * factor)))


KPIS = ["call_setup_success_rate", "drop_call_rate", "avg_dl_throughput_mbps", "latency_ms", "prb_utilization"]
REGIONS = ["Region A", "Region B", "Region C"]
COLORS = {"good": "#2ecc9a", "watch": "#f5b942", "bad": "#ff6b6b"}


def generate(path, days=14, seed=2026):
    """Write synthetic mock data. Not real network data."""
    rnd = random.Random(seed)
    base = {"Region A": (99.1, 0.6, 62, 38, 58), "Region B": (98.4, 0.9, 48, 46, 66), "Region C": (97.6, 1.4, 35, 58, 79)}
    start = dt.date(2026, 11, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "region"] + KPIS)
        for d in range(days):
            for r in REGIONS:
                b = base[r]
                drift = d / days
                row = [round(b[0] + rnd.uniform(-.25, .25) - (0.5 * drift if r == "Region C" else 0), 2),
                       round(b[1] + rnd.uniform(-.15, .15) + (0.5 * drift if r == "Region C" else 0), 2),
                       round(b[2] + rnd.uniform(-4, 4), 1),
                       round(b[3] + rnd.uniform(-4, 4) + (8 * drift if r == "Region C" else 0), 1),
                       round(min(97, b[4] + rnd.uniform(-3, 3) + (9 * drift if r == "Region C" else 0)), 1)]
                w.writerow([(start + dt.timedelta(days=d)).isoformat(), r] + row)


def load(path):
    rows = list(csv.DictReader(open(path)))
    series = {}
    for r in rows:
        for k in KPIS:
            series.setdefault((r["region"], k), []).append((r["date"], float(r[k])))
    for v in series.values():
        v.sort()
    return series


def status(value, rule):
    """rule: {"direction": "higher_better"|"lower_better", "good": x, "watch": y}"""
    if rule["direction"] == "higher_better":
        return "good" if value >= rule["good"] else "watch" if value >= rule["watch"] else "bad"
    return "good" if value <= rule["good"] else "watch" if value <= rule["watch"] else "bad"


def explain(region, k, rule, last, prev):
    delta = last - prev
    better = (delta > 0) == (rule["direction"] == "higher_better")
    trend = "flat" if abs(delta) < 1e-9 else ("improving" if better else "getting worse")
    unit = rule["unit"]
    s = status(last, rule)
    word = {"good": "inside the target", "watch": "close to the limit", "bad": "outside the target"}[s]
    return (f"{rule['label']} in {region} is {last:g}{unit}, {word}. It is {trend} versus the first 7 days "
            f"({delta:+.2f}{unit}). {rule['meaning']}")


def spark(vals, w=300, h=64, color="#4cc9f0"):
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1
    pts = [(round(i * (w - 8) / (len(vals) - 1) + 4, 1), round(h - 6 - (v - lo) * (h - 12) / span, 1)) for i, v in enumerate(vals)]
    d = " ".join(f"{x},{y}" for x, y in pts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<polyline fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" points="{d}"/>'
            f'<circle cx="{pts[-1][0]}" cy="{pts[-1][1]}" r="4.5" fill="{color}"/></svg>')


def summarize(series, rules):
    out = []
    for region in REGIONS:
        for k in KPIS:
            v = [x[1] for x in series[(region, k)]]
            first7, last7 = v[:7], v[-7:]
            last = round(statistics.mean(last7), 2)
            prev = round(statistics.mean(first7), 2)
            out.append(dict(region=region, kpi=k, values=v, last=last, prev=prev, status=status(last, rules[k]),
                            text=explain(region, k, rules[k], last, prev)))
    return out


def report_html(items, rules, title):
    cards = []
    for it in items:
        r = rules[it["kpi"]]
        c = COLORS[it["status"]]
        cards.append(f'''<div class="card"><div class="top"><b>{esc(r["label"])}</b><span class="pill" style="background:{c}">{it["status"].upper()}</span></div>
<div class="reg">{esc(it["region"])} &middot; 7-day average <b>{it["last"]:g}{esc(r["unit"])}</b></div>{spark(it["values"], color=c)}<p>{esc(it["text"])}</p></div>''')
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>{esc(title)}</title>
<style>body{{margin:0;background:#0b1530;color:#e8eefc;font-family:{FONT};padding:32px}}h1{{margin:0 0 4px}}
.note{{color:#9fb0d9;margin-bottom:24px}}.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:16px}}
.card{{background:#12204a;border-radius:16px;padding:18px}}.top{{display:flex;justify-content:space-between;align-items:center}}
.pill{{color:#0b1530;font-weight:700;font-size:12px;padding:3px 10px;border-radius:99px}}.reg{{color:#9fb0d9;margin:6px 0}}p{{line-height:1.45;font-size:14px}}</style>
<h1>{esc(title)}</h1><div class="note">SYNTHETIC mock data. Thresholds are illustrative, not real operator targets.</div>
<div class="grid">{"".join(cards)}</div></html>'''


def card_svg(items, rules, title):
    W, H = 1080, 1350
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1530"/><stop offset="1" stop-color="#16306b"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" fill="url(#g)"/>']
    t, y = text(60, 110, title, 54, "#fff", 700, fit_width(title, 960, 54))
    o.append(t)
    t, y = text(60, y, "Region C, last 7 days vs first 7 days (synthetic mock data)", 28, "#9fb0d9")
    o.append(t)
    y += 20
    for it in [i for i in items if i["region"] == "Region C"]:
        r = rules[it["kpi"]]
        c = COLORS[it["status"]]
        o.append(f'<rect x="60" y="{y}" width="960" height="190" rx="22" fill="#12204a"/>')
        o.append(f'<rect x="60" y="{y}" width="12" height="190" rx="6" fill="{c}"/>')
        t, _ = text(100, y + 52, r["label"], 32, "#fff", 700)
        o.append(t)
        t, _ = text(100, y + 100, f'{it["last"]:g}{r["unit"]}', 44, c, 700)
        o.append(t)
        t, _ = text(100, y + 140, it["text"].split(". ")[1] if ". " in it["text"] else "", 24, "#b8c6ea", 400, fit_width(it["text"], 560, 24))
        o.append(t)
        o.append(f'<g transform="translate(700,{y + 60})">{spark(it["values"], 290, 80, c)}</g>')
        y += 210
    t, _ = text(60, H - 50, "KPI Explainer Lab by Khaled Dawod  |  mock data only", 24, "#7f93c9")
    o.append(t)
    o.append("</svg>")
    return "".join(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--csv", default="data/mock_kpi.csv")
    ap.add_argument("--rules", default="config/kpi_rules.json")
    ap.add_argument("--out", default="out")
    ap.add_argument("--title", default="Weekly KPI Explainer")
    a = ap.parse_args()
    if a.generate:
        generate(a.csv)
        print("wrote", a.csv)
        return
    rules = json.load(open(a.rules))
    items = summarize(load(a.csv), rules)
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "report.html"), "w").write(report_html(items, rules, a.title))
    open(os.path.join(a.out, "kpi-card.svg"), "w").write(card_svg(items, rules, a.title))
    bad = [i for i in items if i["status"] == "bad"]
    print(f"{len(items)} KPI rows, {len(bad)} outside target")
    for i in bad:
        print(" -", i["text"])


if __name__ == "__main__":
    main()
