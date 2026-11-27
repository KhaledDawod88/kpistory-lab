# KPI Explainer Lab

KPI Explainer Lab turns a table of KPIs into a plain-language report: one card per region and KPI with a status, a trend line and a one-sentence explanation anyone can read. It also draws a 1080x1350 summary card for sharing.

**Mock data only.** The repo ships a synthetic dataset made by a seeded generator. It contains no data from any employer, operator or tool. Thresholds in `config/kpi_rules.json` are illustrative.

## Sample output

![KPI card](samples/kpi-card.svg)

Full report (open in a browser): [samples/report.html](samples/report.html)

## How it works

1. `data/mock_kpi.csv`: daily values for 3 regions and 5 telecom-style KPIs (call setup success rate, drop call rate, download speed, latency, radio resource use).
2. `config/kpi_rules.json`: for each KPI, a label, a unit, which direction is better, the good and watch limits, and the plain-language meaning.
3. `src/kpi.py` averages the first 7 and last 7 days, sets a status (good, watch, bad), writes the explanation sentence, and renders `out/report.html` and `out/kpi-card.svg`.
4. `.github/workflows/build.yml` rebuilds the report on every data change and uploads it as a build artifact.

## Quick start

```bash
git clone https://github.com/KhaledDawod88/kpi-explainer-lab
cd kpi-explainer-lab
python3 src/kpi.py --generate   # optional: regenerate the synthetic data
python3 src/kpi.py              # writes out/report.html and out/kpi-card.svg
```

Python 3.9+ standard library only. No accounts, keys or paid services.

## Use your own KPIs

Keep the CSV columns `date, region, <kpi columns>`, add a matching entry per KPI in `config/kpi_rules.json`, and run `python3 src/kpi.py --csv your.csv`. Do not commit real operator data to a public repo.

## Layout

- `src/kpi.py`: generator, analysis, report and card renderer
- `config/kpi_rules.json`: labels, limits and meanings
- `data/mock_kpi.csv`: synthetic data
- `samples/`: rendered example output

Made by Khaled Dawod. MIT license.
