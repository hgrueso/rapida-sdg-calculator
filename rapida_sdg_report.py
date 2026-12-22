"""One-page PDF summary of an assessment, written for decision makers.

build_pdf(...) returns the PDF as bytes. The app offers it as a download; from the terminal:
    python rapida_sdg_report.py RAPIDA_SDG_calculator_v21.xlsx "Myanmar earthquake, March 2025" summary.pdf
"""
import datetime
import io
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

REPO_URL = "https://github.com/hgrueso/rapida-sdg-calculator"
INTERNAL_REF = "UNDP Crisis Bureau, RAPIDA Crisis-to-SDG Impact Model: methodology note (internal document, December 2026)"
VERSION = "21"

NAVY, GREY, LIGHT, GREEN = colors.HexColor("#1F3864"), colors.HexColor("#595959"), colors.HexColor("#F2F2F2"), colors.HexColor("#E2F0D9")
BASE = dict(fontName="Helvetica", fontSize=9, leading=11.5, textColor=colors.black)
S = {
    "kicker": ParagraphStyle("kicker", **dict(BASE, fontName="Helvetica-Bold", fontSize=8, textColor=NAVY, leading=10)),
    "country": ParagraphStyle("country", **dict(BASE, fontName="Helvetica-Bold", fontSize=24, leading=28, textColor=NAVY)),
    "event": ParagraphStyle("event", **dict(BASE, fontSize=13, leading=16)),
    "lead": ParagraphStyle("lead", **dict(BASE, textColor=GREY)),
    "h": ParagraphStyle("h", **dict(BASE, fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=NAVY, spaceBefore=6, spaceAfter=3)),
    "cell": ParagraphStyle("cell", **BASE),
    "cellb": ParagraphStyle("cellb", **dict(BASE, fontName="Helvetica-Bold")),
    "num": ParagraphStyle("num", **dict(BASE, alignment=TA_RIGHT)),
    "head": ParagraphStyle("head", **dict(BASE, fontName="Helvetica-Bold", textColor=colors.white)),
    "small": ParagraphStyle("small", **dict(BASE, fontSize=8, leading=10, textColor=GREY)),
    "note": ParagraphStyle("note", **dict(BASE, fontSize=8.5, leading=11)),
}
_SWAP = {"−": "-", "×": "x", "≥": "at least ", "≤": "at most ", "δ": "delta", "→": "to", "–": "-", "—": "-"}


def _t(text):
    """Text safe for the built-in PDF fonts, with XML characters escaped."""
    text = "".join(_SWAP.get(ch, ch) for ch in str(text))
    text = text.encode("cp1252", "replace").decode("cp1252")
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _n(v, digits=0, sign=False):
    if v is None:
        return ""
    if digits == 0 and abs(v) < 10 and v != int(v):
        digits = 1
    return f"{v:+,.{digits}f}" if sign else f"{v:,.{digits}f}"


def rapida_lines(inputs, variables):
    """RAPIDA indicators that were reported, as (label, value with unit)."""
    out = []
    for v in variables:
        val = inputs.get(v["key"])
        if isinstance(val, (int, float)) and str(v.get("comes_from") or "").startswith("RAPIDA"):
            unit = v["unit"] or ""
            out.append((v["label"], f"{_n(val, 1 if unit in ('minutes', 'km') else 0)} {unit}".strip()))
    return out


