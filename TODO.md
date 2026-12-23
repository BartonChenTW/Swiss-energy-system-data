# TODO

Open work for this repository, grouped by its three goals:

- **a. Collect Swiss energy system modelling data**: open, machine-readable data that
  energy system models need, processed reproducibly and shown on the site.
- **b. Identify the gaps in the existing data**: what modellers need but cannot get openly,
  with evidence (who holds it, under which terms).
- **c. Review whether the data is enough to train a foundation model for the building domain**:
  what such a model needs, how much of it is openly available for Switzerland, and what is missing.

Tick an item when it is done and add a line to [LOG.md](LOG.md). User-facing changes also go
under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md).

## a. Collect data

### Electricity
- [x] Process the registered Swissgrid sources (`bfe_swissgrid_production`, `bfe_swissgrid_consumption`) as winter and summer half-years.
- [ ] Show the Swissgrid data monthly or daily (sub-annual charts are supported since 0.12.0).
- [x] Total consumption, imports and exports (annual, from 1960).
- [ ] Electricity consumption by sector.
- [ ] Median household tariff and its components from ElCom (`elcom_tariffs`, planned; LINDAS SPARQL query like `foen_ghg_inventory`).
- [ ] Smart meter rollout, 2019–2024 (smart and conventional meters are already in the `bfe_self_consumption_survey` workbook).

### Heat
- [ ] Heat delivered by waste incineration plants (SFOE open data on KVA, 2010–2024).
- [ ] District heat input mix (SFOE overall energy statistics, table T26 in the yearly XLSX).
- [ ] Heat pumps: stock or sales by type (find an open source).

### Mobility
- [ ] Electricity use of road transport (SFOE end-use analysis, sheet Tabelle38; the download id changes with each edition).
- [ ] Energy use by transport mode, public transport.
- [ ] Process one open Swiss EV profile dataset as a chart, e.g. ETH's municipal charging demand for 2050 (needs sub-annual support).

### Renewables
- [ ] Hydropower plants by type and capacity (SFOE WASTA statistics).
- [x] Snow and glaciers for hydropower: GLAMOS glacier data, MeteoSwiss snow days, Wägital snow water equivalent.
- [ ] Monthly snow depth or snow water equivalent through the winter.
- [ ] Ask GLAMOS whether the processed glacier series may be shown under the site's terms beyond non-commercial use (gap `glacier_data_licence`).

### Emissions
- [ ] International aviation and the land-use balance as separate series (already in the FOEN download).

### Scenarios
- [x] Replace the publication-search link of `bfe_energy_perspectives_2050` with a stable page.
- [ ] Energieperspektiven 2050+ scenario results: ask SFOE whether the XLSX results may be charted (no open licence, see gap `ep2050_results_licence`).
- [ ] PSI STEM net-zero results (Zenodo 10.5281/zenodo.7767244, CC BY 4.0): energy balances 2019–2050 as a pathway chart.
- [ ] CROSS v2025 results, once published.

### Planned sources
Identified in `catalog/sources.yml` with `status: planned`. Set `status: active` one at a time, inspect the file, write the processor.
- [ ] `bfe_electricity_monthly`: processed for monthly hydropower; still to do: replace the dashboard-based winter/summer charts with it.
- [x] `bfe_reservoirs`: weekly fill level of storage lakes.
- [ ] `bfe_wasta`: hydropower plants by type and capacity (the *Renewables* item above).
- [ ] `bfs_ghg_by_sector`: emissions by source group.
- [ ] `bfs_population`: per-capita indicators.
- [ ] `bfe_gas_flows`: daily gas flows into and out of Switzerland.

### Renewables (from the 2026-10-20 review)
- [ ] Monthly solar potential of roofs and facades (in `bfe_solar_potential`).
- [ ] EPFL/ETH hourly PV potential profiles on EnviDat (CH-ALPV300, CH-RPV300; CC BY / CC BY-SA, NetCDF).
- [ ] Pronovo quarter-hourly production by technology: ask Pronovo about the licence first.

### Site
- [x] Support daily, weekly and monthly datasets in the tidy contract and the charts (`period` column instead of `year`).
- [ ] Support hourly and 15-minute datasets (Winterthur LEG load profile, EV profiles): `period` with a time, and a lighter chart for tens of thousands of points.

## b. Identify gaps

