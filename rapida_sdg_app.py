"""RAPIDA Crisis-to-SDG calculator: a simple app on top of rapida_sdg_pipeline.py.

Run it with:  streamlit run rapida_sdg_app.py
The app reads the calculator workbook in this folder (or one you upload), lets you edit inputs and
parameters, and shows the SDG results with the same formulas as the script and the Excel calculator.
"""
import io
from pathlib import Path

import pandas as pd
import streamlit as st

import rapida_sdg_pipeline as eng
import rapida_sdg_report as report

st.set_page_config(page_title="RAPIDA Crisis-to-SDG calculator", layout="wide")
BLANK = "Blank assessment"
CONTEXT_KEYS = ("country", "region", "setting", "event")


@st.cache_data(show_spinner=False)
def load_model(data: bytes):
    return eng.load(io.BytesIO(data))


def fmt(v):
    if v == "" or v is None:
        return ""
    return "0" if v == 0 else f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.2f}" if abs(v) >= 1 else f"{v:.3f}"


def results_table(rows):
    return pd.DataFrame([{"Pathway": r["pathway"], "Result": r["result"], "Value": fmt(r["value"]) if r["status"] == "Computed" else r["status"],
                          "Low (95%)": fmt(r.get("low")), "High (95%)": fmt(r.get("high")), "Unit": r["unit"], "SDG indicator": r["sdg_indicator"], "Type of result": r["type_of_result"],
                          "Paper": r["parameter"], "Match with the assessment": r["match"]} for r in rows])


# ------------------------------------------------------------------ workbook and assessment
st.title("RAPIDA Crisis-to-SDG calculator")
st.caption("Indicative SDG-related scenarios from RAPIDA damage and exposure estimates. Results support recovery planning and prioritisation. "
           "Their accuracy depends on how well the evidence fits the population assessed.")

with st.sidebar:
    st.header("Assessment")
    upload = st.file_uploader("Calculator workbook (optional)", type="xlsx", help="Leave empty to use the workbook that comes with the app.")
    books = sorted(Path(__file__).parent.glob("RAPIDA_SDG_calculator*.xlsx"))
    if upload is None and not books:
        st.error("No workbook found. Upload the calculator workbook to start.")
        st.stop()
    model = load_model(upload.getvalue() if upload is not None else books[-1].read_bytes())
    name = st.selectbox("Assessment", list(model.assessments) + [BLANK])
    base = dict(model.assessments.get(name, {}))
    regions = eng.REGIONS + ["Other"]
    region = st.selectbox("Region", regions, index=regions.index(base["region"]) if base.get("region") in regions else len(regions) - 1,
                          help="Used to choose the paper that best matches the country.", key=f"region-{name}")
    setting = st.selectbox("Setting", eng.SETTINGS, index=eng.SETTINGS.index(base["setting"]) if base.get("setting") in eng.SETTINGS else 2, key=f"setting-{name}")
    country = st.text_input("Country", base.get("country") or "", key=f"country-{name}")
    event = st.text_input("Type of event and date", base.get("event") or "", key=f"event-{name}")

tab_in, tab_par, tab_res, tab_all, tab_about = st.tabs(["1. Inputs", "2. Parameters", "3. Results", "All assessments", "About"])

# ------------------------------------------------------------------ inputs
with tab_in:
    st.write("Numbers reported by RAPIDA and baselines from official sources, grouped by the formula that uses them. Leave a value empty when it is not available: the pathways that need it are skipped.")
    src = model.sources.get(name, {})
    frame = pd.DataFrame([{"key": v["key"], "Variable": v["label"], "Value": base.get(v["key"]) if eng.num(base.get(v["key"])) else None,
                           "Unit": v["unit"], "Formula group": v["group"], "Comes from": v.get("comes_from") or "", "Source": src.get(v["key"]) or ""}
                          for v in model.variables if v["key"] not in CONTEXT_KEYS]).set_index("key")
    frame["Value"] = pd.to_numeric(frame["Value"])
    edited = st.data_editor(frame, key=f"inputs-{name}", hide_index=True, width="stretch", height=560, disabled=["Variable", "Unit", "Formula group", "Comes from"],
                            column_config={"Value": st.column_config.NumberColumn(format="localized")})
    inputs = {k: (None if pd.isna(v) else float(v)) for k, v in edited["Value"].items()}
    inputs.update(region=region, setting=setting)

# ------------------------------------------------------------------ parameters
with tab_par:
    st.write("One coefficient per pathway, chosen by region and setting. Change **Value used** to test another value: the result is then labelled as overridden. "
             "**95% interval** is the confidence interval the source study reports for its coefficient. It gives the Low and High columns of the results.")
    chosen = eng.choose(model.params, region, setting)
    pframe = pd.DataFrame([{"id": pid, "Parameter": p["pathway"], "Value used": model.overrides.get(pid, p["default"]), "Default": p["default"],
                            "95% interval": f"{p['low']:g} to {p['high']:g}" if p["has_interval"] else "Not reported", "Unit": p["unit"],
                            "Paper": p["paper"], "Country": p["country"], "Match with the assessment": p["label"]} for pid, p in chosen.items()]).set_index("id")
    pedited = st.data_editor(pframe, key=f"params-{name}-{region}-{setting}", hide_index=True, width="stretch", height=600,
                             disabled=["Parameter", "Default", "95% interval", "Unit", "Paper", "Country", "Match with the assessment"])
    overrides = {pid: float(row["Value used"]) for pid, row in pedited.iterrows() if not pd.isna(row["Value used"]) and float(row["Value used"]) != row["Default"]}
    if overrides:
        st.info("Overridden: " + ", ".join(f"{pframe.loc[pid, 'Parameter']} = {v:g} (default {pframe.loc[pid, 'Default']:g})" for pid, v in overrides.items()))

