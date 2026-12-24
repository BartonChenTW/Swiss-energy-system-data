# Swiss Energy System Data

A curated, reproducible summary of open data on the Swiss energy system — national
energy balance, buildings, electricity, renewables and more — visualised on
**[GitHub Pages](https://bartonchentw.github.io/Swiss-energy-system-data/)**.

Every chart is built from an official source by a script in this repo, and records
where its data came from and when it was retrieved.

This platform was initiated by [Barton Chen](https://github.com/BartonChenTW) from the
[Urban Energy Systems Laboratory (UESL)](https://www.empa.ch/web/s313) at [Empa](https://www.empa.ch/).

## Goals

1. **Collect Swiss energy system modelling data:** open, machine-readable data that energy
   system models need, processed reproducibly and published with its provenance.
2. **Identify the gaps in the existing data:** what modellers need but cannot get openly, with
   evidence of who holds it and under which terms.
3. **Review whether the data is enough to train a foundation model for the building domain:**
   what such a model needs (per-building energy time series, building attributes, weather, and
   licences that allow training), how much of it is openly available for Switzerland, and what
   is missing.

Work is tracked in three files:

| File | What it holds |
|---|---|
| [TODO.md](TODO.md) | Open work, grouped by the three goals, plus recurring maintenance |
| [LOG.md](LOG.md) | Dated working log: what was done, decisions, findings on data availability |
| [CHANGELOG.md](CHANGELOG.md) | Site releases; the version is shown in the site footer |

## How information is organised

Everything the project knows about lives in **four catalogue files** under `catalog/`:

| File | What goes in it | Shown on |
|---|---|---|
| `catalog/sources.yml` | Machine-readable **data sources** the pipeline downloads (CSV, zip, API) | Sources page |
| `catalog/datasets.yml` | **Datasets on the site**: title, unit, source, chart type, status | Every chart card |
| `catalog/references.yml` | **Reports, websites, dashboards, tools, models** we cite but don't process | Library page |
| `catalog/gaps.yml` | **Data gaps**: what modellers need but cannot get openly, who holds it, with evidence | Data gaps page |

The rule: if the pipeline downloads it, it goes in `sources.yml`. If a person reads or
uses it, it goes in `references.yml`. If it is needed but not openly available, it goes in `gaps.yml`. Field definitions and the controlled vocabulary
(themes, types) are in [catalog/README.md](catalog/README.md), and
`python -m pipeline.check` enforces them.

**Naming convention:** a source id such as `bfs_gwr` is also its raw-data folder
`data/raw/bfs_gwr/` and its processor `pipeline/process/bfs_gwr.py`.

**Provenance** is recorded automatically at each step:

```
fetch   → data/raw/<source>/_manifest.json      url, retrieved, Last-Modified, sha256
process → data/processed/<id>.csv + .meta.json  processor, generated, inputs (from manifest)
build   → docs/data/<id>.json                   shown on the chart card as "Retrieved …"
```

## Pipeline

```
catalog/sources.yml ─fetch─► data/raw/ ─process─► data/processed/ ─check─► build ─► docs/data/*.json ─► GitHub Pages
                             (gitignored)          (tidy CSV + provenance, committed)   (generated)
```

| Step | Command | What it does |
|---|---|---|
| fetch | `python -m pipeline.fetch [--source ID] [--force]` | Downloads files listed under `downloads:` and records them in the manifest |
| process | `python -m pipeline.process [module]` | Runs `pipeline/process/<source>.py`, writing tidy CSVs and provenance |
| check | `python -m pipeline.check [--links]` | Validates catalogue schema, cross-references and processed files. `--links` also tests every URL |
| build | `python -m pipeline.build_site` | Converts datasets and catalogue into JSON for the site |
| preview | `python -m http.server -d docs 8000` | Serves the site at <http://localhost:8000> |

**When something fails.** `fetch` tries a download again after a timeout, a lost connection,
HTTP 429 or a server error, up to four times. A download that is too slow is stopped, a host that
failed gets only one short try for each later source, and after 45 minutes `fetch` ends in any case;
the limits are at the top of `pipeline/fetch.py`. If a source still fails, it keeps its earlier
files, and `process` skips every processor that reads it. A processor that fails has its files
put back as they were. The other sources go on, the command ends with a non-zero exit code,
and `data/raw/_report.md` names each source that was not updated and why. To retry only the
failed sources, run `python -m pipeline.fetch` again. The monthly update works the same way: it
opens the pull request with the sources that worked, and then ends as failed. Test all this
offline with `python -m unittest`.

## Repository layout

```
README.md · TODO.md · LOG.md · CHANGELOG.md
catalog/            sources.yml · datasets.yml · references.yml · gaps.yml · README.md (schema)
data/
  raw/              downloads, one folder per source (gitignored; reproducible via fetch)
  processed/        <theme>/<dataset>.csv + <dataset>.meta.json (committed)
pipeline/
  common.py         paths, catalogue validation, tidy contract, provenance
  changelog.py      reads CHANGELOG.md into the site version shown in the footer
  fetch.py  check.py  build_site.py
  process/          one module per source; _template.py to start a new one
tests/              tests of the update when downloads or processors fail (no internet needed)
docs/               the website (plain HTML + Chart.js, no build step)
.github/workflows/  pages.yml (check + deploy on push) · update-data.yml (monthly refresh PR)
```

## Current datasets

70 datasets from 34 sources; the full list with descriptions is in `catalog/datasets.yml`.

| Page | Datasets | Main sources |
|---|---|---|
| National | Final energy by carrier and sector, 1980–2025; greenhouse gas emissions by sector and gas, 1990–2024 | SFOE energy balance, FOEN greenhouse gas inventory |
| Electricity | Production by technology, 1990–2025 | SFOE electricity statistics |
| Renewables | Renewable production by source; new-renewable electricity; PV production and capacity; wind generation, capacity and wind farms; biomass capacity | SFOE renewables balance, electricity statistics, plant register |
| Renewables: hydropower, snow and glaciers | Energy stored in storage lakes (weekly, by region and by week of the year); monthly hydropower production and pumping; snow water equivalent of the Wägital catchment on 1 April; snow days at four stations; glacier mass balance and length change; natural inflow into storage reservoirs, 1991–2022 | SFOE storage lake report and monthly electricity balance, ETH Zurich HP-CatCH, Meteodat (Zenodo), MeteoSwiss open data, GLAMOS |
| Electricity: energy communities | PV installations and capacity by self-consumption type (single site, ZEV, full feed-in) | SFOE survey of grid operators |
| Mobility | Plug-in share; new cars by propulsion; electric car stock; public charging stations | FSO vehicle register (stats.swiss), SFOE ich-tanke-strom |
| Mobility: EV profile data study | 43 open (and some restricted) EV charging and driving datasets and generators in CH, Europe and worldwide, from `ev_profile` entries in `references.yml` | Various; see the Library |
| Heat | District heat by sector; renewable district heat by source; thermal networks by year and energy source | SFOE energy balance, renewables balance, thermal networks register |
| Buildings: stock | Heating source, construction period, final energy by carrier | FSO GWR, cantonal reporting (FOEN/SFOE) |
| Buildings: performance | kWh/m² and kg CO2/m² of the stock; modelled CO2 class per building; Geneva measured IDC; Lucerne GEAK classes; Minergie by canton | FOEN, cantonal reporting, Geneva OCEN, Lucerne, SFOE/Minergie |
| Buildings: retrofit | Subsidised heating replacements (old/new system), insulated area, payouts, ongoing savings; residential investment new vs Umbau | Das Gebäudeprogramm (SFOE/EnDK), FSO |
| Buildings: life-cycle | Embodied GHG of structural and insulation materials | KBOB/ecobau/IPB v9.0 |
| Scenarios | Solar, wind and net imports in 2050 in nine models under one net-zero scenario | SWEET CROSS v2022-09 |
| Security of supply | Mandatory fuel stocks; oil stock changes; monthly gas net imports; gas storage levels in the EU and neighbouring countries; map of gas storage sites | FONES, SFOE oil balance and energy dashboard, GIE AGSI+ |

The Buildings page also maps the inputs of [CESAR-P](https://github.com/uesl-empa/cesar-p-core)
to their open counterparts and lists what is not openly available.

## Adding something

- **A dataset:** register the source in `sources.yml` (with `downloads:`), copy
  `pipeline/process/_template.py` to `pipeline/process/<source_id>.py`, register the
  output in `datasets.yml`, and add `<div class="chart" data-dataset="theme/name"></div>` to a page.
- **A report, website or tool:** add an entry to `references.yml` with today's date
  in `checked`. It appears on the Library page on the next deploy.

Run `python -m pipeline.check` before committing.

## Versions

The site's version, build date and commit are shown in the footer; the history is in
[CHANGELOG.md](CHANGELOG.md) and on the site's Changelog page. Note each change under
`## [Unreleased]`. To release, rename that heading to the next version and date, for
example `## [0.6.0] - 2026-10-01`, and add a fresh empty `Unreleased` above it.
`pipeline.check` rejects headings that don't follow this pattern.

## Setup

```bash
python -m venv .venv && .venv/Scripts/activate   # Windows; use bin/activate elsewhere
pip install -r requirements.txt
python -m pipeline.fetch        # the building register is a ~950 MB download
python -m pipeline.process
python -m pipeline.check
python -m pipeline.build_site
python -m http.server -d docs 8000
```

## Data licence

The data belongs to its publishers and is reused under their terms, listed per source
in `catalog/sources.yml` and on the Sources page. The federal sources used so far
allow free use with attribution (for example "Source: Swiss Federal Office of Energy
SFOE" or "Bundesamt für Statistik; Eidg. Gebäude- und Wohnungsregister").
