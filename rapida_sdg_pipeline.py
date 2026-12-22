"""RAPIDA Crisis-to-SDG pipeline.

Reads the standard input template (sheet "Assessments") and the parameter library (sheet "Parameters")
from the calculator workbook, applies the ten pathways of the methodology to every assessment,
and writes one tidy table of results. The Streamlit app (rapida_sdg_app.py) uses the same functions.

Usage:  python rapida_sdg_pipeline.py RAPIDA_SDG_calculator_v21.xlsx results.csv [--sheet]

With --sheet, the results are also written into the workbook as the sheet "Pipeline_results".
Values typed in the Override column of the Calculator sheet are applied to every assessment.

Each result also carries a low and a high value where the source study reports a standard error or a 95% confidence
interval for its coefficient (columns Low and High of the Parameters sheet). The interval is the same formula run with
the two ends of the published interval. When an interval crosses zero, it stops at zero. It reflects the precision of the study only.
"""
import csv, math, re, sys
from collections import namedtuple
from statistics import NormalDist, StatisticsError
import openpyxl

Model = namedtuple("Model", "assessments sources variables params overrides")
REGIONS = ["East Asia and Pacific", "Europe and Central Asia", "Latin America and the Caribbean", "Middle East and North Africa",
           "North America", "South Asia", "Sub-Saharan Africa"]
SETTINGS = ["Urban", "Rural", "Mixed"]
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)


def load(path):
    """path: file name or file-like object of the calculator workbook."""
    wb = openpyxl.load_workbook(path, data_only=False)
    ws = wb["Assessments"]
    head = {c: ws.cell(3, c).value for c in range(1, ws.max_column + 2)}
    meta = {str(v).strip().lower(): c for c, v in head.items() if v}
    c_group, c_from = meta.get("formula group") or meta.get("group") or 4, meta.get("comes from")
    variables = [dict(key=ws.cell(r, 1).value, label=ws.cell(r, 2).value, unit=ws.cell(r, 3).value, group=ws.cell(r, c_group).value,
                      comes_from=ws.cell(r, c_from).value if c_from else "", row=r)
                 for r in range(4, ws.max_row + 1) if isinstance(ws.cell(r, 1).value, str) and re.fullmatch(r"[a-z0-9_]+", ws.cell(r, 1).value)]
    assessments, sources = {}, {}
    for c in range(2, ws.max_column + 1):                               # an assessment is a value column followed by its Source column
        name = head.get(c)
        if not name or head.get(c + 1) != "Source":
            continue
        vals = {v["key"]: ws.cell(v["row"], c).value for v in variables}
        if any(num(x) for x in vals.values()):                           # skip empty templates
            assessments[name] = vals
            sources[name] = {v["key"]: ws.cell(v["row"], c + 1).value for v in variables}
    params = []
    for r in wb["Parameters"].iter_rows(min_row=2, values_only=True):
        if r[0] and num(r[7]):
            low, high = (float(r[i]) if len(r) > i and num(r[i]) else None for i in (14, 15))    # 95% interval of the coefficient, where published
            params.append(dict(id=r[0], pathway=r[1], paper=r[2], country=r[3], region=r[4], setting=r[5], coef=float(r[7]), unit=r[8],
                               form=r[9] or "Linear", priority=float(r[11] or 1), low=low, high=high))
    overrides = {}
    if "Calculator" in wb.sheetnames:                                    # column K holds the parameter id, column H the override
        for r in wb["Calculator"].iter_rows(min_col=8, max_col=11, values_only=True):
            if isinstance(r[3], str) and r[3] in {p["id"] for p in params} and num(r[0]):
                overrides[r[3]] = float(r[0])
    return Model(assessments, sources, variables, params, overrides)


