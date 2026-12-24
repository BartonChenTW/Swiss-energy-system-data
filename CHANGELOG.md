# Changelog

Notable changes to the website and its data. The newest version is shown in the site
footer and on the [Changelog page](https://bartonchentw.github.io/Swiss-energy-system-data/changelog.html).

Versions follow `MAJOR.MINOR.PATCH`: MINOR for new datasets, pages or features, PATCH
for fixes, wording and styling. To release, rename `Unreleased` to the new version
with today's date; `python -m pipeline.build_site` picks up the top released entry.

## [Unreleased]
### Added
- Security of supply: the gas storage chart can show the gas stored in TWh as well as the fill level in % of capacity (new dataset `supply/gas_storage_level`).
- Chart cards can switch between two datasets in different units (`data-alt` on the card).
- Security of supply: map of 60 gas storage sites in Germany, France, Italy and Austria from the GIE AGSI+ facility listing, placed by hand at the nearest town, with what is known and unknown about them. New data gap on site-level storage data and Swiss storage bookings abroad.
- Map datasets (`chart: map`, with `lat` and `lon` columns), drawn with Leaflet on OpenStreetMap.
### Changed
- Data update of 1 December 2026: 20 datasets on buildings, electricity, district heating, renewables and security of supply, with new weekly and monthly values and small revisions of the building, plant and heating network registers.
- Data update of 24 December 2026: new or revised values in 15 datasets on buildings, electricity, renewables and security of supply. The survey of PV self-consumption now includes 2025, and its PV capacity without self-consumption in 2024 is revised from 1,648 to 1,293 MW. The heat index of Geneva buildings was not updated, because the canton's server did not answer.
- Renewables: the numbers of PV plants and wind turbines in the text match the updated register.
- Monthly data update: a source that cannot be downloaded or processed keeps its last good data and is named in the update, and the other sources are updated as usual. The downloads end after 45 minutes at the latest.
### Fixed
- Library: new links for the GEAK statistics, the Building Programme's annual report, ich-tanke-strom.ch and Hydro-CH2018, whose old pages are gone.
- Renewables: the PV, wind and biomass capacity charts now say that later expansions are counted from a plant's first year, so past values change with each update.
- New cars by propulsion: rows are always sorted by year, so data updates no longer show changes where there are none.

## [0.14.0] - 2026-10-26
### Added
- Security of supply: a new page with the mandatory stocks of petrol, diesel, jet fuel and heating oil (FONES reports, 2019, 2023, 2025), yearly oil stock changes (SFOE oil balance), monthly gas net imports and gas storage fill levels in the EU and neighbouring countries (SFOE energy dashboard).
- Data gaps: fuel stocks as a time series, storage locations, nuclear fuel and gas reserves; Library: FONES, CARBURA and Provisiogas.
- New catalogue theme `supply`.

## [0.13.0] - 2026-10-23
### Added
- Renewables: natural inflow into Swiss storage reservoirs, monthly and per year by season, 1991–2022, from ETH Zurich's open HP-CatCH dataset (CC BY 4.0), which links 48 hydropower cascades and 601 run-of-river plants to their catchments.
- Renewables and Library: the HP-CatCH preprint (Haddad et al. 2026, ESSD) in the hydropower study table.

## [0.12.0] - 2026-10-22
### Added
- Renewables: a Hydropower, snow and glaciers section with water stored in the snow of the Wägital catchment on 1 April since 1943 (Meteodat, CC BY 4.0), days with snow cover at four MeteoSwiss stations, and the cumulative mass balance and length change of Swiss glaciers (GLAMOS, non-commercial use).
- Renewables: table of studies on how snow, glaciers and climate change affect Swiss hydropower and the electricity system (Schaefli 2019, Haddad 2025, Savelsberg 2018, Wechsler 2023, SCCER-SoE, Farinotti 2016, Ehrbar 2018, Hydro-CH2018).
- Library: nine studies on hydropower, snow and glaciers; GLAMOS glacier bulletin, SLF snow hydrology and three SLF snow datasets on EnviDat; Data gaps: snow water equivalent for all of Switzerland, and glacier data under an open licence.
- Line charts can join points across years without a survey (`span_gaps` in `datasets.yml`).
- Renewables: storage lakes and monthly production. Energy stored in Swiss storage lakes every week since 2000, by region; fill level by week of the year for the last five years against the 2000–2025 range; the yearly spring low and autumn high; and monthly run-of-river and storage production and pump consumption since 2000 (SFOE).
- Charts and the tidy data format support weekly, monthly and daily data (`period` instead of `year`); long data tables list one row per period.
- Footer and README: the platform was initiated by Barton Chen from the Urban Energy Systems Laboratory (UESL) at Empa.

## [0.11.0] - 2026-10-20
### Added
- Sources: filter by theme and by status (in use or planned), with a count; planned sources show what they would add.
- Renewables: solar potential of buildings (roofs and facades, SFOE scenarios) compared with today's PV production, and rooftop potential by canton.
- Renewables: table of studies on solar, wind and hydropower potential (EPFL siting and alpine PV studies, open EnviDat PV profiles, wind atlas, hydropower and biomass potentials) with their findings and data access.
- Library: 17 studies and datasets on Swiss renewable potential; Data gaps: three new renewables gaps (siting study results, hydropower potential, solar market statistics).
- Scenarios page (energy system studies): solar, wind and net imports in 2050 in nine Swiss models under the same net-zero scenario (SWEET CROSS, CC BY 4.0); a table of 16 scenario, adequacy and grid planning studies with their models, main results and whether results are open data; two new gaps.
- Library: 17 energy system studies; the Energy Perspectives 2050+ entry now links to its stable SFOE page.
- Anonymous, cookie-free visit counting with GoatCounter (page views and visitor countries); noted in the footer.
### Fixed
- Sources: a source used as a secondary input (e.g. the building register for per-building ratios, Swissgrid consumption for the winter balance) now lists those datasets instead of "planned".

## [0.10.0] - 2026-10-19
### Added
- National: gross energy consumption by source, domestic production vs net imports, and import dependency (about 70 % in 2025).
- Electricity: consumption, imports and exports since 1960; winter and summer balance of production and consumption, and winter production by source, from daily Swissgrid data.
- Renewables: solar PV capacity per building, by canton.
- Data gaps: history of plants in the production plant register (Renewables).
- Library: Swiss SolarWind Explorer (ETH Zürich) and EDGE Recommender (HSLU).
- Catalog: sources can be marked `status: planned` with `planned_for`; six planned sources form the download wish list.
### Changed
- National, Electricity and Renewables pages are split into sections with "On this page" links and explanatory notes; Electricity and Renewables end with "What is not openly available".
- Building charts refreshed from the latest downloads (small revisions).

## [0.9.0] - 2026-09-30
### Added
- Data gaps page: 15 gaps in open Swiss energy data across buildings, electricity, heat and mobility, each with what is missing, what exists instead, who holds the data and the evidence, filterable by sector and status.
- Catalog: `gaps.yml`, validated by `pipeline.check` (evidence must be known source or reference ids).
### Changed
- Buildings: "What is not openly available" is now drawn from the same list.

## [0.8.1] - 2026-09-29
### Changed
- Buildings: the "On this page" links are shown as clear buttons.
### Added
- A "Back to top" button appears on every page once you scroll down.

## [0.8.0] - 2026-09-29
### Added
- Mobility: study of open EV profile data (charging sessions, load profiles, driving data, charger status and generators) in Switzerland, Europe and the rest of the world: 43 datasets and tools with coverage, resolution, access and licence, filterable, plus key findings.
- Catalog: optional `ev_profile` block on references, validated by `pipeline.check`; all study entries are also in the Library.

## [0.7.0] - 2026-09-29
### Added
- Light/dark mode switch in the header; the choice is remembered, otherwise the site follows the system setting.
- Stacked charts can be switched to one line per series.
- National: greenhouse gas emissions by sector and by gas, 1990–2024, from the FOEN inventory.

## [0.6.0] - 2026-09-29
### Added
- Renewables: annual solar PV electricity production.
- Renewables: list of wind farms with number of turbines, years in operation and capacity.
- Heat page with a district heating section: consumption by sector, renewable district heat by source, and the SFOE register of thermal networks (growth and power by energy source).
- Electricity: energy communities section (ZEV, virtual ZEV, LEG) with PV installations and capacity by self-consumption type, and references on LEG.
- Mobility page with an electric vehicles section: plug-in share of new cars and of the stock, new cars by propulsion, electric cars on the road, and public charging stations.
- Library: models STEM (Swiss TIMES Energy systems Model, PSI) and ehubX (Empa).

## [0.5.0] - 2026-09-29
### Added
- Site version, build date and commit in the footer, and this Changelog page.
- Library: open smart meter datasets from CKW (Lucerne), EKZ load profiles and HEAPO (Zurich heat pumps).

## [0.4.0] - 2026-09-28
### Added
- Every chart is tagged as national or regional coverage; regional charts name their canton or city.
### Changed
- National tag in burnt orange so it contrasts with the regional blue.

## [0.3.0] - 2026-09-28
### Added
- Renewables detail: new-renewable electricity, PV, wind and biomass capacity, wind generation.
- Full Buildings section: stock performance, cantonal EPC classes (GEAK), Minergie, subsidised retrofits (Das Gebäudeprogramm), investment in renovation, embodied GHG of materials (KBOB), and the inputs of CESAR-P.

## [0.2.0] - 2026-09-28
### Added
- Catalog (`sources.yml`, `datasets.yml`, `references.yml`) as the single source of truth, validated by `pipeline.check`.
- Library page of reports, standards, dashboards, tools and models.
- Automatic provenance: every chart shows when its data was retrieved.
### Changed
- Sample data replaced with official federal sources (SFOE energy, electricity and renewables statistics, FSO building register).
- Heating-source shares labelled as share of number of buildings.

## [0.1.0] - 2026-09-28
### Added
- First version of the repository, the data pipeline and the GitHub Pages site.
