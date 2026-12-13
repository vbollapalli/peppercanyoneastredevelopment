"""Build the proposal deck (with speaker notes) and the speaker script from the model."""
from dataclasses import replace
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches as In, Pt

from pce.model import (AS_PROPOSED, FIT_TO_SITE as A, breakeven_rent_multiple,
                       cash_flow, program, returns, year_one)

NAVY, GOLD, WHITE = RGBColor(0x0B, 0x22, 0x55), RGBColor(0xC4, 0x93, 0x10), RGBColor(255, 255, 255)
INK, TINT = RGBColor(0x1B, 0x22, 0x33), RGBColor(0xEE, 0xF1, 0xF8)
OUT = Path(__file__).parent / "docs"
prs = Presentation()
prs.slide_width, prs.slide_height = In(13.333), In(7.5)
SCRIPT = []


def money(v):
    return f"${v / 1e6:,.1f}M"


def text(s, value, x, y, w, h, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT):
    tf = s.shapes.add_textbox(In(x), In(y), In(w), In(h)).text_frame
    tf.word_wrap = True
    for n, line in enumerate(value if isinstance(value, list) else [value]):
        p = tf.paragraphs[0] if n == 0 else tf.add_paragraph()
        p.text, p.alignment, p.space_after = line, align, Pt(8)
        p.font.size, p.font.bold, p.font.color.rgb = Pt(size), bold, color


def box(s, x, y, w, h, fill, label="", size=14, color=INK):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, In(x), In(y), In(w), In(h))
    b.fill.solid()
    b.fill.fore_color.rgb = fill
    b.line.color.rgb = NAVY
    tf = b.text_frame
    tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.MIDDLE
    tf.text = label
    for p in tf.paragraphs:
        p.alignment, p.font.size, p.font.color.rgb = PP_ALIGN.CENTER, Pt(size), color


def slide(title, script, dark=False):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = NAVY if dark else WHITE
    t = s.shapes.title
    t.left, t.top, t.width, t.height = In(0.7), In(0.35), In(12), In(0.9)
    t.text = title
    p = t.text_frame.paragraphs[0]
    p.alignment, p.font.size, p.font.bold = PP_ALIGN.LEFT, Pt(34), True
    p.font.color.rgb = WHITE if dark else NAVY
    s.notes_slide.notes_text_frame.text = script
    SCRIPT.append((title, script))
    return s


def table(s, rows, x, y, w, size=14, first=1.6, row_h=0.42):
    t = s.shapes.add_table(len(rows), len(rows[0]), In(x), In(y), In(w), In(row_h * len(rows))).table
    n = len(rows[0])
    for c in range(n):
        t.columns[c].width = int(In(w) * (first if c == 0 else 1) / (first + n - 1))
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            cell = t.cell(r, c)
            cell.text = str(v)
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (TINT if r % 2 else WHITE)
            p = cell.text_frame.paragraphs[0]
            p.font.size, p.font.color.rgb = Pt(size), WHITE if r == 0 else INK


def stats(s, items, y):
    w = 12 / len(items)
    for i, (value, label) in enumerate(items):
        x = 0.7 + i * w
        box(s, x, y, w - 0.25, 1.5, TINT)
        text(s, value, x, y + 0.15, w - 0.25, 0.7, 34, NAVY, True, PP_ALIGN.CENTER)
        text(s, label, x, y + 0.95, w - 0.25, 0.4, 14, INK, False, PP_ALIGN.CENTER)


p, r, y1 = program(A), returns(A), year_one(A)
ap, rows = program(AS_PROPOSED), cash_flow(A)
long_cheap = replace(A, lease_months=12, cost_per_gsf=450)
be = breakeven_rent_multiple(A)

s = slide("Pepper Canyon East Redevelopment",
          "Good evening. We studied whether transit-oriented student housing on five acres next to "
          "the trolley can fit the site and earn a market return. This is our own project, not "
          "UC San Diego's plan.", dark=True)
text(s, "A student housing feasibility study", 0.7, 2.2, 11, 0.6, 24, GOLD)
text(s, ["Dylan Ko, Ace and Veda Bollapalli", "Rho Epsilon Iota · UC San Diego · Winter 2026",
         "Independent concept, not affiliated with UC San Diego's Pepper Canyon East project"],
     0.7, 4.8, 12, 1.6, 16, WHITE)

s = slide("The short answer",
          f"The concept holds {p['beds']:,} beds within the zoning limit. At our base assumptions it "
          f"yields {r['yield_on_cost']:.1%} on cost against a {A.exit_cap:.1%} cap rate, so we would "
          "not fund it as a market investment. We will show what would change that.")