def choose(params, region, setting, overrides=None):
    """One parameter per pathway. Highest score wins: 2 points for the same region, 1 for the same setting,
    a global average ahead of an estimate from another region, and a small bonus for stronger research design."""
    overrides = overrides or {}
    def score(p):
        base = 1.5 if p["region"] == "Global" else 2 * (p["region"] == region) + (p["setting"] == setting)
        return base + (10 - p["priority"]) / 100
    out = {}
    for pid in dict.fromkeys(p["id"] for p in params):
        best = max((p for p in params if p["id"] == pid), key=score)     # max keeps the first of equal scores, as MATCH does in Excel
        if best["region"] == "Global":
            label = "Global value"
        else:
            label = {(True, True): "Same region and setting", (True, False): "Same region, other setting",
                     (False, True): "Other region, same setting", (False, False): "Other region and setting"}[(best["region"] == region, best["setting"] == setting)]
        value, low, high = best["coef"], best.get("low"), best.get("high")
        if low is not None and value > 0: low = max(0.0, low)            # an interval that crosses zero stops at zero
        if high is not None and value < 0: high = min(0.0, high)
        if overrides.get(pid) is not None:                               # a value typed by the user has no published interval
            value, label, low, high = float(overrides[pid]), "Overridden by the user", None, None
        out[pid] = dict(best, value=value, default=best["coef"], label=label, low=value if low is None else low, high=value if high is None else high,
                        has_interval=low is not None and high is not None)
    return out


def validate(a):
    """Plain-language warnings about inputs that are out of range. Results are still calculated."""
    g = lambda k: a.get(k) if num(a.get(k)) else None
    w = []
    for k, v in a.items():
        if num(v) and v < 0: w.append(f"{k}: cannot be negative")
    for k in ("residential_share", "account_ownership", "crop_damage_factor"):
        if g(k) is not None and not 0 <= g(k) <= 1: w.append(f"{k}: must be between 0 and 1")
    for k in ("facility_births", "min_proficiency"):
        if g(k) is not None and not 0 < g(k) < 100: w.append(f"{k}: must be above 0 and below 100")
    for k in ("population_exposed", "national_population", "household_size", "households_per_building", "buildings_exposed", "cropland_total",
              "landfill_remaining_t", "clearance_t_day", "msw_kg_day"):
        if g(k) is not None and g(k) <= 0: w.append(f"{k}: must be above 0")
    for small, big in (("children_exposed", "population_exposed"), ("pop60_before", "population_exposed"), ("pop60_after", "population_exposed"),
                       ("cropland_damaged", "cropland_total"), ("cropland_exposed", "cropland_total"), ("population_exposed", "national_population"),
                       ("buildings_damaged", "buildings_exposed")):
        if g(small) is not None and g(big) is not None and g(small) > g(big): w.append(f"{small}: larger than {big}")
    return w


def run(name, a, params, overrides=None):
    """All results for one assessment, as a list of dictionaries. a: dictionary of inputs by key.
    Each row has the central value and, where the coefficient has a published 95% interval, low and high."""
    P = choose(params, a.get("region"), a.get("setting"), overrides)
    rows, lows, highs = (_calc(name, a, P, end) for end in ("value", "low", "high"))
    for r, lo, hi in zip(rows, lows, highs):                             # the same formulas, with every coefficient at one end of its interval
        v1, v2 = lo["value"], hi["value"]
        if num(r["value"]) and num(v1) and num(v2) and abs(v1 - v2) > 1e-12 * max(1, abs(v1)):
            r["low"], r["high"] = min(v1, v2), max(v1, v2)
    return rows


