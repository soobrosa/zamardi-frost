import requests
from datetime import date

LAT, LON = 46.8806, 17.9647  # Zamardi, Hungary
END_YEAR = date.today().year
START_YEAR = END_YEAR - 40

url = "https://archive-api.open-meteo.com/v1/archive"
params = {
    "latitude": LAT,
    "longitude": LON,
    "start_date": f"{START_YEAR}-01-01",
    "end_date": date.today().isoformat(),
    "daily": "temperature_2m_min",
    "timezone": "Europe/Budapest",
}

r = requests.get(url, params=params, timeout=60)
r.raise_for_status()
data = r.json()

dates = data["daily"]["time"]
mins = data["daily"]["temperature_2m_min"]

by_year = {}
for d, t in zip(dates, mins):
    y, m, _ = d.split("-")
    if int(m) > 6:
        continue
    if t is None:
        continue
    if t < 0.0:
        if y not in by_year or d > by_year[y][0]:
            by_year[y] = (d, t)

print(f"Last spring day (Jan-Jun) with min temp < 0 C in Zamardi ({START_YEAR}-{END_YEAR}):\n")
print(f"{'Year':<6}{'Date':<14}{'Min Temp (C)':>12}")
print("-" * 32)
for y in sorted(by_year):
    d, t = by_year[y]
    print(f"{y:<6}{d:<14}{t:>12.1f}")
