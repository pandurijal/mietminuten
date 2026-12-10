# MietMinuten: how does rent change with transit time to RPTU Kaiserslautern?

**Read this first:** the rents are *existing rental contracts as of 15 May 2022* (Zensus 2022), not current listings or asking rents. The travel times use the *December 2026* timetable. The two do not describe the same moment. The study looks for a pattern, not a precise price.

## Short answer
Across the Kaiserslautern region, cells that are 10 minutes further from the RPTU campus by transit have about **0.10 €/m² lower** existing rents (about −2%; 95% CI −0.14 to −0.08, with distance to the city centre and population controlled). Holding distance to campus fixed as well gives −0.10 (−0.13 to −0.07).

Most of this is a difference between places. **Inside the same municipality the effect is much smaller: −0.04 to −0.05 €/m² per 10 min, with a confidence interval that touches zero** (−0.096 to −0.005 with municipality fixed effects, −0.092 to +0.009 when distance to the centre is added). Inside Kaiserslautern city alone it is −0.12 with a CI of −0.24 to +0.01 (R² 0.01). The data show that remote places are cheaper. They do not show that, within a town, a better connection to the campus buys a clearly higher rent.

The map also lets you pick Hochschule Kaiserslautern (HS KL, Campus Kammgarn) as the destination. The results for HS KL point the same way (M3 −0.092; municipality FE −0.030, CI −0.081 to +0.022), but the write-up numbers below are for RPTU.

## Question
How does average net cold rent per m² change with public-transport door-to-campus travel time to RPTU Kaiserslautern (the campus area as mapped in OpenStreetMap, way 44491292, about 36 ha; centre point 49.42461 N, 7.75421 E)?

## Data
| Data | Source | Notes |
|---|---|---|
| Avg. net cold rent per m², 100 m cells | Zensus 2022 grid (Destatis), EPSG:3035 | Rented dwellings in residential buildings, excl. dormitories and rent-free. Cell-Key perturbation applied. dl-de/by-2-0 |
| Timetable | gtfs.de "free" feed (data by DELFI e.V.), valid 5 Dec 2026 to 4 Jan 2027 | Third-party redistribution of DELFI, not the official DELFI feed. Pinned by SHA256 in `data/raw/`. |
| Walking network | OpenStreetMap, Geofabrik Rheinland-Pfalz extract (9 Dec 2026) | Paths with foot access, motorways and trunk roads excluded. |
| Population per cell | Zensus 2022 grid, used as a control | |

Study area: 25 km radius around the RPTU campus. The destinations, the radius and the time window are configurable in `config.yaml`.

## Method
1. **Clip** all data to the study area. 6,178 cells within 25 km have a published rent.
2. **Travel time per cell.** Door-to-campus time = walk to a stop (up to 1.5 km on the OSM network) + transit (profile Connection Scan, transfers up to 400 m walking, 60 s minimum transfer) + walk to the campus. The campus is an area: the trip ends when the traveller reaches any walkable path node inside the OSM campus polygon, so the time is **to the campus edge**, not to a particular building. It is computed for departures every 5 minutes from 07:30 to 09:00 on Wednesday 16 Dec 2026, and the **median** is taken per cell. Walking the whole way is allowed if faster. 45 cells (0.7%) had no route in the search window and are left out. An independent forward scan reproduced the stored medians on 12 test cells (maximum difference 0.0 min). It uses the same inputs, so it checks the algorithm, not the data. The times have not been compared with a live journey planner.
3. **Analysis.** OLS of rent on travel time with distance to the city centre and log cell population as controls. Standard errors are clustered on 1 km blocks and a block bootstrap (500 draws) gives a second interval. Moran's I (8 nearest neighbours, 499 permutations) tests for spatial autocorrelation, and spatial-error and spatial-lag models check whether the effect survives it.

## Results
- Rent falls with travel time. Spearman correlation with rent: −0.28.
- **Main model (M3, controls: distance to centre, log population):** −0.105 €/m² per additional 10 minutes (95% CI −0.135 to −0.075, clustered; bootstrap −0.135 to −0.073). That is about −2% of rent per 10 minutes. N = 6,077 cells. R² = 0.10.
- Without controls: −0.123 (−0.142 to −0.104). With distance to centre only: −0.093 (−0.123 to −0.064).
- **Spatial autocorrelation is strong.** Moran's I is 0.28 for rent and 0.20 for the OLS residuals (p = 0.002), so the OLS standard errors are too optimistic. A spatial-error model (λ = 0.49) gives −0.082 per 10 min (95% CI −0.111 to −0.054). A spatial-lag model gives −0.054.
- Median rent by travel time:

