"""Monthly aggregates of rainfall and temperature for the two Zamardi sources:
rainfall, median temperature, and minimum temperature, each as an overlaid
box plot (distribution across years, per month, per source, with a
continuous q1-q3 gradient fill). Outputs a self-contained HTML that is
responsive on mobile."""
import json

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

OUT = "monthly_changes.html"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

SOURCE_LABEL = {"om": "Open-Meteo / ERA5-Land grid", "ms": "Meteostat / Siofok 12935"}


# Black -> indigo -> magenta -> crimson -> orange -> pale yellow, sampled
# directly from the reference gradient the user supplied.
GRADIENT_STOPS = [
    (0.000, "#000000"), (0.050, "#09041b"), (0.100, "#140836"),
    (0.150, "#290a4e"), (0.200, "#410a67"), (0.250, "#540f68"),
    (0.300, "#6a166b"), (0.350, "#7e1d6a"), (0.400, "#902666"),
    (0.450, "#a62e5e"), (0.500, "#b93658"), (0.550, "#c94145"),
    (0.600, "#d94d36"), (0.650, "#e55d29"), (0.700, "#f37217"),
    (0.750, "#f6880f"), (0.800, "#faa105"), (0.850, "#f8bb22"),
    (0.900, "#f6d43f"), (0.950, "#f5d542"), (1.000, "#f5d542"),
]


def _hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))


def neon_hue(t):
    t = min(max(t, 0.0), 1.0)
    for (t0, c0), (t1, c1) in zip(GRADIENT_STOPS, GRADIENT_STOPS[1:]):
        if t0 <= t <= t1:
            r0, g0, b0 = _hex_to_rgb(c0)
            r1, g1, b1 = _hex_to_rgb(c1)
            f = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            r, g, b = (round(a + (b_ - a) * f) for a, b_ in ((r0, r1), (g0, g1), (b0, b1)))
            return f"#{r:02x}{g:02x}{b:02x}"
    return GRADIENT_STOPS[-1][1]


NEON_COLORSCALE = [[t, c] for t, c in GRADIENT_STOPS]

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
    tmin = np.full((len(years), 12), np.nan)
    rain_days = np.zeros_like(rain, dtype=int)
    temp_days = np.zeros_like(temp, dtype=int)
    tmin_days = np.zeros_like(tmin, dtype=int)

    for i, y in enumerate(years):
        for m in range(1, 13):
            sub = df[(df["year"] == y) & (df["month"] == m)]
            if sub.empty:
                continue
            rd = sub["prcp_mm"].notna().sum()
            td = sub["tmed"].notna().sum()
            tnd = sub["tmin_c"].notna().sum()
            rain_days[i, m - 1] = rd
            temp_days[i, m - 1] = td
            tmin_days[i, m - 1] = tnd
            if rd >= MIN_DAYS_RAIN:
                rain[i, m - 1] = sub["prcp_mm"].sum(skipna=True)
            if td >= MIN_DAYS_TEMP:
                temp[i, m - 1] = sub["tmed"].median(skipna=True)
            if tnd >= MIN_DAYS_TEMP:
                tmin[i, m - 1] = sub["tmin_c"].min(skipna=True)
    return rain, temp, tmin, rain_days, temp_days, tmin_days


om = pd.read_csv("zamardi_daily_minmax_10y.csv", parse_dates=["date"])
ms = pd.read_csv("zamardi_meteostat_daily_minmax_10y.csv", parse_dates=["date"])

years = sorted(set(om["date"].dt.year) | set(ms["date"].dt.year))

om_rain, om_temp, om_tmin, om_rd, om_td, om_tnd = monthly_grids(om, years)
ms_rain, ms_temp, ms_tmin, ms_rd, ms_td, ms_tnd = monthly_grids(ms, years)

