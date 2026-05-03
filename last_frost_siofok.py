from datetime import date
from meteostat import stations, daily, Parameter, config

config.block_large_requests = False

STATION_ID = "12935"  # Siofok, HU

end = date.today()
start = date(end.year - 40, 1, 1)

ts = daily(STATION_ID, start, end, parameters=[Parameter.TMIN])
df = ts.fetch() if hasattr(ts, "fetch") else ts.df
df = df[["tmin"]].dropna()

spring = df[df.index.month <= 6].copy()
frost = spring[spring["tmin"] < 0.0].copy()
frost["year"] = frost.index.year

last_per_year = frost.groupby("year").tail(1)

print(f"Last spring frost per year at Siofok station (WMO 12935), {start.year}-{end.year}\n")
print(f"{'Year':<6}{'Date':<14}{'Tmin C':>8}")
print("-" * 28)
for ts_idx, row in last_per_year.iterrows():
    print(f"{row['year']:<6}{ts_idx.date().isoformat():<14}{row['tmin']:>8.1f}")
