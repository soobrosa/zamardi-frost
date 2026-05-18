import csv
import requests
from datetime import date, timedelta

LAT, LON = 46.8806, 17.9647  # Zamardi, Hungary
OUT = "zamardi_daily_minmax_10y.csv"

end = date.today() - timedelta(days=1)
start = end.replace(year=end.year - 10) + timedelta(days=1)

url = "https://archive-api.open-meteo.com/v1/archive"
params = {
    "latitude": LAT,
    "longitude": LON,
    "start_date": start.isoformat(),
    "end_date": end.isoformat(),
    "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum",
    "timezone": "Europe/Budapest",
}

r = requests.get(url, params=params, timeout=120)
r.raise_for_status()
data = r.json()["daily"]

rows = list(zip(
    data["time"],
    data["temperature_2m_min"],
    data["temperature_2m_max"],
    data["precipitation_sum"],
))

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "tmin_c", "tmax_c", "prcp_mm"])
    w.writerows(rows)

print(f"Wrote {len(rows)} rows to {OUT}")
print(f"Range: {rows[0][0]} -> {rows[-1][0]}")
print()
print("First 3 rows:")
for r in rows[:3]:
    print(r)
print("Last 3 rows:")
for r in rows[-3:]:
    print(r)