# Shared color scales across sources for fair comparison - the true min/max
# of the actual data, so hue is a real linear read of the value, not a range
# clipped by quartiles or a single source.
rain_lo = np.nanmin(np.concatenate([om_rain.ravel(), ms_rain.ravel()]))
rain_hi = np.nanmax(np.concatenate([om_rain.ravel(), ms_rain.ravel()]))
temp_min = np.nanmin(np.concatenate([om_temp.ravel(), ms_temp.ravel()]))
temp_max = np.nanmax(np.concatenate([om_temp.ravel(), ms_temp.ravel()]))
tmin_min = np.nanmin(np.concatenate([om_tmin.ravel(), ms_tmin.ravel()]))
tmin_max = np.nanmax(np.concatenate([om_tmin.ravel(), ms_tmin.ravel()]))


def month_column(grid, days, m):
    """Non-NaN (value, year, days) rows for one month column of a year x month
    grid, dropping years below the coverage threshold."""
    out = []
    for i, y in enumerate(years):
        v = grid[i, m]
        if not np.isnan(v):
            out.append((v, y, int(days[i, m])))
    return out


fig = make_subplots(
    rows=3, cols=1,
    shared_xaxes=False, shared_yaxes=False,
    vertical_spacing=0.06,
    row_heights=[1.2, 1.2, 1.2],
    subplot_titles=[
        "Monthly rainfall by source - distribution across years (mm)",
        "Monthly median temperature by source - distribution across years (degC)",
        "Monthly minimum temperature by source - distribution across years (degC)",
    ],
)


def yaxis_domain(row):
    return fig.layout["yaxis" if row == 1 else f"yaxis{row}"].domain


# Row domains are fixed once make_subplots lays them out; read them back rather
# than re-deriving row_heights/spacing math by hand.
BOX_ROWS = [1, 2, 3]
CBAR_Y = {r: sum(yaxis_domain(r)) / 2 for r in BOX_ROWS}
CBAR_LEN = {r: yaxis_domain(r)[1] - yaxis_domain(r)[0] for r in BOX_ROWS}


# Both boxes sit on the same x (true overlay); an unfilled outline keeps the
# two distributions readable where they overlap instead of blending into a
# muddy third color, and offsetting each source's points keeps them from
# interleaving into one illegible cloud. Line/point color is sequential (neon
# hue by each box's own median rainfall, shared scale across all 24 boxes);
# point marker shape is what now carries the source identity that color used
# to (Plotly's Box line has no dash option, so shape is the substitute channel).
POINT_OFFSET = {"om": -0.18, "ms": 0.18}
POINT_SYMBOL = {"om": "circle", "ms": "diamond"}

N_FILL_STOPS = 15

# Plotly's Box trace can only fill a box with one flat color, so the interior
# gradient (value -> hue, continuous from each box's own q1 to q3) is built
# here as pre-computed stops per panel and painted in by the injected script
# below, which reads each rendered box's own pixel geometry off the SVG at
# draw/resize time and swaps in a matching <linearGradient>.
box_gradient_stops_by_panel = []


