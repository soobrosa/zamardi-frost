# zamardi-frost

Spring frost analysis for **Zamárdi, Hungary** (Lake Balaton, southern shore) using two independent open weather data sources.

The cottage question: *what is the latest day in spring when the temperature still drops below 0 °C, and how has that date shifted over the last decades?*

## Data sources

| Source | Type | Coverage at Zamárdi | Notes |
| --- | --- | --- | --- |
| [Open-Meteo Archive API](https://open-meteo.com/en/docs/historical-weather-api) | ERA5 / ERA5-Land reanalysis (~9 km grid) | 1940 – present | Gridded, physics-based, no single station; assimilates many observations |
| [Meteostat](https://dev.meteostat.net/) | Real station data | Siófok WMO 12935, ~7.6 km, from 1998 | Closest official synoptic station, same lakeshore |

Coordinates used for Zamárdi: **46.8806° N, 17.9647° E**.
Open-Meteo snaps this to grid point 46.90001° N, 18.0° E (elevation 121 m).

## Scripts

All scripts are plain Python 3 with one dependency each.

### `last_frost.py`
Last day per year (Jan–Jun) with `tmin < 0 °C` for the past 40+ years from Open-Meteo (ERA5-Land).

```bash
python3 last_frost.py
```

### `last_frost_siofok.py`
Same analysis, but pulled directly from the Siófok station via Meteostat. Coverage starts in 1998.

```bash
python3 last_frost_siofok.py
```

### `recent_frost.py`
Last 5 days + today min temperatures from Open-Meteo's forecast endpoint (closes the 5-day archive lag).

```bash
python3 recent_frost.py
```

### `daily_minmax_10y.py`
Exports daily `tmin`/`tmax` for the last 10 years to `zamardi_daily_minmax_10y.csv` (Open-Meteo / ERA5-Land grid).

```bash
python3 daily_minmax_10y.py
```

### `meteostat_siofok.py`
Same 10-year daily `tmin`/`tmax`/`prcp` export but from the Siófok station, written to `zamardi_meteostat_daily_minmax_10y.csv`.

```bash
python3 meteostat_siofok.py
```

### `monthly_changes.py`
Monthly rainfall, median temperature, and minimum temperature, each as an overlaid box plot (distribution across years, per month, both sources on the same axes, with a continuous q1-q3 gradient fill). Writes a self-contained, mobile-responsive `monthly_changes.html`.

```bash
python3 monthly_changes.py
```

## CSV outputs

| File | Source | Rows | Columns |
| --- | --- | --- | --- |
| `zamardi_daily_minmax_10y.csv` | Open-Meteo / ERA5-Land grid cell | ~3,650 | `date, tmin_c, tmax_c, prcp_mm` |
| `zamardi_meteostat_daily_minmax_10y.csv` | Meteostat / Siófok station 12935 | ~3,640 | `date, tmin_c, tmax_c, prcp_mm` (precip from mid-2022 only) |

## Setup

```bash
python3 -m pip install -r requirements.txt
```

Requirements: `requests`, `meteostat`, `pandas`, `numpy`, `plotly` (the last three only needed for `monthly_changes.py`).

## Findings (1986–2026, Open-Meteo grid)

- **Latest spring frost on record (40 yrs):** 17 April 1997 (-0.7 °C).
- **Recent decade (2016+):** last frost rarely passes mid-April; 2026's last frost so far was 27 February.
- Trend: frost-free conditions arrive roughly **2–3 weeks earlier** than in the late 1980s / early 1990s.

## Precipitation: which source is closer to reality?

Both rainfall sources are biased in opposite directions. Over 1,426 overlapping days the daily Pearson r is **0.79** and monthly r is **0.90** — they track the same events, but differ systematically in volume.

| Source | Annualised mean | Vs. Lake Balaton climatology (~580–620 mm/yr) | Known bias |
| --- | --- | --- | --- |
| Open-Meteo / ERA5-Land | ~634 mm/yr | slightly high | ~5–10 % wet bias over central Europe, mostly summer convection |
| Meteostat / Siófok 12935 | ~496 mm/yr | clearly low | tipping-bucket undercatch (wind, evaporation, snow); 10–25 % is normal — observed gap here is 22 % |

**Practical guidance:**

| Question | Trust |
| --- | --- |
| Climate trends / decade-over-decade shifts | **Open-Meteo** — consistent methodology since 1940, no wind/snow bias |
| "Did it actually rain in Zamárdi yesterday?" | **Siófok** — real measurement, just biased low in volume |
| Absolute monthly totals (irrigation, hydrology) | Either with correction — Open-Meteo −7 % or Siófok +22 % |

For this repo's climate-shift narrative, Open-Meteo is the more honest baseline. Siófok station precipitation in Meteostat only starts in mid-2022, so it's also of limited use for trend work.

## License

Code released under the MIT License. Underlying weather data is subject to the licensing terms of Open-Meteo (CC BY 4.0) and Meteostat (CC BY-NC 4.0 for non-commercial use).