| Travel time | Cells | Median rent €/m² | IQR |
|---|---|---|---|
| up to 15 min | 160 | 7.06 | 6.23–7.93 |
| 15–30 | 525 | 6.50 | 5.58–7.17 |
| 30–45 | 727 | 6.29 | 5.56–7.21 |
| 45–60 | 1,166 | 6.18 | 5.40–7.09 |
| 60–90 | 1,694 | 6.33 | 5.42–7.38 |
| 90–120 | 1,225 | 5.32 | 4.45–6.57 |
| over 120 | 580 | 5.14 | 4.18–6.10 |

- The relationship is **not linear**: a drop close to campus, a plateau from 30 to 90 minutes, and another drop beyond 90 minutes.
- **Robustness.** Without the 444 cells flagged as statistically uncertain, the effect is −0.086 (−0.115 to −0.056). Beyond 2 km from campus it is −0.103. **Within 12 km of campus the effect is −0.056 and the interval includes zero (−0.129 to +0.018)**, so the overall slope is driven mostly by the contrast with the rural outskirts.

### Sharper checks (`scripts/21_sharper.py`)
| Model | Effect per +10 min | 95% CI | N |
|---|---|---|---|
| M3: distance to centre + log population | −0.105 | −0.135 to −0.075 | 6,077 |
| + distance to campus (centre point) held fixed | −0.097 | −0.126 to −0.067 | 6,077 |
| + campus distance (quadratic) | −0.099 | −0.129 to −0.069 | 6,077 |
| "Excess" time (time beyond what distance predicts, sd 23 min) | −0.099 | −0.129 to −0.069 | 6,077 |
| Municipality fixed effects (42 municipalities with 30 or more cells) | −0.051 | −0.096 to −0.005 | 4,778 |
| Municipality FE + distance to centre | −0.041 | −0.092 to +0.009 | 4,778 |
| Kaiserslautern city only | −0.115 | −0.241 to +0.011 | 1,478 |

Holding distance fixed changes little, so connection quality beyond distance goes with lower rent between places. It shrinks by about half once municipality is held fixed, which suggests the town (size, housing stock, market) explains much of it. The destination was changed twice during the project, from a rough point to the OSM point (about 160 m) and then to the campus area. Each change moved the municipality-fixed-effects interval a little around zero (once just including it, then just excluding it), which shows how fragile that boundary is.

## Limitations
- **Not causal.** Travel time is correlated with distance to the campus and the centre (r = 0.78 each), and the two distances are correlated 0.98 with each other. Controlling for distance to the centre cannot separate them, and everything else that varies with remoteness (building age, size, ownership) is in the residual.
- **Time mismatch.** Rents are from May 2022 and the timetable is from Dec 2026. Services may have changed. The timetable feed covers only one month, and one weekday was used.
- **Missing cells.** Only 46% of populated cells in the study area have a published rent (36% at 15–25 km). The missing cells are small (median 10 residents) and not random. Results describe cells with published rents, and nothing was imputed.
- **Existing contracts.** These are long-running rents, often below market rents for new lets. Students looking for a flat face different prices.
- **Campus as an area.** Time is to the edge of the OSM campus polygon. For RPTU (about 850 m across) the walk to a specific building can add several minutes. The distance controls still use the campus centre point.
- **Measurement.** Cell averages are perturbed (Cell-Key) and 7% are flagged as uncertain. Walking uses the OSM network with cells snapped to the nearest node (median 20 m). The walking distance is a median of 1.24 times the straight line. The routing has not been validated against an independent router or a live journey planner.
- **Feed.** gtfs.de is a redistribution of DELFI data, not the official DELFI feed. Only stops and trips within 40 km were kept, so long trips that leave this zone are not modelled.
- **Map score.** The "recommended" colours on the map use fixed weights (40% rent, 40% travel time, 20% distance to the centre) chosen for readability. They are a rule of thumb, not a result of the analysis.
- **Spatial models.** The kNN graph has disconnected components, and the spatial models are a check, not the final answer.

## Reproduce
`pip install -r requirements.txt`, download the sources listed above into `data/raw/`, then run `scripts/` in numeric order. Everything city-specific lives in `config.yaml` under `cities` and in `data/<city>/`. Choose a city with `CITY=<id>` (default: the first). Run `scripts/12_route.py`, `20_analysis.py` and `21_sharper.py` once per destination with `DEST=<id>`. `scripts/30_build_web.py` writes `web/data/<city>.json` and refreshes `web/cities.json`, which feeds the city picker. The static map is in `web/` (`index.html`, Leaflet from a CDN, no backend).

To add a city: append it to `config.yaml` (centre, destinations with coordinates checked against OSM, an OSM extract that covers it), make sure the GTFS feed covers it, then run scripts 01, 10, 11, 12 (per destination) and 30. Only Kaiserslautern has been built so far.