def add_box_panel(row, grids, days, value_lo, value_hi, hover_unit):
    """One overlaid box-plot panel for the two sources. grids/days are
    {"om": array, "ms": array} year x month grids sharing one value scale
    (value_lo/value_hi = the true min/max across both sources, so the fill
    and outline hues are a real linear read of the data, not a clipped one)."""
    panel_data = {(source, m): month_column(grids[source], days[source], m)
                  for source in ("om", "ms") for m in range(12)}
    panel_quartiles = {key: tuple(np.percentile([v for v, _, _ in pts], [25, 75], method="linear"))
                        for key, pts in panel_data.items() if pts}
    span = value_hi - value_lo
    stops_by_box = []

    for source in ("om", "ms"):
        for m in range(12):
            pts = panel_data[(source, m)]
            if not pts:
                continue
            q1, q3 = panel_quartiles[(source, m)]
            outline_t = 0.5 if span == 0 else (np.median([v for v, _, _ in pts]) - value_lo) / span
            color = neon_hue(outline_t)
            ys = [v for v, _, _ in pts]

            stops = []
            for i in range(N_FILL_STOPS):
                frac = i / (N_FILL_STOPS - 1)
                value = q1 + (q3 - q1) * frac
                t = 0.5 if span == 0 else (value - value_lo) / span
                stops.append([frac, neon_hue(t)])
            stops_by_box.append(stops)

            fig.add_trace(go.Box(
                x=[MONTHS[m]] * len(ys), y=ys,
                legendgroup=source, showlegend=False,
                width=1.0, quartilemethod="linear",
                boxpoints="all", jitter=0.25, pointpos=POINT_OFFSET[source],
                marker=dict(
                    color=color, size=8 if source == "ms" else 7,
                    symbol=POINT_SYMBOL[source], line=dict(color="#fcfcfb", width=1),
                ),
                line=dict(color=color, width=2),
                fillcolor="rgba(0,0,0,0)",
                customdata=[(y, d) for _, y, d in pts],
                hovertemplate=(
                    "%{x} %{customdata[0]}<br>%{y:.1f} " + hover_unit + "<br>"
                    "%{customdata[1]} days of data<extra>" + SOURCE_LABEL[source] + "</extra>"
                ),
            ), row=row, col=1)

    box_gradient_stops_by_panel.append(stops_by_box)
    fig.add_trace(go.Scatter(
        x=[None], y=[None], mode="markers",
        marker=dict(
            size=0, color=[value_lo, value_hi], colorscale=NEON_COLORSCALE,
            cmin=value_lo, cmax=value_hi, showscale=True,
            colorbar=dict(
                title=hover_unit.split()[0], x=1.02, xanchor="left",
                y=CBAR_Y[row], yanchor="middle", len=CBAR_LEN[row], thickness=12,
            ),
        ),
        showlegend=False, hoverinfo="skip",
    ), row=row, col=1)


add_box_panel(1, {"om": om_rain, "ms": ms_rain}, {"om": om_rd, "ms": ms_rd},
              rain_lo, rain_hi, "mm total")
add_box_panel(2, {"om": om_temp, "ms": ms_temp}, {"om": om_td, "ms": ms_td},
              temp_min, temp_max, "degC median")
add_box_panel(3, {"om": om_tmin, "ms": ms_tmin}, {"om": om_tnd, "ms": ms_tnd},
              tmin_min, tmin_max, "degC minimum")

# Legend entries explain marker shape (source), decoupled from any one box's
# hue; each panel's own colorbar explains what the hue means there.
for source in ("om", "ms"):
    fig.add_trace(go.Scatter(
        x=[None], y=[None], mode="markers",
        marker=dict(color="#52514e", size=10, symbol=POINT_SYMBOL[source]),
        name=SOURCE_LABEL[source], legendgroup=source, showlegend=True,
        hoverinfo="skip",
    ), row=1, col=1)

for r in BOX_ROWS:
    fig.update_xaxes(categoryorder="array", categoryarray=MONTHS, row=r, col=1)
fig.update_yaxes(title="mm", gridcolor="#e1e0d9", zeroline=False, rangemode="tozero", row=1, col=1)
fig.update_yaxes(title="degC", gridcolor="#e1e0d9", zeroline=False, row=2, col=1)
fig.update_yaxes(title="degC", gridcolor="#e1e0d9", zeroline=False, row=3, col=1)

fig.update_layout(boxmode="overlay", boxgap=0, legend=dict(
    orientation="h", groupclick="togglegroup",
    x=0.01, y=yaxis_domain(1)[1] - 0.01, xanchor="left", yanchor="top",
    bgcolor="rgba(255,255,255,0.7)",
))

