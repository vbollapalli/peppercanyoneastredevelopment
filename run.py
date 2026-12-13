"""Print the scenarios and write CSVs to results/."""
import csv
from dataclasses import replace
from pathlib import Path

from pce.model import (AS_PROPOSED, FIT_TO_SITE, breakeven_rent_multiple,
                       cash_flow, program, returns)

OUT = Path(__file__).parent / "results"


def write(name, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerows(rows)


def main():
    OUT.mkdir(exist_ok=True)
    scenarios = {"As proposed": AS_PROPOSED, "Fit to site": FIT_TO_SITE,
                 "Fit, 12-month lease": replace(FIT_TO_SITE, lease_months=12),
                 "As proposed, team cost $450": replace(AS_PROPOSED, cost_per_gsf=450),
                 "Fit, team cost $450": replace(FIT_TO_SITE, cost_per_gsf=450),
                 "Fit, 12-month, $450": replace(FIT_TO_SITE, lease_months=12, cost_per_gsf=450)}
    summary = [["scenario", "beds", "gross_sf", "fits_far", "cost", "noi_y1",
                "yield_on_cost", "unlevered_irr", "breakeven_rent_multiple"]]
    for name, a in scenarios.items():
        p, r = program(a), returns(a)
        summary.append([name, p["beds"], round(p["gross_sf"]), p["fits"], round(r["cost"]),
                        round(r["noi_y1"]), round(r["yield_on_cost"], 4),
                        round(r["irr"], 4), round(breakeven_rent_multiple(a), 2)])
    write("scenarios.csv", summary)
    rows = cash_flow(FIT_TO_SITE)
    write("cash_flow_fit_to_site.csv",
          [list(rows[0])] + [[round(v) for v in r.values()] for r in rows])
    costs = [450, 600, 731, 850]
    grid = [["rent_multiple \\ cost_per_gsf"] + costs]
    for m in (0.9, 1.0, 1.1, 1.25, 1.5):
        a = replace(FIT_TO_SITE, rent_single=1600 * m, rent_double=1400 * m,
                    rent_triple=1300 * m)
        grid.append([m] + [round(returns(replace(a, cost_per_gsf=c))["irr"], 4) for c in costs])
    write("sensitivity_irr.csv", grid)
    for table in (summary, grid):
        print(*table, sep="\n")


if __name__ == "__main__":
    main()