stats(s, [(f"{p['beds']:,}", "beds that fit"), (money(r["noi_y1"]), "year 1 NOI"),
          (money(r["cost"]), "development cost"), (f"{r['yield_on_cost']:.1%}", "yield on cost")], 2.0)
text(s, f"Base case falls short of the {A.exit_cap:.1%} cap rate. It clears it only with both "
        "12-month leases and a $450 per SF construction cost.", 0.7, 4.4, 11.5, 1.2, 22, NAVY, True)

s = slide("Site",
          "The site is five acres at the eastern edge of campus beside the Blue Line. We assume a "
          "floor area ratio of 3.6, which caps gross floor area at about 784,000 square feet.")
stats(s, [("5 acres", "217,800 SF"), ("3.6", "floor area ratio"), ("784,080", "allowed gross SF")], 1.9)
text(s, ["Next to the Blue Line trolley and I-5", "Replaces existing low-density housing",
         "Lot size and floor area ratio are project assumptions, not a zoning determination"],
     0.7, 4.1, 11.5, 2.2, 20)

s = slide("Campus housing has grown faster than enrollment",
          "From 2019-20 to 2024-25, enrollment grew about 2.7 percent a year while students in campus "
          "housing grew about 8.5 percent a year. That shows students fill new beds. It is not a "
          "measure of unmet demand. Fall 2025 enrollment was about flat.")
data = CategoryChartData()
data.categories = ["2019-20", "2020-21", "2021-22", "2022-23", "2023-24", "2024-25"]
data.add_series("Enrollment", (38736, 39576, 41885, 42006, 42376, 44256))
data.add_series("In campus housing", (14599, 10099, 17596, 17906, 18906, 21907))
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, In(0.7), In(1.5), In(8.6), In(5), data).chart
ch.has_legend, ch.legend.include_in_layout = True, False
ch.font.size = Pt(12)
for series, color in zip(ch.plots[0].series, (NAVY, GOLD)):
    series.format.fill.solid()
    series.format.fill.fore_color.rgb = color
text(s, ["Enrollment: +2.7% a year", "Students housed: +8.5% a year",
         "2020-21 reflects the pandemic", "Source: California State Auditor, report 2024-111, Table A.1"],
     9.6, 2.0, 3.1, 4, 16)

s = slide("Strengths, weaknesses, opportunities, threats",
          "Transit and location are the strengths. Noise, access and construction next to an active "
          "trolley line are the main risks, along with cost.")