year_span = f"{years[0]}-{years[-1]}"
fig.update_layout(
    autosize=True,
    height=1300,
    title=dict(
        text=f"Zamardi - monthly rainfall, median and minimum temperature, {year_span}<br>"
             "<sub>box+points per source per month (o = Open-Meteo, &#9670; = Meteostat); "
             "box fill is a continuous gradient from q1 to q3, outline/points at the "
             "median</sub>",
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
    default_height="1300px",
)

mobile_head = (
    '<meta name="viewport" content="width=device-width, initial-scale=1">'
    '<style>'
    'html,body{margin:0;padding:0;background:#fff;}'
    '.plotly-graph-div{width:100%!important;max-width:1300px;margin:0 auto;}'
    '@media (max-width:600px){'
    '  .plotly-graph-div{height:1700px!important;}'
    '}'
    '</style>'
)
html = html.replace("<head>", "<head>" + mobile_head, 1)

# Plotly's Box trace only supports a flat fillcolor, so the continuous
# per-box gradient is painted in after render by reading each box's own
# rendered pixel geometry (its "d" path: q1/q3 edges) off the SVG and
# swapping in a matching <linearGradient>. Re-runs on every Plotly redraw
# (window resize, etc.) via the plotly_afterplot event so it never goes stale.
gradient_script = f"""
<script>
(function(){{
  var BOX_GRADIENTS_BY_PANEL = {json.dumps(box_gradient_stops_by_panel)};
  function applyBoxGradients(){{
    var gd = document.getElementsByClassName('plotly-graph-div')[0];
    if (!gd) return;
    var boxlayers = gd.querySelectorAll('.boxlayer');
    BOX_GRADIENTS_BY_PANEL.forEach(function(stopsByBox, panelIdx){{
      var boxlayer = boxlayers[panelIdx];
      if (!boxlayer) return;
      var traces = boxlayer.querySelectorAll(':scope > g.trace');
      stopsByBox.forEach(function(stops, i){{
        var trace = traces[i];
        if (!trace) return;
        var boxPath = trace.querySelector('path.box');
        if (!boxPath) return;
        var d = boxPath.getAttribute('d');
        var m = d.match(/M([-\\d.]+),([-\\d.]+)H([-\\d.]+)V([-\\d.]+)H([-\\d.]+)Z/);
        if (!m) return;
        var xLeft = parseFloat(m[1]), yBottom = parseFloat(m[2]), xRight = parseFloat(m[3]),
            yTop = parseFloat(m[4]);
        var cx = (xLeft + xRight) / 2;
        var svg = boxPath.closest('svg');
        if (!svg) return;
        var defs = svg.querySelector('defs');
        if (!defs) {{
          defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
          svg.insertBefore(defs, svg.firstChild);
        }}
        var gid = 'box-gradient-' + panelIdx + '-' + i;
        var grad = defs.querySelector('#' + gid);
        if (!grad) {{
          grad = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
          grad.setAttribute('id', gid);
          defs.appendChild(grad);
        }}
        grad.setAttribute('gradientUnits', 'userSpaceOnUse');
        grad.setAttribute('x1', cx); grad.setAttribute('x2', cx);
        grad.setAttribute('y1', yBottom); grad.setAttribute('y2', yTop);
        while (grad.firstChild) grad.removeChild(grad.firstChild);
        stops.forEach(function(stop){{
          var stopEl = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
          stopEl.setAttribute('offset', stop[0]);
          stopEl.setAttribute('stop-color', stop[1]);
          grad.appendChild(stopEl);
        }});
        boxPath.style.fill = 'url(#' + gid + ')';
        boxPath.style.fillOpacity = 1;
      }});
    }});
  }}
  function waitForPlot(){{
    var gd = document.getElementsByClassName('plotly-graph-div')[0];
    if (!gd || !gd._fullLayout) {{ setTimeout(waitForPlot, 50); return; }}
    gd.on('plotly_afterplot', applyBoxGradients);
    applyBoxGradients();
  }}
  waitForPlot();
}})();
</script>
"""
html = html.replace("</body>", gradient_script + "</body>", 1)

with open(OUT, "w") as f:
    f.write(html)
print(f"wrote {OUT}")