def sdg_lines(rows):
    """Plain-language SDG results, one line per effect, from the engine's rows. Returns (lines, not_estimated)."""
    by = {}
    for r in rows:
        name = r["result"].split(" (")[0] if r["result"].startswith("People per damaged") else r["result"]
        by[name] = r
    val = lambda k: by[k]["value"] if k in by and by[k]["status"] == "Computed" else None
    why = lambda k: by[k]["status"].replace("Needs input: ", "") if k in by and by[k]["status"].startswith("Needs input") else None

    def rng(k, digits=0, sign=False, unit=""):
        """'low to high' for a result whose coefficient has a published 95% interval, else None."""
        r = by.get(k)
        if not r or r["status"] != "Computed" or r.get("low") in ("", None):
            return None
        return f"{_n(r['low'], digits, sign)} to {_n(r['high'], digits, sign)}{unit}"
    span = lambda *parts: (" 95% range: " + "; ".join(p for p in parts if p) + ".") if any(parts) else ""
    lines, missing = [], []

    aff, rate = val("People directly affected"), val("Deaths, missing and directly affected per 100,000")
    if aff is not None:
        text = f"{_n(aff)} people directly affected" + (f", or {_n(rate)} per 100,000 inhabitants (including deaths and missing persons)" if rate is not None else "")
        lines.append(("1.5.1", "People affected by disasters", text, "Estimate", "Counted from damaged buildings, people affected and displaced people."))
    else:
        missing.append(("People affected by disasters (SDG 1.5.1)", why("People directly affected")))

    lo, hi = val("Additional people in poverty, direct-impact scenario"), val("Additional people in poverty, exposure scenario")
    if lo is not None or hi is not None:
        a, b = rng("Additional people in poverty, direct-impact scenario"), rng("Additional people in poverty, exposure scenario")
        ci = lambda r: f" (95% interval: {r})" if r else ""
        if hi is not None:                                               # one central value, with its interval in parentheses
            text = f"{_n(hi)} more people below the poverty line within a year{ci(b)}"
            how = "Everyone living in the affected area."
            if lo is not None:
                how += f" If only people in damaged homes are counted: {_n(lo)}{ci(a)}."
        else:
            text = f"{_n(lo)} more people below the poverty line within a year{ci(a)}"
            how = "Only people in damaged homes."
        lines.append(("1.2.1", "Poverty", text, "Estimate", how))
    else:
        missing.append(("Poverty (SDG 1.2.1)", why("Additional people in poverty, exposure scenario")))

    births = [(k, val(k)) for k in ("Change in births in a health facility, from travel time", "Change in births in a health facility, from the 60-minute walking catchment",
                                    "Change in births in a health facility, from road distance (alternative)")]
    got = next(((k, v) for k, v in births if v is not None), None)
    if got:
        lines.append(("3.1.2", "Births with skilled care", f"{_n(got[1], 1, True)} percentage points in births that take place in a health facility", "Proxy",
                      "From the longer trip to a working health facility after the event." + span(rng(got[0], 1, True))))
    else:
        missing.append(("Births in a health facility (SDG 3.1.2)", why(births[0][0])))

    years = val("Debris, in years of normal municipal waste (Y)")
    if years is not None:
        lines.append(("11.6.1", "Waste management", f"Building debris equals {_n(years, 1)} years of the area's normal municipal waste", "Context",
                      "Shows the pressure on the waste system. It is not a change in the indicator."))
    else:
        missing.append(("Debris and waste management (SDG 11.6.1)", why("Debris, in years of normal municipal waste (Y)")))

    ds = val("Change in years of schooling")
    if ds is not None:
        lines.append(("4.1.2", "Completing school", f"{_n(ds, 3, True)} years of schooling for children in the area, over the long term", "Proxy",
                      "Based on one study of cities destroyed in war, so it carries wide uncertainty." + span(rng("Change in years of schooling", 3, True))))
        de, dw, dm = val("Change in adult earnings of the same children"), val("Change in adult earnings, women"), val("Change in adult earnings, men")
        if de is not None:
            by_sex = f" (women {_n(dw, 2, True)}%, men {_n(dm, 2, True)}%)" if dw is not None and dm is not None else ""
            lines.append(("8.5.1", "Earnings", f"{_n(de, 2, True)}% in the adult earnings of the same children{by_sex}", "Proxy", "Long-term effect of the schooling loss." + span(rng("Change in adult earnings of the same children", 2, True, "%"))))
    else:
        missing.append(("Schooling and earnings (SDG 4.1.2 and 8.5.1)", why("Change in years of schooling")))

    loss, dc, hrs = val("Crop loss"), val("Change in consumption of farming households"), val("Rise in children's working hours, no buffer")
    if dc is not None:
        lines.append(("1.2.1", "Poverty in farming households", f"{_n(dc, 1, True)}% in the consumption of farming households, after a crop loss of {_n(loss, 0)}%", "Proxy",
                      "Cropland area stands in for the harvest lost." + span(rng("Change in consumption of farming households", 1, True, "%"))))
        if hrs is not None:
            lines.append(("8.7.1", "Child labour", f"Children in farming households work {_n(hrs, 0, True)}% more hours", "Proxy", "Where households have no savings or credit to fall back on." + span(rng("Rise in children's working hours, no buffer", 0, True, "%"))))
    else:
        missing.append(("Farming households and child labour (SDG 1.2.1 and 8.7.1)", why("Crop loss")))

    dm_, kids = val("Change in the share at minimum proficiency, displaced children"), val("Displaced children")
    if dm_ is not None:
        who = f" ({_n(kids)} displaced children)" if kids is not None else ""
        lines.append(("4.1.1", "Learning", f"{_n(dm_, 1, True)} percentage points in the share of displaced children who reach minimum proficiency{who}", "Proxy", "Effect in the first year after displacement." + span(rng("Change in the share at minimum proficiency, displaced children", 1, True))))
    else:
        missing.append(("Learning of displaced children (SDG 4.1.1)", why("Change in the share at minimum proficiency, displaced children")))

    p, pl, ph = (val("Displaced people in poverty above the comparison rate" + s) for s in ("", ", low scenario", ", high scenario"))
    if p is not None:
        rng = f" (scenarios: {_n(pl)} to {_n(ph)})" if pl is not None and ph is not None else ""
        lines.append(("1.2.1", "Poverty among displaced people", f"{_n(p)} displaced people in poverty above the rate of the people around them{rng}", "Proxy",
                      "An assumed gap taken from surveys in other countries, not a measured effect."))
    else:
        missing.append(("Poverty among displaced people (SDG 1.2.1)", why("Displaced people in poverty above the comparison rate")))
    return lines, [(a, b) for a, b in missing if b]


