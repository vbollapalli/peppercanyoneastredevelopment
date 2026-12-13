"""Build the v4 pro forma workbook with live formulas."""
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from pce.model import FIT_TO_SITE as A

wb = Workbook()
HEAD = PatternFill("solid", fgColor="1F3864")
WHITE, BLUE, BOLD = Font(color="FFFFFF", bold=True), Font(color="0000FF"), Font(bold=True)


def header(ws, row, values):
    for c, v in enumerate(values, 1):
        cell = ws.cell(row, c, v)
        cell.fill, cell.font = HEAD, WHITE


i = wb.active
i.title = "Inputs"
header(i, 1, ["Input", "Value", "Source / note"])
inputs = [
    ("Apartments (8 beds each)", A.apartments, "257 fits FAR; v3 used 300", "0"),
    ("Lot size SF", A.lot_sf, "Class assumption", "#,##0"),
    ("FAR", A.far, "Class assumption", "0.00"),
    ("Efficiency (net / gross)", A.efficiency, "Assumption", "0%"),
    ("Single rent / person / month", A.rent_single, "v3", "$#,##0"),
    ("Double rent / person / month", A.rent_double, "v3", "$#,##0"),
    ("Triple rent / person / month", A.rent_triple, "v3", "$#,##0"),
    ("Residential lease months", A.lease_months, "v3", "0"),
    ("Retail rent / SF / month", A.retail_rent_sf, "v3", "$0.00"),
    ("Vacancy", A.vacancy, "Deck", "0%"),
    ("Operating expenses", A.opex, "Deck; share of effective income", "0%"),
    ("Rent growth", A.rent_growth, "Deck", "0%"),
    ("Exit cap rate", A.exit_cap, "Deck", "0.00%"),
    ("Development cost / gross SF", round(A.cost_per_gsf, 2),
     "UCSD Ridge Walk North: $683M budget / 934,000 GSF (Regents, Mar 2023). Team assumption: $450", "$#,##0"),
]
for r, (name, val, note, fmt) in enumerate(inputs, 2):
    i.append([name, val, note])
    i.cell(r, 2).font, i.cell(r, 2).number_format = BLUE, fmt
# B2 apts, B3 lot, B4 FAR, B5 eff, B6-8 rents, B9 months, B10 retail,
# B11 vacancy, B12 opex, B13 growth, B14 cap, B15 cost

p = wb.create_sheet("Space Program")
header(p, 1, ["Space", "Count", "SF each", "Total SF"])
rows = [("1-bed single", "=3*Inputs!B2", 200), ("2-bed double", "=Inputs!B2", 300),
        ("3-bed triple", "=Inputs!B2", 400), ("Living room + kitchen", "=Inputs!B2", 500),
        ("Bathroom", "=3*Inputs!B2", 100), ("Entry / hall / storage", "=Inputs!B2", 200),
        ("Office", 1, 700), ("Study room", 10, 800), ("Gym", 2, 2000),
        ("Common lounge", 10, 1800), ("Cafe", 2, 900), ("Dining hall", 1, 2000)]
for r, row in enumerate(rows, 2):
    p.append([*row, f"=B{r}*C{r}"])
checks = [("Total beds", "=B2+2*B3+3*B4", "#,##0"), ("Net SF", "=SUM(D2:D13)", "#,##0"),
          ("Gross SF", "=B16/Inputs!B5", "#,##0"), ("Allowed GFA", "=Inputs!B3*Inputs!B4", "#,##0"),
          ("Fits FAR?", '=IF(B17<=B18,"YES","NO")', "General")]
for r, (n, f, fmt) in enumerate(checks, 15):
    p.cell(r, 1, n).font = BOLD
    p.cell(r, 2, f).number_format = fmt

c = wb.create_sheet("Cash Flow")
cols = [chr(ord("B") + n) for n in range(13)]          # B..N = year index 0..12
header(c, 1, ["Year"] + list(range(1, 14)))
labels = ["Residential rent", "Retail rent", "Gross income", "Vacancy", "Operating expenses",
          "NOI", "Development cost", "Sale value", "Unlevered cash flow"]
for r, n in enumerate(labels, 2):
    c.cell(r, 1, n)
for k, col in enumerate(cols):
    op = k - 3                                         # operating year index, 0-based
    if op >= 0:
        g = f"(1+Inputs!$B$13)^{op}"
        c[f"{col}2"] = f"='Space Program'!$B$2*(Inputs!$B$6+2*Inputs!$B$7/1.0*('Space Program'!$B$3/'Space Program'!$B$2*3)+3*Inputs!$B$8*('Space Program'!$B$4/'Space Program'!$B$2*3)/1.0)*0"
        c[f"{col}2"] = (f"=('Space Program'!$B$2*Inputs!$B$6+2*'Space Program'!$B$3*Inputs!$B$7"
                        f"+3*'Space Program'!$B$4*Inputs!$B$8)*Inputs!$B$9*{g}")
        c[f"{col}3"] = f"=('Space Program'!$D$12+'Space Program'!$D$13)*Inputs!$B$10*12*{g}"
    else:
        c[f"{col}2"], c[f"{col}3"] = 0, 0
    c[f"{col}4"] = f"={col}2+{col}3"
    c[f"{col}5"] = f"=-{col}4*Inputs!$B$11"
    c[f"{col}6"] = f"=-({col}4+{col}5)*Inputs!$B$12"
    c[f"{col}7"] = f"={col}4+{col}5+{col}6"
    c[f"{col}8"] = "=-'Space Program'!$B$17*Inputs!$B$15/3" if op < 0 else 0
    c[f"{col}9"] = f"={col}7*(1+Inputs!$B$13)/Inputs!$B$14" if op == 9 else 0
    c[f"{col}10"] = f"={col}7+{col}8+{col}9"
    for r in range(2, 11):
        c[f"{col}{r}"].number_format = '$#,##0;($#,##0);-'
for r, (n, f, fmt) in enumerate([
        ("Unlevered IRR", "=IRR(B10:N10)", "0.00%"),
        ("Development cost", "=-SUM(B8:D8)", "$#,##0"),
        ("Year 1 NOI", "=E7", "$#,##0"),
        ("Yield on cost", "=B14/B13", "0.00%")], 12):
    c.cell(r, 1, n).font = BOLD
    c.cell(r, 2, f).number_format = fmt

for ws in wb:
    ws.column_dimensions["A"].width = 30
    for col in "BCDEFGHIJKLMN":
        ws.column_dimensions[col].width = 16
    ws.freeze_panes = "B2"
i.column_dimensions["C"].width = 70
wb.save("docs/pro_forma.xlsx")