- [x] A site-wide *Data gaps* page that collects the gaps below per sector, with evidence and the organisation that could publish the data (`catalog/gaps.yml`, `docs/gaps.html`).
- [ ] Add each new gap to `catalog/gaps.yml` as it is found, and review the list when sources are updated.

Known gaps so far (ticked: on the gaps page):

- [x] **Buildings:** no national open energy performance certificates (GEAK); no renovation-rate series; measured energy use per building only in Geneva; no embodied emissions of the stock; SIA norms are paid; the open Minergie dataset is incomplete.
- [x] **Electricity:** no register of ZEV, virtual ZEV or LEG and their members; self-consumption known only from the SFOE survey of grid operators (2019–2024).
- [x] **Heat:** the thermal networks register is voluntary and incomplete (power missing for about a sixth, commissioning year for about a quarter, energy for about half); the district heat input mix exists only as a spreadsheet table.
- [x] **Mobility:** SFOE keeps no history of charger status; no open charging-session or home-charging data; MZMV travel diaries need an FSO contract; utility smart-charging pilots (EKZ, BKW, CKW) publish no data.
- [x] **Licences to clarify** (on the page; still to ask the publishers): ChargePlace Scotland, Dundee, My Electric Avenue (not stated); UrbanEV and CHARGED (scraped from apps).

## c. Foundation model readiness (buildings)

- [ ] **Define the requirements** of a building-domain foundation model: which data types
  (per-building electricity and heat time series, building attributes and geometry, heating
  system, energy labels, retrofits, occupancy, weather), what scale (buildings × years ×
  resolution) and which licence terms (training allowed, redistribution of derived models).
- [ ] **Inventory the Swiss open data** against these requirements, starting with what the repo
  already lists: the building register (GWR), FOEN's modelled CO2 per building, Geneva's measured
  heat index, Lucerne GEAK, the smart meter datasets (EKZ load profiles, HEAPO heat pumps, CKW
  Lucerne) and open weather data (MeteoSwiss). Record size, resolution, period and licence.
- [ ] **Compare with the corpora used for building foundation models** elsewhere, e.g. NREL's
  End-Use Load Profiles (ResStock/ComStock) and BuildingsBench, and the Building Data Genome 2
  (verify each: size, licence, whether real or simulated).
- [ ] **Check licences for ML use:** whether training and publishing model weights is allowed
  (CC BY, opendata.swiss "open use", "commercial use on request", research-only terms).
- [ ] **Conclude**: enough for pre-training, enough only for fine-tuning or evaluation, or not
  enough, and which gaps matter most (these feed goal b).
- [ ] **Publish the review** on the site, as a section of the Buildings page or the Data gaps page.

## Maintenance

- [ ] **Every April:** the FOEN greenhouse gas inventory is published as a new LINDAS cube version. Update the version number in the `foen_ghg_inventory` query in `catalog/sources.yml`.
- [ ] **New SFOE editions:** pubdb download ids change (e.g. `bfe_self_consumption_survey`, id 12429). Update the URL when a new edition appears.
- [x] **Before 19 Oct 2026:** bump the actions in both workflows to their Node 24 releases (done 19 Oct 2026).
- [x] **Monthly update:** retry failed downloads in `pipeline/fetch.py` and name the source that failed. One failed download stopped the whole run on 1 Nov 2026.
- [ ] **Monthly update:** when "Update data" ends as failed, look up the source in the run summary. Merge the pull request before the next run: a later run rebuilds it, and a source that fails then drops out of it.
- [ ] **Monthly update:** GitHub disables scheduled workflows in public repositories after 60 days without activity. Check that "Update data" is still enabled when `main` has been quiet for two months.
- [ ] When merging a data update, compare the numbers written in the page text with the new data (e.g. PV plants, capacity and wind turbines in `docs/renewables.html`). Last done for the update of 1 Dec 2026.
- [ ] Date later expansions of PV and biomass plants correctly, using the power history in `PlantDetail.csv` of the plant register.
- [ ] Check that both workflows still run on the new `ubuntu-latest` after the next push.
- [ ] **Every April:** a new Wägital snow water equivalent version appears on Zenodo with a new record id and file name. Update `meteodat_waegital_swe` in `catalog/sources.yml` and `FILE` in its processor.
- [ ] Run `python -m pipeline.check --links` now and then. Some sites (MDPI, National Grid, Mendeley) block scripts and answer 403 although the link works in a browser.