# ------------------------------------------------------------------ results
rows = eng.run(name, inputs, model.params, overrides)
by_name = {r["result"]: r for r in rows}
with tab_res:
    for msg in eng.validate(inputs):
        st.warning("Check input. " + msg)
    cards = [("People directly affected", "People directly affected"), ("Additional people in poverty, direct-impact scenario", "Additional people in poverty (direct impact)"),
             ("Change in years of schooling", "Change in years of schooling"), ("Displaced people in poverty above the comparison rate", "Displaced people in poverty above the comparison rate")]
    for col, (key, label) in zip(st.columns(len(cards)), cards):
        r = by_name.get(key)
        col.metric(label, fmt(r["value"]) if r and r["status"] == "Computed" else "Needs input")
    done = sum(r["status"] == "Computed" for r in rows)
    st.write(f"**{done} results computed, {len(rows) - done} waiting for inputs.** Results are parallel indicators and are not added across pathways.")
    left, right = st.columns(2)
    slug = "".join(ch if ch.isalnum() else "_" for ch in (country or name)).strip("_") or "assessment"
    left.download_button("Download summary for decision makers (PDF)",
                         report.build_pdf(country, event, inputs, model.variables, rows, overrides, model.params, assessment=name if name != BLANK else None),
                         file_name=f"SDG_impact_summary_{slug}.pdf", mime="application/pdf", type="primary")
    right.download_button("Download all results (CSV)", pd.DataFrame(rows).to_csv(index=False).encode("utf-8"), file_name=f"rapida_sdg_results_{slug}.csv", mime="text/csv")
    st.caption("Low and High: the 95% confidence interval of the coefficient in the source study, carried through the same formula. They show how precisely that study measured the effect, "
               "not the uncertainty of applying it to another country or of the RAPIDA inputs. When an interval crosses zero, the range stops at zero. Empty where the study reports no interval, the result is a count, or the coefficient was overridden.")
    only = st.checkbox("Show only computed results", value=False)
    table = results_table([r for r in rows if r["status"] == "Computed" or not only])
    st.dataframe(table, hide_index=True, width="stretch", height=680,
                 column_config={"Pathway": st.column_config.NumberColumn(width="small"), "Result": st.column_config.TextColumn(width="large"),
                                "Value": st.column_config.TextColumn(width="medium"), "Low (95%)": st.column_config.TextColumn(width="small"),
                                "High (95%)": st.column_config.TextColumn(width="small"), "Unit": st.column_config.TextColumn(width="small")})
# ------------------------------------------------------------------ all assessments side by side
with tab_all:
    st.write("Every assessment in the workbook, with the parameter values set in this session. The assessment selected in the sidebar uses the inputs as edited here.")
    every = []
    for other, a in model.assessments.items():
        every += rows if other == name else eng.run(other, a, model.params, overrides)
    if name not in model.assessments:
        every += rows
    wide = pd.DataFrame([{"Pathway": r["pathway"], "Result": r["result"].split(" (")[0] if r["result"].startswith("People per damaged") else r["result"],
                          "Assessment": r["assessment"], "Value": fmt(r["value"]) if r["status"] == "Computed" else r["status"], "Unit": r["unit"]} for r in every])
    order = list(dict.fromkeys(wide["Result"]))
    pivot = wide.pivot_table(index=["Pathway", "Result", "Unit"], columns="Assessment", values="Value", aggfunc="first").reset_index()
    pivot["_o"] = pivot["Result"].map(order.index)
    st.dataframe(pivot.sort_values("_o").drop(columns="_o"), hide_index=True, width="stretch", height=680)
    st.download_button("Download all assessments (CSV)", pd.DataFrame(every).to_csv(index=False).encode("utf-8"), file_name="rapida_sdg_all_assessments.csv", mime="text/csv")

# ------------------------------------------------------------------ about
with tab_about:
    st.markdown("""
**What this is.** The app turns RAPIDA outputs into projected changes in eight SDG indicators through ten pathways.
Each pathway applies one published relationship to a RAPIDA number. The formulas are the ones in the methodology document,
and the Excel calculator gives the same results.

**How to read the results.**
- *Direct SDG estimate*: expressed in the unit of the indicator (pathways 1 and 2).
- *SDG-related proxy*: a quantity that drives the indicator, such as consumption, working hours or test scores.
- *Contextual indicator*: pressure on a system, with no estimated effect on the indicator (debris and waste).

**Low and High.** Where the source study reports a standard error or a 95% confidence interval for its coefficient, the same formula is run
with the two ends of that interval. When an interval crosses zero, the range stops at zero. The range shows how precisely the study measured the effect. It is narrower than the full uncertainty,
because it leaves out how well the study fits the country assessed and how accurate the RAPIDA inputs are. The Validation sheet of the workbook
compares the results with other published studies.

**What to keep in mind.** The coefficients come from other countries and other crises. The match label in the Parameters tab
shows how close each paper is to the assessment, and every value can be changed there. Results are scenarios for planning,
not measurements, and they are not added across pathways.

**Methodology and formulas.** """ + report.REPO_URL)
