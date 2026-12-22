"""Checks that the script reproduces the reference results in the workbook. Run with: pytest"""
import glob
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import rapida_sdg_pipeline as eng  # noqa: E402
import rapida_sdg_report as report  # noqa: E402

BOOK = sorted(glob.glob(os.path.join(ROOT, "RAPIDA_SDG_calculator*.xlsx")))[-1]
MYANMAR = "Myanmar earthquake, March 2025"


@pytest.fixture(scope="module")
def model():
    return eng.load(BOOK)


def results(model, name, changes=None, overrides=None):
    inputs = dict(model.assessments[name], **(changes or {}))
    return {r["result"]: r for r in eng.run(name, inputs, model.params, overrides)}


def test_workbook_has_the_assessments(model):
    assert MYANMAR in model.assessments
    assert len(model.variables) == 33          # 4 context rows and 29 inputs
    assert {p["id"] for p in model.params} >= {"P2D", "P2E", "P3T", "P5", "P6", "P7", "P8", "P9", "P10"}


def test_myanmar_reference_results(model):
    r = results(model, MYANMAR)
    assert r["People in damaged dwellings (A)"]["value"] == pytest.approx(31840.0, abs=0.5)
    assert r["Additional people in poverty, direct-impact scenario"]["value"] == pytest.approx(955.2, abs=0.1)
    assert r["Additional people in poverty, exposure scenario"]["value"] == pytest.approx(339932.6, abs=0.1)
    assert r["Debris, in years of normal municipal waste (Y)"]["value"] == pytest.approx(2.93, abs=0.01)
    assert r["Change in the share at minimum proficiency, displaced children"]["value"] == pytest.approx(-2.872, abs=0.001)
    assert r["Displaced people in poverty above the comparison rate"]["value"] == pytest.approx(4800)


def test_missing_inputs_are_named_not_guessed(model):
    r = results(model, MYANMAR)
    row = r["Change in births in a health facility, from travel time"]
    assert row["value"] == "" and row["status"].startswith("Needs input")


def test_one_extra_hour_of_travel(model):
    r = results(model, MYANMAR, {"time_before": 30, "time_after": 90})
    assert r["Change in births in a health facility, from travel time"]["value"] == pytest.approx(-5.03, abs=0.01)


def test_override_changes_the_result_and_the_label(model):
    r = results(model, MYANMAR, overrides={"P10": 12})
    row = r["Displaced people in poverty above the comparison rate"]
    assert row["value"] == pytest.approx(7200) and row["match"] == "Overridden by the user"


def test_zero_is_a_value_not_a_gap(model):
    r = results(model, MYANMAR, {"displaced": 0})
    assert r["Displaced people in poverty above the comparison rate"]["value"] == 0


def test_out_of_range_inputs_do_not_crash(model):
    r = results(model, MYANMAR, {"facility_births": 100, "time_before": 30, "time_after": 60, "min_proficiency": 0})
    assert r["Change in births in a health facility, from travel time"]["status"] == "Check inputs"
    assert any("facility_births" in w for w in eng.validate(dict(model.assessments[MYANMAR], facility_births=100)))


def test_unknown_region_uses_the_global_return(model):
    chosen = eng.choose(model.params, "Atlantis", "Urban")
    assert chosen["P6"]["region"] == "Global" and chosen["P6"]["value"] == pytest.approx(8.8)


def test_interval_follows_the_published_standard_error(model):
    r = results(model, MYANMAR)
    exp = r["Additional people in poverty, exposure scenario"]
    n = model.assessments[MYANMAR]["population_exposed"]
    assert exp["low"] == 0                                                          # Baez et al.: 5.0 points, standard error 2.6: crosses zero, so it stops at zero
    assert exp["high"] == pytest.approx(n * (5 + 1.96 * 2.6) / 100, rel=1e-3)
    assert exp["low"] < exp["value"] < exp["high"]
    school = r["Change in years of schooling"]
    assert school["low"] < school["value"] < school["high"] < 0
    assert r["People directly affected"]["low"] == ""                              # a count: no coefficient, no interval
    assert r["Displaced people in poverty above the comparison rate"]["low"] == "" # a scenario value: no interval


def test_an_interval_that_crosses_zero_stops_at_zero(model):
    base = dict(pathway="x", paper="x", country="x", region="Global", setting="Mixed", unit="", form="Linear", priority=1)
    P = eng.choose([dict(base, id="UP", coef=2.0, low=-1.0, high=5.0), dict(base, id="DOWN", coef=-2.0, low=-5.0, high=1.0),
                    dict(base, id="SAME", coef=-2.0, low=-5.0, high=-1.0)], "South Asia", "Rural")
    assert (P["UP"]["low"], P["UP"]["high"]) == (0, 5) and (P["DOWN"]["low"], P["DOWN"]["high"]) == (-5, 0) and P["SAME"]["high"] == -1


def test_override_removes_the_interval(model):
    r = results(model, MYANMAR, overrides={"P2E": 10})
    exp = r["Additional people in poverty, exposure scenario"]
    assert exp["low"] == "" and exp["high"] == ""
    assert r["Additional people in poverty, direct-impact scenario"]["low"] != ""


def test_odds_ratio_interval_is_ordered(model):
    r = results(model, MYANMAR, {"time_before": 30, "time_after": 90, "facility_births": 37})["Change in births in a health facility, from travel time"]
    assert r["low"] < r["value"] < r["high"] < 0                                    # Masters et al.: 0.80, 95% interval 0.69 to 0.93


def test_pakistan_2025_runs_the_cropland_pathways(model):
    r = results(model, "Pakistan floods, August 2025")
    loss = 36.5 / 291.9 * 100                                                       # flooded cropland over cropland within 2 km of the flood
    assert r["Crop loss"]["value"] == pytest.approx(loss)
    c = r["Change in consumption of farming households"]
    assert c["value"] == pytest.approx(-0.3 * loss) and c["low"] < c["value"] < c["high"] < 0
    assert r["People in damaged dwellings (A)"]["value"] == pytest.approx(321 * 6.3)


def test_pdf_summary_is_written(model):
    a = model.assessments[MYANMAR]
    rows = eng.run(MYANMAR, a, model.params)
    pdf = report.build_pdf(a["country"], a["event"], a, model.variables, rows, assessment=MYANMAR)
    assert pdf[:5] == b"%PDF-" and len(pdf) > 2000
    lines, missing = report.sdg_lines(rows)
    assert any(code == "1.5.1" for code, *_ in lines) and any("3.1.2" in name for name, _ in missing)