def _calc(name, a, P, end="value"):
    """One pass of all formulas. end: which end of each coefficient's interval to use ("value" is the central estimate)."""
    g = lambda k: a.get(k) if num(a.get(k)) else None
    c = lambda pid: P[pid][end]
    out = []

    def add(pathway, result, unit, sdg, typ, pid, needs, msg, fn):
        """needs: input keys that must be filled (zero counts as filled). fn returns the value, or a 'Needs input' text."""
        par = P.get(pid)
        row = dict(assessment=name, pathway=pathway, result=result, value="", low="", high="", unit=unit, sdg_indicator=sdg, type_of_result=typ, status="Computed",
                   parameter=par["paper"] if par else "", parameter_value=par["value"] if par else "", match=par["label"] if par else "")
        if any(g(k) is None for k in needs):
            row["status"] = "Needs input: " + msg
        else:
            try:
                v = fn()
                if isinstance(v, str): row["status"] = v
                else: row["value"] = v
            except (ZeroDivisionError, ValueError, OverflowError, StatisticsError, TypeError):
                row["status"] = "Check inputs"
        out.append(row)
        return row["value"] if row["value"] != "" else None

    D151, D121, PROXY, CONTEXT = "Direct SDG estimate", "Direct SDG estimate", "SDG-related proxy", "Contextual indicator"
    B, N, T = g("buildings_damaged"), g("population_exposed"), g("debris_t")

    # 1. buildings to SDG 1.5.1
    h = g("household_size") if g("household_size") is not None else 5
    if g("residential_share") is not None and g("households_per_building") is not None:
        how, ppb_fn = "census: s x u x h", lambda: g("residential_share") * g("households_per_building") * h
    elif g("buildings_exposed") is not None and N is not None:
        how, ppb_fn = "RAPIDA ratio: population exposed / buildings exposed", lambda: N / g("buildings_exposed")
    else:
        how, ppb_fn = "default: one household per building", lambda: h
    ppb = add(1, f"People per damaged building ({how})", "people", "1.5.1", D151, None, ["buildings_damaged"], "buildings damaged", ppb_fn)
    A = add(1, "People in damaged dwellings (A)", "people", "1.5.1", D151, None, ["buildings_damaged"], "buildings damaged", lambda: B * ppb)
    counts = [x for x in (A, g("people_affected"), g("displaced")) if x is not None]
    some = "buildings damaged, or people affected or displaced"
    aff = add(1, "People directly affected", "people", "1.5.1", D151, None, [], some, lambda: max(counts) if counts else "Needs input: " + some)
    add(1, "Deaths, missing and directly affected per 100,000", "per 100,000", "1.5.1", D151, None, ["national_population"], "national population",
        lambda: ((g("deaths") or 0) + (g("missing") or 0) + aff) / g("national_population") * 1e5 if aff is not None else "Needs input: " + some)

    # 2. buildings to SDG 1.2.1: two scenarios
    add(2, "Additional people in poverty, direct-impact scenario", "people", "1.2.1", D121, "P2D", ["buildings_damaged"], "buildings damaged", lambda: A * c("P2D") / 100)
    add(2, "Additional people in poverty, exposure scenario", "people", "1.2.1", D121, "P2E", ["population_exposed"], "population exposed", lambda: N * c("P2E") / 100)

    # 3. roads and health facilities to SDG 3.1.2: travel time, 60-minute walking catchment, or road distance
    p0 = g("facility_births")
    lab3 = "Change in births in a health facility"
    def after_odds(odds_ratio):                       # share of facility births after multiplying the odds, in %
        odds = p0 / (100 - p0) * odds_ratio
        return odds / (1 + odds) * 100
    nb = "Needs input: facility births"
    add(3, lab3 + ", from travel time", "points", "3.1.2", PROXY, "P3T", ["time_before", "time_after"], "travel time before and after (road connectivity analysis)",
        lambda: nb if p0 is None else after_odds(c("P3T") ** ((g("time_after") - g("time_before")) / 60)) - p0)
    add(3, lab3 + ", from the 60-minute walking catchment", "points", "3.1.2", PROXY, "P3C", ["pop60_before", "pop60_after", "population_exposed"],
        "people within a 60-minute walk before and after, and population exposed",
        lambda: nb if p0 is None else (g("pop60_before") - g("pop60_after")) / N * (after_odds(1 / c("P3C")) - p0))
    def by_distance():
        d0, d1, form = g("road_km_before"), g("road_km_after"), P["P3D"]["form"]
        if form == "Linear": return c("P3D") * (d1 - d0)
        if p0 is None: return nb
        return after_odds(c("P3D") ** (math.log2(d1 / d0) if form == "Odds per doubling" else (d1 - d0) / 10)) - p0
    add(3, lab3 + ", from road distance (alternative)", "points", "3.1.2", PROXY, "P3D", ["road_km_before", "road_km_after"], "road distance before and after", by_distance)

    # 4. debris to SDG 11.6.1 (context)
    w = g("msw_kg_day")
    msw = add(4, "Normal municipal waste of the affected area", "tonnes per year", "11.6.1", CONTEXT, None, ["population_exposed", "msw_kg_day"],
              "population exposed and municipal waste per person", lambda: w * N * 365 / 1000)
    add(4, "Debris, in years of normal municipal waste (Y)", "years", "11.6.1", CONTEXT, None, ["debris_t", "population_exposed", "msw_kg_day"],
        "building debris, population exposed and municipal waste per person", lambda: T / msw)
    add(4, "Share of remaining landfill capacity taken by debris (S)", "%", "11.6.1", CONTEXT, None, ["debris_t", "landfill_remaining_t"],
        "remaining landfill capacity (local)", lambda: T / g("landfill_remaining_t") * 100)
    add(4, "Time needed to clear the debris (C)", "days", "11.6.1", CONTEXT, None, ["debris_t", "clearance_t_day"], "clearance capacity (local)", lambda: T / g("clearance_t_day"))

    # 5 and 6. debris to SDG 4.1.2, then SDG 8.5.1 by sex
    dn, dmsg = ["debris_t", "population_exposed"], "building debris and population exposed"
    rub = add(5, "Rubble per person", "cubic metres", "4.1.2", PROXY, "P5B", dn, dmsg, lambda: T / c("P5B") / N)
    dS = add(5, "Change in years of schooling", "years", "4.1.2", PROXY, "P5", dn, dmsg, lambda: c("P5") * rub)
    add(6, "Change in adult earnings of the same children", "%", "8.5.1", PROXY, "P6", dn, dmsg, lambda: c("P6") * dS)
    add(6, "Change in adult earnings, women", "%", "8.5.1", PROXY, "P6", dn, dmsg, lambda: (c("P6") + c("P6G") / 2) * dS)
    add(6, "Change in adult earnings, men", "%", "8.5.1", PROXY, "P6", dn, dmsg, lambda: (c("P6") - c("P6G") / 2) * dS)

    # 7 and 8. crops to SDG 1.2.1 and SDG 8.7.1
    nc = "Needs input: cropland"
    def crop_loss():
        cd, ce, ct = g("cropland_damaged"), g("cropland_exposed"), g("cropland_total")
        if ct is None: return nc
        if cd is not None: return cd / ct * 100
        if ce is not None: return (1 if g("crop_damage_factor") is None else g("crop_damage_factor")) * ce / ct * 100
        return nc
    L = add(7, "Crop loss", "%", "1.2.1", PROXY, None, [], "cropland", crop_loss)
    add(7, "Change in consumption of farming households", "%", "1.2.1", PROXY, "P7", [], "cropland", lambda: nc if L is None else c("P7") * L)
    add(8, "Rise in children's working hours, no buffer", "%", "8.7.1", PROXY, "P8", [], "cropland", lambda: nc if L is None else (c("P8") if L > 0 else 0))
    add(8, "Rise in children's working hours, adjusted for account ownership (sensitivity)", "%", "8.7.1", PROXY, "P8", [], "cropland",
        lambda: nc if L is None else ("Needs input: account ownership" if g("account_ownership") is None
                                      else (c("P8") * (1 - c("P8B") / 100 * g("account_ownership")) if L > 0 else 0)))

    # 9. displaced children to SDG 4.1.1 (exact shift of a normal distribution)
    D = g("displaced")
    add(9, "Displaced children", "children", "4.1.1", PROXY, None, ["displaced", "children_exposed", "population_exposed"], "displaced people and children exposed",
        lambda: D * g("children_exposed") / N)
    nd = NormalDist()
    add(9, "Change in the share at minimum proficiency, displaced children", "points", "4.1.1", PROXY, "P9", ["displaced", "min_proficiency"],
        "displaced people and minimum proficiency", lambda: (nd.cdf(nd.inv_cdf(g("min_proficiency") / 100) + c("P9")) - g("min_proficiency") / 100) * 100)

    # 10. displaced people to SDG 1.2.1: assumed poverty gap against the comparison population
    for pid, suffix in (("P10", ""), ("P10L", ", low scenario"), ("P10H", ", high scenario")):
        add(10, "Displaced people in poverty above the comparison rate" + suffix, "people", "1.2.1", PROXY, pid, ["displaced"], "displaced people", lambda pid=pid: D * c(pid) / 100)
    return out


