import requests
from datetime import date

LAT, LON = 46.8806, 17.9647  # Zamardi, Hungary

url = "https://api.open-meteo.com/v1/forecast"
params = {
    "latitude": LAT,
    "longitude": LON,
    "daily": "temperature_2m_min",
    "timezone": "Europe/Budapest",
    "past_days": 5,
    "forecast_days": 1,
}

r = requests.get(url, params=params, timeout=30)
r.raise_for_status()
data = r.json()

dates = data["daily"]["time"]
mins = data["daily"]["temperature_2m_min"]

print(f"Daily min temps in Zamardi (last 5 days + today, as of {date.today()}):\n")
print(f"{'Date':<14}{'Min Temp (C)':>12}  Frost?")
print("-" * 38)
last_frost = None
for d, t in zip(dates, mins):
    flag = "yes" if t is not None and t < 0 else ""
    if flag:
        last_frost = (d, t)
    print(f"{d:<14}{t:>12.1f}  {flag}")

print()
if last_frost:
    print(f"Most recent frost in window: {last_frost[0]} ({last_frost[1]:.1f} C)")
else:
    print("No frost in this window.")
