"""Write docs/index.html, a self-contained dashboard generated from the model."""
from dataclasses import replace
from pathlib import Path

from pce.model import (AS_PROPOSED, FIT_TO_SITE as A, breakeven_rent_multiple,
                       cash_flow, program, returns)


def table(rows):
    head, *body = rows
    th = "".join(f"<th>{c}</th>" for c in head)
    trs = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body)
    return f"<div class=scroll><table><tr>{th}</tr>{trs}</table></div>"


def bars(values):
    top = max(values)
    out = "".join(
        f'<rect x="{i*60+8}" y="{190-v/top*160:.0f}" width="44" height="{v/top*160:.0f}" fill="#c9a84c"/>'
        f'<text x="{i*60+30}" y="{182-v/top*160:.0f}">{v/1e6:.1f}</text>'
        f'<text x="{i*60+30}" y="208">Y{i+1}</text>' for i, v in enumerate(values))
    return f'<svg viewBox="0 0 600 215" role="img" aria-label="NOI by year in millions">{out}</svg>'


def main():
    p, r = program(A), returns(A)
    kpis = [("Beds", f"{p['beds']:,}"), ("Year 1 NOI", f"${r['noi_y1']/1e6:.1f}M"),
            ("Development cost", f"${r['cost']/1e6:.0f}M"),
            ("Yield on cost", f"{r['yield_on_cost']:.1%}"), ("Unlevered IRR", f"{r['irr']:.1%}")]
    scen = [["Scenario", "Beds", "Fits FAR", "Yield on cost", "IRR"]]
    for name, a in [("Original program", AS_PROPOSED),
                    ("Original, $450/SF", replace(AS_PROPOSED, cost_per_gsf=450)),
                    ("Fit to site", A), ("Fit, $450/SF", replace(A, cost_per_gsf=450)),
                    ("Fit, 12-month leases", replace(A, lease_months=12)),
                    ("Fit, 12-month, $450/SF", replace(A, lease_months=12, cost_per_gsf=450))]:
        q, s = program(a), returns(a)
        scen.append([name, f"{q['beds']:,}", "Yes" if q["fits"] else "No",
                     f"{s['yield_on_cost']:.1%}", f"{s['irr']:.1%}"])
    costs = [450, 600, 731, 850]
    sens = [["Rent vs. base"] + [f"${c}/SF" for c in costs]]
    for m in (0.9, 1.0, 1.1, 1.25, 1.5):
        a = replace(A, rent_single=A.rent_single*m, rent_double=A.rent_double*m,
                    rent_triple=A.rent_triple*m)
        sens.append([f"{m:.2f}x"] + [f"{returns(replace(a, cost_per_gsf=c))['irr']:.1%}" for c in costs])
    mix = [["Room", "Beds", "Rent per person / month"],
           ["Single", f"{3*A.apartments:,}", f"${A.rent_single:,}"],
           ["Double", f"{2*A.apartments:,}", f"${A.rent_double:,}"],
           ["Triple", f"{3*A.apartments:,}", f"${A.rent_triple:,}"]]
    cards = "".join(f"<div><small>{k}</small><b>{v}</b></div>" for k, v in kpis)
    html = f"""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Pepper Canyon East: feasibility study</title>
<style>
body{{margin:0 auto;max-width:860px;padding:32px 20px;background:#0a1628;color:#f5f0e8;font:15px/1.6 system-ui,sans-serif}}
h1,h2{{font-family:Georgia,serif;font-weight:400}}h2{{color:#e8c97a;margin-top:36px}}
.k{{display:flex;flex-wrap:wrap;gap:10px}}.k div{{flex:1;min-width:140px;border:1px solid #33456b;padding:12px}}
small{{display:block;color:#9ba8bb}}b{{font-size:24px;color:#e8c97a}}
.scroll{{overflow-x:auto}}table{{width:100%;border-collapse:collapse}}
th,td{{text-align:left;padding:7px 8px;border-bottom:1px solid #26385c}}th{{color:#9ba8bb}}
svg{{width:100%}}text{{fill:#f5f0e8;font-size:12px;text-anchor:middle}}
</style>
<h1>Pepper Canyon East: student housing feasibility</h1>
<p>Independent Rho Epsilon Iota project (Winter 2026) by Dylan Ko, Ace and Veda Bollapalli.
Not affiliated with UC San Diego or its own Pepper Canyon East project.</p>
<p><b>Falls short in the base case:</b> yield on cost is below the {A.exit_cap:.1%} cap rate, and
rents would need to be about {breakeven_rent_multiple(A):.1f}x higher. It clears the cap rate only when
12-month leases are combined with the lower $450/SF cost.</p>
<h2>Fit-to-site case</h2><div class=k>{cards}</div>
<h2>Net operating income, $M</h2>{bars([x['noi'] for x in cash_flow(A)])}
<h2>Scenarios</h2>{table(scen)}
<h2>Unlevered IRR by rent and cost</h2>{table(sens)}
<h2>Unit mix</h2>{table(mix)}
<h2>Limits</h2><p>Base cost is ${A.cost_per_gsf:,.0f} per gross SF (UCSD Ridge Walk North budget, 2023);
$450 was the team's assumption. Efficiency of {A.efficiency:.0%} is assumed. No debt, taxes, land cost,
lease-up, reserves or sale costs.</p></html>"""
    out = Path(__file__).parent / "docs"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(html)


if __name__ == "__main__":
    main()
