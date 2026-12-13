"""Student housing pro forma: program, area check, 10-year cash flow, returns."""
from dataclasses import dataclass, replace

BEDS_PER_APT = 8          # 3 singles + 1 double + 1 triple
APT_SF = 2300             # bedrooms 1,300 + living 500 + baths 300 + circulation 200
SHARED_SF = 30_700        # office, study rooms, gyms, lounges
CAFE_DINING_SF = 3_800


@dataclass(frozen=True)
class Assumptions:
    apartments: int = 257
    lot_sf: float = 217_800
    far: float = 3.6
    efficiency: float = 0.80                     # net SF / gross SF (assumption)
    rent_single: float = 1600                    # per person per month
    rent_double: float = 1400
    rent_triple: float = 1300
    lease_months: int = 9
    retail_rent_sf: float = 4.0                  # per SF per month, 12 months
    vacancy: float = 0.03
    opex: float = 0.30                           # share of effective income
    rent_growth: float = 0.03                    # expenses grow with income
    exit_cap: float = 0.063
    cost_per_gsf: float = 683e6 / 934_000        # UCSD Ridge Walk North budget
    build_years: int = 3
    hold_years: int = 10


AS_PROPOSED = Assumptions(apartments=300)
FIT_TO_SITE = Assumptions()


def program(a):
    net = a.apartments * APT_SF + SHARED_SF + CAFE_DINING_SF
    gross = net / a.efficiency
    allowed = a.lot_sf * a.far
    return {"beds": a.apartments * BEDS_PER_APT, "net_sf": net, "gross_sf": gross,
            "allowed_gsf": allowed, "fits": gross <= allowed}


def year_one(a):
    monthly = a.apartments * (3 * a.rent_single + 2 * a.rent_double + 3 * a.rent_triple)
    residential = monthly * a.lease_months
    retail = CAFE_DINING_SF * a.retail_rent_sf * 12
    gross = residential + retail
    vacancy = gross * a.vacancy
    opex = (gross - vacancy) * a.opex
    return {"residential": residential, "retail": retail, "gross_income": gross,
            "vacancy": vacancy, "opex": opex, "noi": gross - vacancy - opex}


def cash_flow(a):
    base = year_one(a)
    return [{"year": y + 1, **{k: v * (1 + a.rent_growth) ** y for k, v in base.items()}}
            for y in range(a.hold_years)]


def irr(flows, lo=-0.99, hi=1.0):
    def npv(r):
        return sum(f / (1 + r) ** t for t, f in enumerate(flows))
    if npv(lo) * npv(hi) > 0:
        raise ValueError("IRR outside search range")
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if npv(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def returns(a):
    cost = program(a)["gross_sf"] * a.cost_per_gsf
    rows = cash_flow(a)
    noi = [r["noi"] for r in rows]
    exit_value = noi[-1] * (1 + a.rent_growth) / a.exit_cap
    flows = [-cost / a.build_years] * a.build_years + noi
    flows[-1] += exit_value
    return {"cost": cost, "noi_y1": noi[0], "yield_on_cost": noi[0] / cost,
            "value_at_cap": noi[0] / a.exit_cap, "exit_value": exit_value,
            "irr": irr(flows)}


def breakeven_rent_multiple(a):
    """Rent multiplier at which year 1 yield on cost equals the cap rate."""
    lo, hi = 0.1, 10.0
    for _ in range(100):
        m = (lo + hi) / 2
        b = replace(a, rent_single=a.rent_single * m, rent_double=a.rent_double * m,
                    rent_triple=a.rent_triple * m)
        lo, hi = (m, hi) if returns(b)["yield_on_cost"] < a.exit_cap else (lo, m)
    return m