for i, (head, items) in enumerate([
        ("Strengths", ["Next to the trolley", "La Jolla location", "Private campus-edge setting"]),
        ("Weaknesses", ["Trolley and freeway noise", "Limited vehicle access", "Far from central campus"]),
        ("Opportunities", ["High-density housing", "Ground-floor café and dining", "Study and fitness space"]),
        ("Threats", ["Construction cost", "Building beside an active rail line", "Approvals and funding"])]):
    x, y = 0.7 + (i % 2) * 6.1, 1.5 + (i // 2) * 2.8
    box(s, x, y, 5.8, 2.55, TINT)
    text(s, [head] + items, x + 0.2, y + 0.15, 5.4, 2.2, 18)

s = slide("Program: what fits on the site",
          f"Our first program had {ap['beds']:,} beds. After walls, stairs and mechanical space, at an "
          f"assumed 80 percent efficiency, it needs about {ap['gross_sf']:,.0f} gross square feet, over "
          f"the limit. We resized to {A.apartments} apartments and {p['beds']:,} beds.")
table(s, [["", "First program", "Fit to site"], ["Apartments", "300", f"{A.apartments}"],
          ["Beds", f"{ap['beds']:,}", f"{p['beds']:,}"], ["Net SF", f"{ap['net_sf']:,}", f"{p['net_sf']:,}"],
          ["Gross SF at 80%", f"{ap['gross_sf']:,.0f}", f"{p['gross_sf']:,.0f}"],
          ["Within 784,080?", "No", "Yes"]], 0.7, 1.7, 8, 18, 1.6, 0.6)
text(s, ["10-story concept", "Gym, study rooms, lounges, office", "Two cafés and a dining hall (3,800 SF)"],
     9.2, 1.9, 3.5, 3, 18)

s = slide("A typical apartment: 8 beds",
          "Each apartment has three singles, one double, one triple, three bathrooms and a shared "
          "living room and kitchen, about 2,300 square feet in our model.")
for x, y, w, h, label, fill in [
        (0.7, 1.6, 2.3, 2.0, "Single\n200 SF", TINT), (3.0, 1.6, 2.3, 2.0, "Single\n200 SF", TINT),
        (5.3, 1.6, 2.3, 2.0, "Single\n200 SF", TINT), (7.6, 1.6, 1.8, 2.0, "Bath 1", WHITE),
        (0.7, 3.6, 8.7, 0.8, "Hallway and storage  200 SF", WHITE),
        (0.7, 4.4, 2.3, 2.4, "Double\n300 SF", TINT), (3.0, 4.4, 1.3, 1.2, "Bath 2", WHITE),
        (3.0, 5.6, 1.3, 1.2, "Bath 3", WHITE), (4.3, 4.4, 2.6, 2.4, "Living and kitchen\n500 SF", WHITE),
        (6.9, 4.4, 2.5, 2.4, "Triple\n400 SF", TINT)]:
    box(s, x, y, w, h, fill, label, 16)
text(s, ["3 singles + 1 double + 1 triple", "3 bathrooms, 100 SF each", "Diagram is not to scale"],
     9.9, 2.0, 2.8, 3, 18)

s = slide("Revenue and key assumptions",
          f"Year one residential rent is {money(y1['residential'])} on nine-month leases, plus "
          f"{money(y1['retail'])} of retail. Vacancy is 3 percent and operating expenses are 30 percent.")
table(s, [["Room", "Beds", "Rent per person per month"], ["Single", f"{3 * A.apartments}", "$1,600"],
          ["Double", f"{2 * A.apartments}", "$1,400"], ["Triple", f"{3 * A.apartments}", "$1,300"]],
      0.7, 1.7, 6.2, 16)
table(s, [["Assumption", "Value"], ["Lease / retail", "9 months / $4 per SF"],
          ["Vacancy / expenses", "3% / 30%"], ["Rent growth / cap rate", "3% / 6.3%"],
          ["Cost per gross SF", f"${A.cost_per_gsf:,.0f}"], ["Build / hold", "3 / 10 years"]],
      7.3, 1.7, 5.3, 16, 1.2)
text(s, "Cost basis: UC San Diego Ridge Walk North, $683M for 934,000 gross SF (UC Regents, March 2023). "
        "Our team's earlier assumption was $450.", 0.7, 5.3, 11.8, 0.9, 14)

s = slide("10-year cash flow",
          f"Net operating income starts at {money(rows[0]['noi'])} and reaches {money(rows[-1]['noi'])} "
          "in year ten with 3 percent annual growth.")
table(s, [["$M"] + [f"Y{n}" for n in range(1, 11)]] +
      [[lab] + [f"{row[k] / 1e6:.1f}" for row in rows] for lab, k in
       [("Residential", "residential"), ("Retail", "retail"), ("Gross income", "gross_income"),
        ("Vacancy", "vacancy"), ("Expenses", "opex"), ("NOI", "noi")]], 0.7, 1.7, 11.9, 14, 2.0, 0.5)

s = slide("Returns depend on lease length and cost",
          "Neither a longer lease nor a cheaper build is enough alone. Together they clear the cap "
          "rate. These are unlevered returns before land, taxes and sale costs.")
table(s, [["Scenario", "Yield on cost", "Unlevered IRR", "Clears 6.3%?"]] +
      [[n, f"{returns(a)['yield_on_cost']:.1%}", f"{returns(a)['irr']:.1%}",
        "Yes" if returns(a)["yield_on_cost"] >= a.exit_cap else "No"] for n, a in
       [("Base: 9-month lease, $731", A), ("9-month lease, $450", replace(A, cost_per_gsf=450)),
        ("12-month lease, $731", replace(A, lease_months=12)), ("12-month lease, $450", long_cheap)]],
      0.7, 1.7, 11.9, 18, 1.8, 0.65)
text(s, f"In the base case, rents would need to be about {be:.1f} times higher to match the cap rate.",
     0.7, 5.4, 11.8, 0.6, 18)

s = slide("Recommendation",
          "We would not proceed on the base case. Before going further we would test demand for "
          "12-month leases, get a real cost estimate, confirm the zoning and floor efficiency, and "
          "look at subsidy, since campus housing is not run only for market returns. Thank you.", dark=True)
text(s, "Do not proceed on the base case", 0.7, 1.7, 11.5, 0.8, 28, GOLD, True)
text(s, ["1. Test demand for 12-month leases", "2. Get a current contractor cost estimate",
         "3. Confirm floor area limit and net-to-gross efficiency",
         "4. Model debt, land, taxes, lease-up and sale costs", "5. Explore subsidy or grant funding"],
     0.7, 2.8, 11.5, 3.8, 22, WHITE)

OUT.mkdir(exist_ok=True)
prs.save(OUT / "proposal.pptx")
(OUT / "speaker_script.md").write_text("# Speaker script\n\n" + "\n\n".join(
    f"## {n}. {t}\n\n{body}" for n, (t, body) in enumerate(SCRIPT, 1)) + "\n")
