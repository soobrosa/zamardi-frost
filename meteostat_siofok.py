from datetime import date, timedelta
from meteostat import Point, stations, daily, Parameter

LAT, LON = 46.8806, 17.9647  # Zamardi
point = Point(LAT, LON)

near = stations.nearby(point, limit=5)
print("Nearest stations:")
print(near[["name", "country", "latitude", "longitude", "elevation", "distance"]])
print()

station_id = near.index[0]
station_name = near.iloc[0]["name"]

end = date.today() - timedelta(days=1)
start = end.replace(year=end.year - 10) + timedelta(days=1)

ts = daily(station_id, start, end, parameters=[Parameter.TMIN, Parameter.TMAX, Parameter.PRCP])
df = ts.fetch() if hasattr(ts, "fetch") else ts.df
df = df.rename(columns={"tmin": "tmin_c", "tmax": "tmax_c", "prcp": "prcp_mm"})[["tmin_c", "tmax_c", "prcp_mm"]]
df.index.name = "date"

csv_path = "zamardi_meteostat_daily_minmax_10y.csv"
df.to_csv(csv_path)

print(f"Station used: {station_name} (id={station_id})")
print(f"Wrote {len(df)} rows to {csv_path}")
print(f"Range: {df.index.min().date()} -> {df.index.max().date()}")
print()
print("First 3 rows:")
print(df.head(3))
print()
print("Last 3 rows:")
print(df.tail(3))
print()
print(f"Missing tmin: {df['tmin_c'].isna().sum()}, missing tmax: {df['tmax_c'].isna().sum()}, missing prcp: {df['prcp_mm'].isna().sum()}")
