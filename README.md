# RAPIDA Crisis-to-SDG calculator

This tool turns the results of a RAPIDA rapid crisis assessment into indicative effects on Sustainable Development Goal (SDG) indicators. You enter what RAPIDA measured after a disaster (buildings damaged, people exposed, debris, cropland, displaced people, travel time to health facilities) and the tool returns projected changes in eight SDG indicators, through formulas that use counts from the assessment and coefficients from published studies.

It comes in three forms that use the same formulas and give the same numbers:

- an **app** (`rapida_sdg_app.py`) where you pick an assessment, change inputs or coefficients, and download a one-page summary for decision makers;
- an **Excel calculator** (`RAPIDA_SDG_calculator_v21.xlsx`) with all inputs, parameters, evidence and formulas visible;
- a **script** (`rapida_sdg_pipeline.py`) that runs every assessment in the workbook at once.

The results are **indicative scenarios to support recovery planning and prioritisation**. They are not measurements, and their accuracy depends on how well the evidence fits the population assessed. See [Limitations](#limitations).

![App: results for the Myanmar earthquake of March 2025](docs/app_results.png)

## Contents

1. [Run the app on your laptop](#run-the-app-on-your-laptop)
2. [How to use it](#how-to-use-it)
3. [How it works](#how-it-works)
4. [The formulas](#the-formulas)
5. [How coefficients are chosen](#how-coefficients-are-chosen)
6. [Low and high values](#low-and-high-values)
7. [Adding an assessment](#adding-an-assessment)
8. [Running the script](#running-the-script)
9. [Validation against published estimates](#validation-against-published-estimates)
10. [Limitations](#limitations)
11. [What is in this repository](#what-is-in-this-repository)
12. [References](#references)

## Run the app on your laptop

You need [Python](https://www.python.org/downloads/) 3.10 or newer and [git](https://git-scm.com/downloads). Open a terminal and paste the block for your system. The first run takes a minute or two because it downloads the Python packages.

**Mac or Linux**

```bash
git clone https://github.com/hgrueso/rapida-sdg-calculator.git && cd rapida-sdg-calculator && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && streamlit run rapida_sdg_app.py
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/hgrueso/rapida-sdg-calculator.git; cd rapida-sdg-calculator; python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt; .\.venv\Scripts\python.exe -m streamlit run rapida_sdg_app.py
```

The app opens in your browser at `http://localhost:8501`. If Streamlit asks for an email address the first time, press Enter to skip. To stop the app, press `Ctrl+C` in the terminal.

**Next time**, from the same folder:

```bash
cd rapida-sdg-calculator && git pull && source .venv/bin/activate && streamlit run rapida_sdg_app.py
```

On Windows: `cd rapida-sdg-calculator; git pull; .\.venv\Scripts\python.exe -m streamlit run rapida_sdg_app.py`. The Windows commands call the Python inside `.venv` directly, so they also work on laptops where PowerShell is not allowed to run scripts.

**Without git:** on the repository page, choose Code, then Download ZIP, unzip it, open a terminal in that folder and run the same block starting from `python3 -m venv .venv`.

## How to use it

1. **Choose an assessment** in the sidebar. The workbook comes with three RAPIDA assessments (the Myanmar earthquake of March 2025, the Pakistan floods of August 2025 and the Nepal floods of August 2026) and three benchmark disasters used for validation. Choose "Blank assessment" to type in your own numbers.
2. **Inputs tab.** The RAPIDA numbers and the baselines, grouped by the formula that uses them. Change any value, or leave it empty when it is not available. Pathways that lack an input are skipped and the missing input is named.
3. **Parameters tab.** One coefficient per pathway, with the paper it comes from and how well that paper matches the country. Change "Value used" to test another value. The result is then labelled as overridden. The "95% interval" column shows the confidence interval the paper reports for its coefficient.
4. **Results tab.** All SDG results, each with a low and a high value where the paper reports an interval (see [Low and high values](#low-and-high-values)), and two downloads: a **one-page PDF summary for decision makers** and a CSV with every result.
5. **All assessments tab.** Every assessment in the workbook side by side.

The PDF summary states the country and the event, lists the RAPIDA indicators, gives the SDG results in plain language, and explains how to read them. An example is in [`docs/example_summary_myanmar.pdf`](docs/example_summary_myanmar.pdf).

## How it works

Each pathway links one RAPIDA output to one SDG indicator through a mechanism and one published coefficient.

![Pathway map](docs/pathway_map.png)

| # | RAPIDA output | SDG indicator | Coefficient | Source | Type of result |
|---|---|---|---|---|---|
| 1 | Buildings damaged | 1.5.1 People directly affected per 100,000 | Accounting: people per damaged building | UNDRR Sendai guidance | Direct SDG estimate |
| 2 | Buildings damaged, population exposed | 1.2.1 Population below the poverty line | +3 points among people directly affected; +5 points among people exposed | Oskorouchi & Sousa-Poza (2021); Baez et al. (2017) | Direct SDG estimate |
| 3 | Roads and health facilities (travel time) | 3.1.2 Births with skilled care | Odds of a facility birth x 0.80 per extra hour of travel | Masters et al. (2013) | SDG-related proxy |
| 4 | Debris | 11.6.1 Municipal waste management | Debris in years of normal municipal waste | Brown, Milke & Seville (2011) | Contextual indicator |
| 5 | Debris | 4.1.2 Completion rate | -0.0267 years of schooling per cubic metre of rubble per person | Akbulut-Yuksel (2014) | SDG-related proxy |
| 6 | Schooling loss from pathway 5 | 8.5.1 Earnings, by sex | Return to a year of schooling, 5.7% to 11% by region; women about 2 points above men | Psacharopoulos & Patrinos (2018) | SDG-related proxy |
| 7 | Cropland damaged or exposed | 1.2.1 Poverty of farming households | -0.3% consumption per point of crop loss | Hill & Porter (2017) | SDG-related proxy |
| 8 | Cropland damaged or exposed | 8.7.1 Child labour | +30% children's working hours after a crop loss | Beegle, Dehejia & Gatti (2006) | SDG-related proxy |
| 9 | Displaced people (children) | 4.1.1 Minimum proficiency | -0.17 standard deviations in test scores, first year | Sacerdote (2012) | SDG-related proxy |
| 10 | Displaced people | 1.2.1 Poverty among displaced people | 8 points of poverty above the comparison population (scenarios: 4 and 22) | Pape & Sharma (2019); Lain, Yama & Hoogeveen (2024) | SDG-related proxy |

**Types of result.** A *direct SDG estimate* is expressed in the unit of the indicator. An *SDG-related proxy* measures a quantity that drives the indicator, such as consumption, test scores or working hours. A *contextual indicator* describes pressure on a system and makes no claim about the size of the effect on the indicator.

**Exposure and direct impact.** RAPIDA reports two kinds of numbers. Exposure counts people and assets inside the hazard area. Direct impact counts what was damaged. Coefficients estimated on exposed populations are applied to the population exposed, and coefficients estimated on households that report damage are applied to people counted from the damage itself. Pathway 2 reports both as two scenarios.

## The formulas

Every number in a formula is a RAPIDA output, a baseline from an official source, or a coefficient from a paper. The Excel calculator shows the same formulas in plain words next to each group of inputs.

Below each formula, a table explains every term and where it comes from. The rows marked **Result** are what the tool reports. A Greek delta ($\Delta$) means a change caused by the crisis.

### 1. Buildings to SDG 1.5.1: people directly affected

```math
A = B \times s \times u \times h
```

```math
R_{1.5.1} = \frac{D + M + A^{*}}{P} \times 100{,}000
```

| Term | Meaning | Source |
|---|---|---|
| $B$ | Buildings destroyed or damaged. The Nepal and Pakistan 2025 assessments also include possibly damaged buildings | RAPIDA |
| $s$ | Share of damaged buildings that are residential, from 0 to 1 | Building use layer or housing census |
| $u$ | Households per residential building | Housing census |
| $h$ | Average household size, in people | Population census; 5 when no figure is available |
| $A$ | People in damaged or destroyed dwellings | Calculated |
| $A^{*}$ | People directly affected: the largest of $A$, RAPIDA's count of people affected, and displaced people | Calculated |
| $D$ | Deaths | RAPIDA |
| $M$ | Missing persons | RAPIDA |
| $P$ | National population | Official statistics |
| $R_{1.5.1}$ | **Result.** SDG indicator 1.5.1: deaths, missing and directly affected people per 100,000 inhabitants | Calculated |

When $s$ or $u$ is missing, the tool uses RAPIDA's own ratio of people to buildings:

```math
A = B \times \frac{N}{B_e}
```

| Term | Meaning | Source |
|---|---|---|
| $N$ | Population exposed: people living in the affected area | RAPIDA |
| $B_e$ | Buildings in the exposed area | RAPIDA |

If that ratio is missing too, it assumes one household per building: $A = B \times h$.

### 2. Buildings to SDG 1.2.1: additional people in poverty

```math
\Delta P_d = A \times \frac{\beta_d}{100} \qquad \Delta P_e = N \times \frac{\beta_e}{100}
```

| Term | Meaning | Source |
|---|---|---|
| $A$ | People in damaged or destroyed dwellings | Pathway 1 |
| $N$ | Population exposed: people living in the affected area | RAPIDA |
| $\beta_d$ | Rise in the poverty rate among people whose homes were damaged: 3 points | Oskorouchi & Sousa-Poza (2021), Afghanistan |
| $\beta_e$ | Rise in the poverty rate among everyone living in the affected area: 5 points | Baez et al. (2017), Table 2, urban Guatemala |
| $\Delta P_d$ | **Result, direct-impact scenario.** Additional people below the poverty line, counting only people in damaged homes | Calculated |
| $\Delta P_e$ | **Result, exposure scenario.** Additional people below the poverty line, counting everyone in the affected area | Calculated |

The two results are scenarios, not formal bounds, because the studies cover different populations and disasters.

### 3. Roads and health facilities to SDG 3.1.2: births in a health facility

**Main formula, from travel time**

```math
O_1 = \frac{p_0}{1 - p_0} \times \theta^{\,(t_1 - t_0)} \qquad \Delta p = \left( \frac{O_1}{1 + O_1} - p_0 \right) \times 100
```

| Term | Meaning | Source |
|---|---|---|
| $t_0$ | Average travel time to the nearest working facility that attends births, before the event, in hours (typed in minutes in the tool) | RAPIDA road connectivity analysis |
| $t_1$ | The same travel time after the event, in hours (typed in minutes in the tool) | RAPIDA road connectivity analysis |
| $p_0$ | Share of births in a health facility before the event, from 0 to 1 (typed in % in the tool) | Demographic and Health Survey |
| $\theta$ | Odds ratio of a facility birth for each extra hour of travel: 0.80 | Masters et al. (2013), Ghana |
| $O_1$ | Odds of a facility birth after the event | Calculated |
| $\Delta p$ | **Result.** Change in the share of births in a health facility, in percentage points | Calculated |

**Alternative, from 60-minute walking catchments**

```math
O_c = \frac{p_0}{1 - p_0} \times \frac{1}{\theta_c} \qquad \Delta p = \frac{N_0 - N_1}{N} \times \left( \frac{O_c}{1 + O_c} - p_0 \right) \times 100
```

| Term | Meaning | Source |
|---|---|---|
| $N_0$ | People within a 60-minute walk of a working facility that attends births, before the event | RAPIDA road connectivity analysis |
| $N_1$ | The same count after the event | RAPIDA road connectivity analysis |
| $N$ | Population exposed: people living in the affected area | RAPIDA |
| $p_0$ | Share of births in a health facility before the event, from 0 to 1 | Demographic and Health Survey |
| $\theta_c$ | Odds ratio of a facility birth for women within a 60-minute walk, against those farther away: 3.3 | Tegegne et al. (2018), low and middle-income countries |
| $O_c$ | Odds of a facility birth among people who lose access | Calculated |
| $\Delta p$ | **Result.** Change in the share of births in a health facility, in percentage points | Calculated |

**Alternative, from road distance**

```math
\Delta p = \beta \times (d_1 - d_0)
```

| Term | Meaning | Source |
|---|---|---|
| $d_0$ | Average road distance to the nearest working health facility, before the event, in km | RAPIDA road connectivity analysis |
| $d_1$ | The same distance after the event, in km | RAPIDA road connectivity analysis |
| $\beta$ | Change in facility births per extra kilometre: -1.6 points | Kumar, Dansereau & Murray (2014), rural India |
| $\Delta p$ | **Result.** Change in the share of births in a health facility, in percentage points | Calculated |

For assessments in Sub-Saharan Africa, the distance alternative uses an odds ratio from that region instead: 0.71 for each doubling of the distance (Gabrysch et al. 2011, Zambia).

### 4. Debris to SDG 11.6.1: pressure on waste management

```math
W = \frac{w \times N \times 365}{1000} \qquad Y = \frac{T}{W} \qquad S = \frac{T}{V} \times 100 \qquad C = \frac{T}{q}
```

| Term | Meaning | Source |
|---|---|---|
| $T$ | Building debris, in tonnes | RAPIDA |
| $w$ | Municipal solid waste per person, in kg per day | National waste statistics |
| $N$ | Population exposed: people living in the affected area | RAPIDA |
| $V$ | Remaining capacity of the municipal landfill, in tonnes (optional) | Municipal authority |
| $q$ | Debris clearance capacity, in tonnes per day (optional) | Municipal authority |
| $W$ | Normal municipal waste of the affected area, in tonnes per year | Calculated |
| $Y$ | **Result.** Debris, in years of the area's normal municipal waste | Calculated |
| $S$ | **Result.** Share of the remaining landfill capacity that the debris would take, in % | Calculated |
| $C$ | **Result.** Days needed to clear the debris | Calculated |

This is context, not a change in the indicator. Construction debris and municipal waste are different waste categories, and no study measures how one affects the indicator.

### 5. Debris to SDG 4.1.2: years of schooling, long term

```math
r = \frac{T / \rho}{N} \qquad \Delta S = \beta \times r
```

| Term | Meaning | Source |
|---|---|---|
| $T$ | Building debris, in tonnes | RAPIDA |
| $\rho$ | Density of debris: 0.59 tonnes per cubic metre | FEMA (2010) |
| $N$ | Population exposed: people living in the affected area | RAPIDA |
| $r$ | Rubble per person, in cubic metres | Calculated |
| $\beta$ | Change in years of schooling per cubic metre of rubble per person: -0.0267 | Akbulut-Yuksel (2014), Table 3, German regions after the Second World War |
| $\Delta S$ | **Result.** Change in years of schooling of children who were of school age at the time | Calculated |

### 6. Schooling to SDG 8.5.1: earnings, by sex

```math
\Delta E = \rho_s \times \Delta S \qquad \Delta E_w = \left(\rho_s + \frac{g}{2}\right) \times \Delta S \qquad \Delta E_m = \left(\rho_s - \frac{g}{2}\right) \times \Delta S
```

| Term | Meaning | Source |
|---|---|---|
| $\Delta S$ | Change in years of schooling | Pathway 5 |
| $\rho_s$ | Return to one year of schooling in the region, in % of earnings: from 5.7 to 11 | Psacharopoulos & Patrinos (2018), Table 3 |
| $g$ | Gap in that return between women and men: 2 percentage points, split evenly around the regional average | Psacharopoulos & Patrinos (2018) |
| $\Delta E$ | **Result.** Change in adult earnings of the same children, in % | Calculated |
| $\Delta E_w$ | **Result.** The same change for women, in % | Calculated |
| $\Delta E_m$ | **Result.** The same change for men, in % | Calculated |

### 7. Cropland to SDG 1.2.1: consumption of farming households

```math
L = \frac{C_d}{C_t} \times 100 \quad \text{or} \quad L = \delta \times \frac{C_e}{C_t} \times 100 \qquad \Delta c = \beta \times L
```

| Term | Meaning | Source |
|---|---|---|
| $C_d$ | Cropland damaged, in hectares. Used when it is reported | RAPIDA |
| $C_e$ | Cropland exposed, inside the hazard area, in hectares. Used when damaged cropland is not reported | RAPIDA |
| $C_t$ | Total cropland in the affected area, in hectares | RAPIDA |
| $\delta$ | Share of the crop lost at the reported flood depth, from 0 to 1. Set to 1 when the depth is unknown | Huizinga, De Moel & Szewczyk (2017) |
| $L$ | Crop loss, in % | Calculated |
| $\beta$ | Change in consumption per point of crop loss: -0.3% | Hill & Porter (2017), Ethiopia |
| $\Delta c$ | **Result.** Change in the consumption of farming households, in % | Calculated |

### 8. Cropland to SDG 8.7.1: children's working hours

```math
\Delta h = \beta_0 \qquad \Delta h_a = \beta_0 \times (1 - k \times a)
```

| Term | Meaning | Source |
|---|---|---|
| $\beta_0$ | Rise in children's working hours after a crop loss, in households with no savings or credit: 30% | Beegle, Dehejia & Gatti (2006), Tanzania |
| $k$ | Share of that rise offset at the average level of assets: 0.8 | Beegle, Dehejia & Gatti (2006), Tanzania |
| $a$ | Share of adults with an account at a bank or mobile money provider, from 0 to 1. It stands in for access to savings and credit | World Bank Global Findex |
| $\Delta h$ | **Result.** Rise in children's working hours in households with no savings or credit, in % | Calculated |
| $\Delta h_a$ | **Result, sensitivity check.** The same rise, adjusted for account ownership, in % | Calculated |

Both formulas apply when there is a crop loss ($L > 0$ in pathway 7). With no crop loss, both results are zero.

### 9. Displacement to SDG 4.1.1: learning of displaced children

```math
K = D_p \times \frac{N_c}{N} \qquad \Delta M = \left[ \Phi\left( \Phi^{-1}(M_0) + \beta \right) - M_0 \right] \times 100
```

| Term | Meaning | Source |
|---|---|---|
| $D_p$ | Displaced people | RAPIDA |
| $N_c$ | Children in the exposed population | RAPIDA |
| $N$ | Population exposed: people living in the affected area | RAPIDA |
| $K$ | **Result.** Displaced children | Calculated |
| $M_0$ | Share of children reaching minimum proficiency before the event, from 0 to 1 (typed in % in the tool) | UNESCO Institute for Statistics |
| $\beta$ | Change in test scores in the first year after displacement: -0.17 standard deviations | Sacerdote (2012), United States |
| $\Phi$ | Standard normal distribution: turns a test score into the share of children below it. $\Phi^{-1}$ does the reverse | Statistical function |
| $\Delta M$ | **Result.** Change in the share of displaced children reaching minimum proficiency, in percentage points | Calculated |

The formula lowers all test scores by $\beta$ and reads the new share of children above the same threshold.

### 10. Displacement to SDG 1.2.1: poverty among displaced people

```math
\Delta P_p = D_p \times \frac{g_p}{100}
```

| Term | Meaning | Source |
|---|---|---|
| $D_p$ | Displaced people | RAPIDA |
| $g_p$ | Assumed gap in the poverty rate between displaced people and the comparison population: 8 points, the median of five country surveys. The lowest and highest gaps, 4 and 22 points, are shown as scenarios | Pape & Sharma (2019); Lain, Yama & Hoogeveen (2024) |
| $\Delta P_p$ | **Result.** Displaced people in poverty above the comparison rate | Calculated |

The gap is a comparison, not a measured effect of displacement.

### Constants and defaults

| Constant | Value | Source or rationale |
|---|---|---|
| Household size, when no census figure is available | 5 people | Plausible default: averages range from 2 to 9 across countries (United Nations 2017) |
| Debris density | 0.59 tonnes per cubic metre | FEMA (2010): one US ton of construction and demolition debris takes up 2 cubic yards |
| Crop damage factor, when flood depth is unknown | 1 | Upper bound: all exposed cropland loses its crop |
| Gap in returns to schooling between women and men | 2 percentage points | Psacharopoulos & Patrinos (2018) |
| Shape of the test score distribution | Normal | The effect is reported in standard deviations |

## How coefficients are chosen

The parameter library (sheet `Parameters`) can hold several papers for one pathway. For each pathway the tool scores every candidate: 2 points if the paper comes from the same World Bank region as the assessment, 1 point if it comes from the same setting (urban, rural or mixed), and a small bonus for a stronger research design. A global average scores 1.5, so it is used ahead of an estimate from another region. The highest score wins, and each result carries a label, from "Same region and setting" to "Other region and setting", so the reader sees how far the evidence travels. Any coefficient can be replaced in the app or in the Override column of the Excel calculator.

## Low and high values

Every result has a central value. Next to it, the Excel calculator, the app and the script show a low and a high value where the source study reports a standard error or a 95% confidence interval for its coefficient. The tool runs the same formula with the two ends of that interval. Nothing else is assumed.

| Coefficient | Central | 95% interval | Where it comes from |
|---|---|---|---|
| Poverty, direct impact (pathway 2) | 3 points | 1.2 to 4.8 | Oskorouchi & Sousa-Poza (2021), Table 6: standard error 0.9 points |
| Poverty, exposure (pathway 2) | 5 points | 0 to 10.1 | Baez et al. (2017), Table 2: standard error 2.6 points. The published interval starts at -0.1 |
| Facility births per extra hour of travel (pathway 3) | odds x 0.80 | 0.69 to 0.93 | Masters et al. (2013), as published |
| Facility births, 60-minute walking catchment (pathway 3) | odds ratio 3.30 | 1.97 to 5.53 | Tegegne et al. (2018), as published |
| Facility births per km (pathway 3, alternative) | -1.6 points | -2.2 to -1.0 | Kumar et al. (2014): standard error 0.3 points |
| Schooling per cubic metre of rubble per person (pathway 5) | -0.0267 years | -0.0516 to -0.0018 | Akbulut-Yuksel (2014), Table 3: standard error 0.0127 |
| Consumption per point of crop loss (pathway 7) | -0.3% | -0.40 to -0.20 | Hill & Porter (2017): t statistic 6.03 |
| Children's working hours after a crop loss (pathway 8) | +30% | 2 to 58 | Beegle et al. (2006), Table 4: 6.08 hours, standard error 2.87 |
| Test scores of displaced children (pathway 9) | -0.17 standard deviations | -0.25 to -0.09 | Sacerdote (2012), Table 5: standard error 0.042 |

How to read them:

- **What the range covers.** How precisely the source study measured its coefficient. When an interval crosses zero, the range stops at zero. This happens in the exposure scenario of poverty, and it means the study cannot rule out no effect.
- **What it leaves out.** How well a study from one country fits another, and how accurate the RAPIDA inputs are. These are probably larger, which is why the tool also shows scenarios and the validation below.
- **Where there is none.** Pathways 1 and 4 are counts with no coefficient. Returns to schooling (pathway 6) are an average of many studies, so the earnings range reflects the schooling coefficient only. The poverty gap of displaced people (pathway 10) is shown as three scenarios. A coefficient typed by the user has no interval.

The intervals are in columns O to Q of the `Parameters` sheet, with the table or page they come from.

## Adding an assessment

Open `RAPIDA_SDG_calculator_v21.xlsx`, go to the `Assessments` sheet and fill the "New assessment" pair of columns (value and source). Inputs are grouped in boxes by formula. Region and setting are picked from a list. Save the workbook and either restart the app or upload the workbook in the app's sidebar. In Excel itself, choose the assessment in cell B4 of the `Calculator` sheet. To test another region or setting, pick it from the lists in C6 and C7; the parameters update automatically.

## Running the script

The script runs every assessment in the workbook and writes one tidy table. With `--sheet` it also refreshes the `Pipeline_results` sheet. Close the workbook in Excel first.

```bash
python rapida_sdg_pipeline.py RAPIDA_SDG_calculator_v21.xlsx pipeline_results.csv --sheet
```

To write the PDF summary of one assessment from the terminal:

```bash
python rapida_sdg_report.py RAPIDA_SDG_calculator_v21.xlsx "Myanmar earthquake, March 2025" summary.pdf
```

To run the tests:

```bash
pip install pytest && pytest
```

## Validation against published estimates

The `Validation` sheet of the workbook lists the studies that measured or simulated the same effects, one row each, with the published effect next to what the calculator gives and the calculator's 95% interval. Every number was checked against the source document.

| SDG indicator | Study | Event | Kind of evidence | Published effect | Calculator (95% interval) | Calculator as % of published | Published inside the interval? |
|---|---|---|---|---|---|---|---|
| 1.2.1 Poverty, whole affected area | Rodriguez-Oreggia et al. (2013) | Any recorded disaster, Mexico, 2000 to 2005 | Observed | +3.0 points (1.5 to 3.7) | +5 points (0 to 10.1) | 167% | Yes |
| | Walsh & Hallegatte (2020) | Typhoon of the size of Haiyan, Eastern Visayas | Model | +3.9 points | +5 points (0 to 10.1) | 128% | Yes |
| | Government of Nepal (2015), PDNA | Earthquake, Nepal, 2015 | Simulation right after the event | +10.5 points (700,000 to 980,000 people) | +5 points (0 to 10.1; 400,000 people) | 48% | No: 4% beyond the upper end |
| | Government of the Philippines (2013); ADB (2013) | Typhoon Haiyan, 2013 | Simulation right after the event | +10.8 points (1.0 to 1.64 million people) | +5 points (0 to 10.1; 610,000 people) | 46% | No: 7% beyond the upper end |
| | Government of Pakistan (2022), PDNA; Knippenberg et al. (2024) | Floods, Pakistan, 2022 | Simulation right after the event | +26.5 points (8.4 to 9.1 million people) | +5 points (0 to 10.1; 1.65 million people) | 19% | No: 2.6 times the upper end |
| | Philippine Statistics Authority (2016) | Eastern Visayas, 2015 against 2012 | Observed, two years later | -6.5 points | Not estimated (first year only) | | |
| 1.2.1 Poverty, households hit hardest | Akter & Mallick (2013) | Cyclone Aila, Bangladesh, 2009 | Observed | +22 points | +3 points (1.2 to 4.8) | 14% | No: 4.6 times the upper end |
| 4.1.1 Learning | Andrabi, Daniels & Das (2023) | Earthquake, Pakistan, 2005 | Observed | -0.31 standard deviations | -0.17 (-0.25 to -0.09) | 55% | No: 23% beyond the lower end |
| | Thamtanajit (2020) | Floods, Thailand, 2011 | Observed | -0.03 to -0.11 standard deviations in flooded schools | Not estimated (displaced children only) | | |
| 3.1.2 Births in a health facility | Fernandes et al. (2022) | Cyclone Idai, Mozambique, 2019 | Observed | -20% in the districts hit hardest, for under three months | -14% for one extra hour of travel (-22% to -5%; Myanmar baseline) | 68% | Yes |
| Homes damaged (input check) | van Asselt, Win & Aung (2026), not peer reviewed | Earthquake, Myanmar, 2025 | Observed (survey) | 28% of homes | 0.5% of buildings (satellite count) | 2% | No interval |

How to read it:

- **Poverty across a whole affected area.** Studies find 3 to 11 points, and about 27 for the Pakistan floods. The calculator uses 5: above the two studies that measured or modelled poverty independently, and below the simulations made right after each event.
- **Poverty among the households hit hardest.** One study finds 22 points and the calculator uses 3, so the direct-impact scenario is a floor.
- **Learning and births in a health facility.** The calculator is the same order of magnitude as the studies and somewhat lower.
- **Why studies differ.** Mainly because of who is counted (everyone in the area, or the households hit hardest), when (weeks, one year or two years after), and whether the number was simulated right after the event or measured later.
- **What this suggests.** Keep 5 points as the central exposure value, and show a high scenario of about 10 points for severe events and about 20 points for people who lose their homes. Ten points is also the upper end of the interval of the exposure coefficient.
- **What the interval explains.** The two independent studies fall inside the interval of the exposure coefficient, and Nepal and the Philippines sit just above its upper end. Pakistan is 2.6 times the upper end, so the precision of the coefficient does not explain it. What explains it is what the Pakistan figure counts: a national simulation with lost harvests, livestock and higher food prices, no relief, in districts that were already the poorest.

## Limitations

- **Scenarios, not measurements.** Every coefficient comes from another country and another event. The projections have not yet been tested against data collected after a crisis.
- **No adding across pathways.** The same person can appear under building damage, crop loss and displacement.
- **Different horizons.** Most pathways describe the first year or the period of displacement. Pathways 5 and 6 describe the adult lives of today's children.
- **Proxies.** Only pathways 1 and 2 are expressed in the unit of the SDG indicator.
- **Satellite damage counts are conservative.** See the Myanmar comparison above.
- **Evidence base.** Two coefficients come from high-income settings (pathways 5 and 9), and pathway 10 rests on World Bank survey reports from conflict settings.

## What is in this repository

| File | What it is |
|---|---|
| `rapida_sdg_app.py` | The Streamlit app |
| `rapida_sdg_pipeline.py` | The calculations, also usable from the terminal |
| `rapida_sdg_report.py` | The one-page PDF summary |
| `RAPIDA_SDG_calculator_v21.xlsx` | Workbook: calculator, assessments, parameters, validation and evidence |
| `requirements.txt` | Python packages |
| `tests/` | Checks that the script reproduces the reference results |
| `docs/` | Pathway map, app screenshot and an example summary |

## References

- Akbulut-Yuksel, M. (2014). Children of war: The long-run effects of large-scale physical destruction and warfare on children. *Journal of Human Resources, 49*(3), 634-662. https://doi.org/10.3368/jhr.49.3.634
- Akter, S., & Mallick, B. (2013). The poverty-vulnerability-resilience nexus: Evidence from Bangladesh. *Ecological Economics, 96*, 114-124. https://doi.org/10.1016/j.ecolecon.2013.10.008
- Andrabi, T., Daniels, B., & Das, J. (2023). Human capital accumulation and disasters: Evidence from the Pakistan earthquake of 2005. *Journal of Human Resources, 58*(4), 1057-1096. https://doi.org/10.3368/jhr.59.2.0520-10887R1
- Asian Development Bank. (2013). *Emergency assistance for relief and recovery from Typhoon Yolanda: Summary poverty impact assessment.*
- Baez, J. E., Lucchetti, L., Genoni, M. E., & Salazar, M. (2017). Gone with the storm: Rainfall shocks and household wellbeing in Guatemala. *The Journal of Development Studies, 53*(8), 1253-1271. https://doi.org/10.1080/00220388.2016.1224853
- Beegle, K., Dehejia, R. H., & Gatti, R. (2006). Child labor and agricultural shocks. *Journal of Development Economics, 81*(1), 80-96. https://doi.org/10.1016/j.jdeveco.2005.05.003
- Brown, C., Milke, M., & Seville, E. (2011). Disaster waste management: A review article. *Waste Management, 31*(6), 1085-1098. https://doi.org/10.1016/j.wasman.2011.01.027
- Federal Emergency Management Agency. (2010). *Debris estimating field guide* (FEMA 329).
- Fernandes, Q., Augusto, O., Chicumbe, S., Anselmi, L., Wagenaar, B. H., Marlene, R., et al. (2022). Maternal and child health care service disruptions and recovery in Mozambique after Cyclone Idai: An uncontrolled interrupted time series analysis. *Global Health: Science and Practice, 10*(Suppl. 1), e2100796. https://doi.org/10.9745/GHSP-D-21-00796
- Gabrysch, S., Cousens, S., Cox, J., & Campbell, O. M. R. (2011). The influence of distance and level of care on delivery place in rural Zambia: A study of linked national data in a geographic information system. *PLoS Medicine, 8*(1), e1000394. https://doi.org/10.1371/journal.pmed.1000394
- Government of Nepal, National Planning Commission. (2015). *Nepal earthquake 2015: Post disaster needs assessment, Vol. A: Key findings.*
- Government of Pakistan, Asian Development Bank, European Union, United Nations Development Programme & World Bank. (2022). *Pakistan floods 2022: Post-disaster needs assessment, main report.*
- Government of the Philippines. (2013). *Reconstruction assistance on Yolanda.*
- Hill, R. V., & Porter, C. (2017). Vulnerability to drought and food price shocks: Evidence from Ethiopia. *World Development, 96*, 65-77. https://doi.org/10.1016/j.worlddev.2017.02.025
- Huizinga, J., De Moel, H., & Szewczyk, W. (2017). *Global flood depth-damage functions: Methodology and the database with guidelines* (EUR 28552 EN). Publications Office of the European Union. https://doi.org/10.2760/16510
- Knippenberg, E., Amadio, M., & Meyer, M. (2024). Poverty impacts of the Pakistan flood 2022. *Economics of Disasters and Climate Change, 8*, 453-471. https://doi.org/10.1007/s41885-024-00155-3
- Kumar, S., Dansereau, E., & Murray, C. J. (2014). Does distance matter for institutional delivery in rural India? *Applied Economics, 46*(33), 4091-4103. https://doi.org/10.1080/00036846.2014.950836
- Lain, J., Yama, G. C., & Hoogeveen, J. (2024). *Comparing internally displaced persons with those left behind: Evidence from the Central African Republic* (Policy Research Working Paper No. 10725). World Bank.
- Masters, S. H., Burstein, R., Amofah, G., Abaogye, P., Kumar, S., & Hanlon, M. (2013). Travel time to maternity care and its effect on utilization in rural Ghana: A multilevel analysis. *Social Science & Medicine, 93*, 147-154. https://doi.org/10.1016/j.socscimed.2013.06.012
- Oskorouchi, H. R., & Sousa-Poza, A. (2021). Floods, food security, and coping strategies: Evidence from Afghanistan. *Agricultural Economics, 52*(1), 123-140. https://doi.org/10.1111/agec.12610
- Pape, U. J., & Sharma, A. (2019). *Informing durable solutions for internal displacement in Nigeria, Somalia, South Sudan, and Sudan: Volume A, overview.* World Bank.
- Philippine Statistics Authority. (2016). *2015 full year official poverty statistics of the Philippines.*
- Psacharopoulos, G., & Patrinos, H. A. (2018). Returns to investment in education: A decennial review of the global literature. *Education Economics, 26*(5), 445-458. https://doi.org/10.1080/09645292.2018.1484426
- Rodriguez-Oreggia, E., De la Fuente, A., De la Torre, R., & Moreno, H. A. (2013). Natural disasters, human development and poverty at the municipal level in Mexico. *Journal of Development Studies, 49*(3), 442-455. https://doi.org/10.1080/00220388.2012.700398
- Sacerdote, B. (2012). When the saints go marching out: Long-term outcomes for student evacuees from Hurricanes Katrina and Rita. *American Economic Journal: Applied Economics, 4*(1), 109-135. https://doi.org/10.1257/app.4.1.109
- Tegegne, T. K., Chojenta, C., Loxton, D., Smith, R., & Kibret, K. T. (2018). The impact of geographic access on institutional delivery care use in low and middle-income countries: Systematic review and meta-analysis. *PLoS ONE, 13*(8), e0203130. https://doi.org/10.1371/journal.pone.0203130
- Thamtanajit, K. (2020). The impacts of natural disaster on student achievement: Evidence from severe floods in Thailand. *Journal of Developing Areas, 54*(4), 129-143. https://doi.org/10.1353/jda.2020.0042
- United Nations Office for Disaster Risk Reduction. (2017). *Technical guidance for monitoring and reporting on progress in achieving the global targets of the Sendai Framework for Disaster Risk Reduction.*
- United Nations, Department of Economic and Social Affairs, Population Division. (2017). *Household size and composition around the world* (Population Facts No. 2017/2).
- van Asselt, J., Win, H. E., & Aung, Z. W. (2026). *Household-level impacts of the March 2025 earthquake in Myanmar: Findings from the ninth round of the Myanmar Household Welfare Survey* (Strategy Support Program Research Note 128). International Food Policy Research Institute.
- Walsh, B., & Hallegatte, S. (2020). Measuring natural risks in the Philippines: Socioeconomic resilience and wellbeing losses. *Economics of Disasters and Climate Change, 4*(2), 249-293. https://doi.org/10.1007/s41885-019-00047-x

## About

Developed by Hernando Grueso Hurtado for the UNDP Crisis Bureau, as part of the RAPIDA Crisis-to-SDG Impact Model. The methodology note is an internal UNDP document. This is a working prototype and does not represent an official UNDP position. Questions and suggestions are welcome through the repository's Issues page.