def build_pdf(country, event, inputs, variables, rows, overrides=None, params=None, assessment=None, repo_url=REPO_URL, today=None):
    today = today or datetime.date.today()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=11 * mm, bottomMargin=11 * mm,
                            title=f"Crisis-to-SDG impact summary: {country or assessment or ''}", author="RAPIDA Crisis-to-SDG calculator")
    W = A4[0] - 32 * mm
    P = lambda text, style="cell": Paragraph(_t(text), S[style])
    story = [P("CRISIS-TO-SDG IMPACT SUMMARY", "kicker"), Spacer(1, 2 * mm), P(country or assessment or "Assessment", "country"),
             P(event or "", "event"), Spacer(1, 2 * mm),
             P("What the rapid assessment (RAPIDA) measured, and what it could mean for the Sustainable Development Goals (SDGs). "
               "The figures are indicative scenarios to support recovery planning.", "lead"), Spacer(1, 3 * mm)]
    grid = [("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFBFBF")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]

    story.append(P("1. What the assessment found", "h"))
    found = rapida_lines(inputs, variables)
    if found:
        data = [[P("RAPIDA indicator", "head"), P("Value", "head")]] + [[P(a), P(b, "num")] for a, b in found]
        story.append(Table(data, colWidths=[W * 0.68, W * 0.32], style=TableStyle(grid), repeatRows=1))
    else:
        story.append(P("No RAPIDA indicators have been entered yet."))

    story.append(P("2. What it could mean for the SDGs", "h"))
    lines, missing = sdg_lines(rows)
    if lines:
        data = [[P("SDG indicator", "head"), P("Projected effect", "head"), P("Type", "head"), P("Basis", "head")]]
        for code, title, text, typ, how in lines:
            data.append([P(f"{code}  {title}", "cellb"), P(text), P(typ), P(how, "small")])
        story.append(Table(data, colWidths=[W * 0.20, W * 0.36, W * 0.09, W * 0.35], repeatRows=1,
                           style=TableStyle(grid + [("BACKGROUND", (1, 1), (1, -1), GREEN)])))
        story.append(Spacer(1, 1.5 * mm))
        story.append(P("Type. Estimate: expressed in the unit of the SDG indicator. Proxy: a quantity that drives the indicator, such as consumption, test scores or working hours. "
                       "Context: pressure on a system, with no estimated change in the indicator.", "small"))
    else:
        story.append(P("No SDG result can be calculated yet from the indicators entered."))
    if missing:
        story.append(Spacer(1, 2 * mm))
        story.append(P("Not estimated yet, for lack of data: " + "; ".join(f"{a} (needs {b})" for a, b in missing) + ".", "small"))

    story.append(P("How to read these numbers", "h"))
    notes = ["They are indicative scenarios for recovery planning and prioritisation, not measurements.",
             "They apply relationships found in published studies of other crises. Their accuracy depends on how well that evidence fits this country.",
             "Each line describes a different effect on a different group of people, so the figures should not be added up.",
             "They have not yet been tested against data collected after this event.",
             "The 95% range is the confidence interval of the coefficient in the source study. It leaves out the uncertainty of applying that study to this country. "
             "When an interval crosses zero, the range stops at zero: the study cannot rule out no effect."]
    if overrides and params:
        names = {p["id"]: p["pathway"] for p in params}
        notes.append("Coefficients changed from their default value for this summary: " + "; ".join(f"{names.get(k, k)} = {v:g}" for k, v in overrides.items()) + ".")
    box = Table([[[P("- " + n, "note") for n in notes]]], colWidths=[W], style=TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LEFTPADDING", (0, 0), (-1, -1), 7),
                                                                                             ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    story += [box, Spacer(1, 3 * mm),
              P(f"Methodology, formulas and sources: {repo_url}", "small"),
              P(f"Internal reference: {INTERNAL_REF}.", "small"),
              P(f"Produced on {today.day} {today:%B %Y} with the RAPIDA Crisis-to-SDG calculator, version {VERSION}"
                + (f". Assessment: {assessment}." if assessment else "."), "small")]
    doc.build(story)
    return buf.getvalue()


if __name__ == "__main__":
    import rapida_sdg_pipeline as eng
    book, name, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    model = eng.load(book)
    a = model.assessments[name]
    rows = eng.run(name, a, model.params, model.overrides)
    open(dst, "wb").write(build_pdf(a.get("country"), a.get("event"), a, model.variables, rows, model.overrides, model.params, assessment=name))
    print("written:", dst)
