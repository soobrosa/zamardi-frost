"""Monthly aggregates of rainfall (sum) and median temperature for the two
Zamardi sources, laid out as year x month heatmaps. Outputs a self-contained
HTML that is responsive on mobile (4 stacked panels)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

OUT = "monthly_changes.html"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Minimum daily coverage to publish a monthly aggregate.
MIN_DAYS_RAIN = 25  # most months have 28-31; require ~80% coverage
MIN_DAYS_TEMP = 20


def monthly_grids(df, years):
    df = df.copy()
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["tmed"] = (df["tmin_c"] + df["tmax_c"]) / 2

    rain = np.full((len(years), 12), np.nan)
    temp = np.full((len(years), 12), np.nan)
    rain_days = np.zeros_like(rain, dtype=int)
    temp_days = np.zeros_like(temp, dtype=int)

    for i, y in enumerate(years):
        for m in range(1, 13):
            sub = df[(df["year"] == y) & (df["month"] == m)]
            if sub.empty:
                continue
            rd = sub["prcp_mm"].notna().sum()
            td = sub["tmed"].notna().sum()
            rain_days[i, m - 1] = rd
            temp_days[i, m - 1] = td
            if rd >= MIN_DAYS_RAIN:
                rain[i, m - 1] = sub["prcp_mm"].sum(skipna=True)
            if td >= MIN_DAYS_TEMP:
                temp[i, m - 1] = sub["tmed"].median(skipna=True)
    return rain, temp, rain_days, temp_days


om = pd.read_csv("zamardi_daily_minmax_10y.csv", parse_dates=["date"])
ms = pd.read_csv("zamardi_meteostat_daily_minmax_10y.csv", parse_dates=["date"])

years = sorted(set(om["date"].dt.year) | set(ms["date"].dt.year))

om_rain, om_temp, om_rd, om_td = monthly_grids(om, years)
ms_rain, ms_temp, ms_rd, ms_td = monthly_grids(ms, years)

# Shared color scales across sources for fair comparison.
rain_max = np.nanmax(np.concatenate([om_rain.ravel(), ms_rain.ravel()]))
temp_min = np.nanmin(np.concatenate([om_temp.ravel(), ms_temp.ravel()]))
temp_max = np.nanmax(np.concatenate([om_temp.ravel(), ms_temp.ravel()]))


def hover(grid, days, unit):
    rows = []
    for i, y in enumerate(years):
        row = []
        for m in range(12):
            v = grid[i, m]
            d = days[i, m]
            if np.isnan(v):
                row.append(f"{MONTHS[m]} {y}<br>no data ({d} days)")
            else:
                if unit == "mm":
                    row.append(f"{MONTHS[m]} {y}<br>{v:.1f} mm total<br>{d} days of data")
                else:
                    row.append(f"{MONTHS[m]} {y}<br>{v:.1f} degC median<br>{d} days of data")
        rows.append(row)
    return rows


fig = make_subplots(
    rows=4, cols=1,
    shared_xaxes=False, shared_yaxes=False,
    vertical_spacing=0.06,
    subplot_titles=[
        "Open-Meteo / ERA5-Land grid (121 m) - monthly rainfall (mm)",
        "Meteostat / Siofok station 12935 (~7.6 km) - monthly rainfall (mm)",
        "Open-Meteo / ERA5-Land grid (121 m) - median temperature (degC)",
        "Meteostat / Siofok station 12935 (~7.6 km) - median temperature (degC)",
    ],
)

# With 4 rows + 0.06 spacing, each subplot is ~0.205 tall; centers approx at 0.895, 0.645, 0.395, 0.145.
CBAR_Y = [0.895, 0.645, 0.395, 0.145]
CBAR_LEN = 0.205


def add_heat(z, days, unit, colorscale, zmin, zmax, row):
    fig.add_trace(go.Heatmap(
        z=z, x=MONTHS, y=years, colorscale=colorscale,
        zmin=zmin, zmax=zmax,
        text=[[f"{v:.0f}" if (not np.isnan(v) and unit == "mm")
               else (f"{v:.1f}" if not np.isnan(v) else "")
               for v in r] for r in z],
        texttemplate="%{text}",
        textfont=dict(size=10),
        hovertext=hover(z, days, unit),
        hoverinfo="text",
        colorbar=dict(
            title=unit,
            x=1.02, xanchor="left",
            y=CBAR_Y[row - 1], yanchor="middle",
            len=CBAR_LEN,
            thickness=12,
        ),
    ), row=row, col=1)


add_heat(om_rain, om_rd, "mm",   "Blues",    0,        rain_max, 1)
add_heat(ms_rain, ms_rd, "mm",   "Blues",    0,        rain_max, 2)
add_heat(om_temp, om_td, "degC", "RdYlBu_r", temp_min, temp_max, 3)
add_heat(ms_temp, ms_td, "degC", "RdYlBu_r", temp_min, temp_max, 4)

fig.update_yaxes(
    autorange="reversed",
    tickmode="array", tickvals=years, ticktext=[str(y) for y in years],
)
fig.update_xaxes(tickmode="array", tickvals=MONTHS, ticktext=MONTHS)

year_span = f"{years[0]}-{years[-1]}"
fig.update_layout(
    autosize=True,
    height=1400,
    title=dict(
        text=f"Zamardi - monthly rainfall and median temperature, {year_span}<br>"
             "<sub>blank cells = fewer than 25 (rain) / 20 (temp) days of valid data</sub>",
        x=0.5, xanchor="center",
    ),
    plot_bgcolor="white",
    paper_bgcolor="white",
    margin=dict(l=50, r=70, t=110, b=40),
)

html = fig.to_html(
    include_plotlyjs="cdn",
    full_html=True,
    config={"responsive": True, "displaylogo": False},
    default_width="100%",
    default_height="1400px",
)

mobile_head = (
    '<meta name="viewport" content="width=device-width, initial-scale=1">'
    '<style>'
    'html,body{margin:0;padding:0;background:#fff;}'
    '.plotly-graph-div{width:100%!important;max-width:1300px;margin:0 auto;}'
    '@media (max-width:600px){'
    '  .plotly-graph-div{height:1800px!important;}'
    '}'
    '</style>'
)
html = html.replace("<head>", "<head>" + mobile_head, 1)

with open(OUT, "w") as f:
    f.write(html)
print(f"wrote {OUT}")