def run_all(model, overrides=None):
    ov = dict(model.overrides, **(overrides or {}))
    return [r for name, a in model.assessments.items() for r in run(name, a, model.params, ov)]


def write_csv(rows, dst):
    with open(dst, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)


def write_sheet(path, rows):
    """Adds the results to the workbook as the sheet Pipeline_results, one column per assessment."""
    import datetime, re
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = openpyxl.load_workbook(path)
    if "Pipeline_results" in wb.sheetnames: del wb["Pipeline_results"]
    names = list(dict.fromkeys(r["assessment"] for r in rows))
    ws = wb.create_sheet("Pipeline_results", 2)
    ws["A1"] = "Results for all assessments, written by rapida_sdg_pipeline.py"; ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Static values from the run of {datetime.date.today():%d %B %Y}. Run the script again after changing the Assessments or Parameters sheets."
    ws["A3"] = ("This sheet is written by the script and does not update by itself: run the script again after a change. Low and High are the two ends of the 95% confidence "
                "interval of the published coefficient, carried through the same formula. When an interval crosses zero, it stops at zero. Empty where the study reports none. The Calculator sheet shows them as live formulas.")
    heads = [h for n in names for h in (n, "Low (95%)", "High (95%)")]
    SDG_NAME = {"1.2.1": "Poverty", "1.5.1": "People affected by disasters", "3.1.2": "Births with skilled care", "4.1.1": "Minimum proficiency in reading and mathematics",
                "4.1.2": "Completion rate", "8.5.1": "Earnings", "8.7.1": "Child labour", "11.6.1": "Waste management"}
    sdg_label = lambda code: f"SDG {code} {SDG_NAME.get(str(code), '')}".strip()
    for col, head in enumerate(["Pathway", "SDG indicator", "Result", "Unit"] + heads + ["Type of result"], start=1):
        x = ws.cell(4, col, head); x.font = Font(bold=True); x.fill = PatternFill("solid", fgColor="D9E2F3"); x.alignment = Alignment(wrap_text=True, vertical="top")
    key = lambda r: (int(r["pathway"]), re.sub(r" \((RAPIDA ratio|default|census).*\)$", "", r["result"]))
    i = 5
    for k in dict.fromkeys(key(r) for r in sorted(rows, key=lambda r: int(r["pathway"]))):
        grp = {r["assessment"]: r for r in rows if key(r) == k}; first = next(iter(grp.values()))
        ws.cell(i, 1, k[0]); ws.cell(i, 2, sdg_label(first["sdg_indicator"])); ws.cell(i, 3, k[1]); ws.cell(i, 4, first["unit"])
        for c in (2, 3): ws.cell(i, c).alignment = Alignment(wrap_text=True, vertical="top")
        for j, n in enumerate(names):
            r = grp.get(n); cell = ws.cell(i, 5 + 3 * j); cell.alignment = Alignment(horizontal="right", wrap_text=True, vertical="top")
            if r is None: cell.value = "Needs input"
            elif r["value"] in ("", None): cell.value = r["status"]
            else:
                v = float(r["value"]); cell.value = v; cell.number_format = "#,##0" if abs(v) >= 100 else "0.00" if abs(v) >= 1 else "0.000"
                if r.get("low") not in ("", None):
                    for k, end in enumerate(("low", "high")):
                        x = ws.cell(i, 6 + 3 * j + k, float(r[end])); x.number_format = cell.number_format
                        x.alignment = Alignment(horizontal="right", vertical="top"); x.font = Font(color="595959")
        ws.cell(i, 5 + 3 * len(names), first["type_of_result"])
        i += 1
    from openpyxl.utils import get_column_letter
    widths = [9, 26, 52, 14] + [24, 12, 12] * len(names) + [22]
    for col, width in enumerate(widths, start=1): ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "E5"
    wb.save(path)


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    model = load(src)
    if model.overrides:
        print("Overrides from the Calculator sheet, applied to every assessment:", ", ".join(f"{k} = {v:g}" for k, v in model.overrides.items()))
    rows = run_all(model)
    write_csv(rows, dst)
    if "--sheet" in sys.argv:
        write_sheet(src, rows)
    for name, a in model.assessments.items():
        sub = [r for r in rows if r["assessment"] == name]
        print(f"{name}: {sum(r['status'] == 'Computed' for r in sub)} results computed, {sum(r['status'] != 'Computed' for r in sub)} waiting for inputs")
        for msg in validate(a):
            print("   check:", msg)
