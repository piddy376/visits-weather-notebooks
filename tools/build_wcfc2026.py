#!/usr/bin/env python3
"""Build the WCFC 2026 (Tokyo) flood notebooks into wcfc2026/: recreate the animations in Umberto Modigliani's talk.

    python tools/build_wcfc2026.py            # write the notebooks
    python tools/build_wcfc2026.py --run DIR  # also execute them in DIR, keep outputs, copy the PNGs here

Two run on ECMWF open data with no account; two use GloFAS from the Copernicus Early Warning Data Store (free key).
"""
import os
import shutil
import sys

import nbformat as nbf

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "wcfc2026")
COLAB = "https://colab.research.google.com/github/piddy376/visits-weather-notebooks/blob/main/wcfc2026/"
RAW = "https://raw.githubusercontent.com/piddy376/visits-weather-notebooks/main/wcfc2026/"
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

PIP_OD = ('# Install the open-source tools (Colab / fresh machine). Takes ~1 minute.\n'
          '!pip install -q "earthkit-data[ecmwf-opendata]" cartopy')
PIP_EWDS = ('# Install the open-source tools (Colab / fresh machine). Takes ~1 minute.\n'
            '!pip install -q cdsapi cfgrib "earthkit-data[ecmwf-opendata]" cartopy')

CAVEAT = ("> Not an official ECMWF product. Model output is guidance, not a warning: for official forecasts and warnings "
          "use your national meteorological service (in Japan, the Japan Meteorological Agency).")

STYLE = r'''# A dark map style shared by the figures below
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np

BG, INK, MUTED = "#050d1e", "#ecf2fa", "#8aa0be"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#33455f", "font.size": 12})

def ramp(stops, name):
    """(value, colour, alpha) stops -> a colormap with transparency at the low end, and its norm."""
    vals = [s[0] for s in stops]
    cols = [mcolors.to_rgba(s[1], s[2]) for s in stops]
    cmap = mcolors.LinearSegmentedColormap.from_list(name, list(zip(np.linspace(0, 1, len(cols)), cols)))
    norm = mcolors.FuncNorm((lambda v: np.interp(v, vals, np.linspace(0, 1, len(vals))),
                             lambda u: np.interp(u, np.linspace(0, 1, len(vals)), vals)), vmin=vals[0], vmax=vals[-1])
    return cmap, norm

RAIN = ramp([(2, "#123a6e", 0.0), (10, "#1d5fa8", 0.45), (25, "#2a8fd0", 0.6), (50, "#3fc3e0", 0.68),
             (100, "#86dcef", 0.78), (150, "#f0a0e0", 0.85), (250, "#ff3d8b", 0.9), (400, "#ffb347", 0.95)], "rain")

def smooth(ax, da, cmap, norm=None, **kw):
    """Draw a lat/lon field as a smoothly interpolated image (bilinear), with no grid lines."""
    lat, lon = da.latitude.values, da.longitude.values
    d = (lon[1] - lon[0]) / 2
    origin = "upper" if lat[0] > lat[-1] else "lower"
    return ax.imshow(da.values, extent=[lon.min() - d, lon.max() + d, lat.min() - d, lat.max() + d], origin=origin,
                     cmap=cmap, norm=norm, interpolation="bilinear", transform=ccrs.PlateCarree(), zorder=2, **kw)

def dark_map(ax, box):
    ax.set_extent(box, ccrs.PlateCarree())
    ax.add_feature(cfeature.LAND.with_scale("10m"), facecolor="#1a2a42", zorder=0)
    ax.add_feature(cfeature.OCEAN.with_scale("10m"), facecolor="#07142a", zorder=0)
    ax.add_feature(cfeature.COASTLINE.with_scale("10m"), edgecolor="#5d8fc0", linewidth=0.6, zorder=3)
    ax.spines["geo"].set_edgecolor("#33455f")
    return ax'''

OD_LICENCE = """### Data & licence
ECMWF Open Data is free under **Creative Commons CC-BY-4.0**:
`© ECMWF · Source: www.ecmwf.int · CC-BY-4.0 and ECMWF Terms of Use`. No account, no key.
Rain gauges: Japan Meteorological Agency website, edited (hourly AMeDAS totals, reshaped; times converted to UTC).

[ECMWF open data](https://www.ecmwf.int/en/forecasts/datasets/open-data) · [earthkit](https://earthkit.ecmwf.int)"""

EWDS_LICENCE = """### Data & licence
GloFAS data: Copernicus Emergency Management Service, from the Early Warning Data Store, free and open
(CC-BY 4.0). ECMWF runs the GloFAS computational centre for the European Union. ECMWF Open Data:
`© ECMWF · CC-BY-4.0`.

[GloFAS](https://global-flood.emergency.copernicus.eu) · [Early Warning Data Store](https://ewds.climate.copernicus.eu) ·
[earthkit](https://earthkit.ecmwf.int)"""

KEY_MD = """## Your free Copernicus key

GloFAS data is free and open, but the Early Warning Data Store asks you to register once:
1. Create an account at [ewds.climate.copernicus.eu](https://ewds.climate.copernicus.eu) (an ECMWF or Climate Data
   Store login works).
2. Open the [historical](https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical) or
   [forecast](https://ewds.climate.copernicus.eu/datasets/cems-glofas-forecast) dataset page and accept its licence
   (Download tab, bottom of the page). You only do this once.
3. Copy your API key from your profile page and paste it below. It is kept only for this Colab session and is not
   saved in the notebook.

*GloFAS v5 is released on 10 December 2026 and the download form changes then; if a request below fails after that
date, check the dataset page for the new names.*"""
KEY = '''import os
from getpass import getpass
import cdsapi
key = os.environ.get("EWDS_KEY") or getpass("Copernicus (EWDS) API key: ")
ewds = cdsapi.Client(url="https://ewds.climate.copernicus.eu/api", key=key, quiet=True)
print("Copernicus key ready")'''

GAUGES = f'''import pandas as pd, urllib.request, os
CSV = "amedas_kyushu_20250809_20250812.csv"
if not os.path.exists(CSV):
    urllib.request.urlretrieve("{RAW}" + CSV, CSV)
obs = pd.read_csv(CSV, comment="#", parse_dates=["time_utc"])
obs["time_utc"] = obs.time_utc.dt.tz_localize(None)'''


def header(title, sub, name, body):
    return md(f"""# {title}
### {sub}

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB}{name})

{body}

*In Google Colab? Press **Runtime → Run all**. Nothing to install on your own computer.*

{CAVEAT}""")


def two_models():
    name = "twomodels_kyushu.ipynb"
    return name, ["twomodels_kyushu.png"], [
header("Same storm, two models", "IFS (physics) and AIFS (machine learning) · Kyushu, August 2025 · no account needed",
       name, """From Umberto Modigliani's talk at the Weather & Climate Forecast Conference, Tokyo, December 2026. Both
forecasts started at 00 UTC on 9 August 2025 (09:00 JST). The maps show the rain each one forecast for the 24 hours
from 15:00 JST on 10 August, next to the **rain gauges** of the Japan Meteorological Agency in the same colours.

The **IFS** model runs at **9 km** and the **AIFS** at about **31 km**; both are downloaded here from the open-data
archive, on its common grid of about **28 km**, so this notebook compares them on equal terms. (The animation in the
talk drew the IFS from its 9 km archive, so its wettest cell there is higher.)"""),
code(PIP_OD),
code("import pyproj                     # import before earthkit.data (avoids a crash at exit)\nimport earthkit.data as ekd\n" + STYLE),
md("## 1 · Choose the case\nChange the date, the hours and the box to try any event since AIFS became operational (25 February 2025)."),
code('''INIT, TIME = "2025-08-09", 0          # forecast start (UTC)
S0, S1 = 30, 54                         # hours after the start; the rain between them (multiples of 6)
BOX = [127.0, 133.6, 30.6, 34.6]        # west, east, south, north (Kyushu)'''),
md("## 2 · Fetch the rain\n`tp` is accumulated from the start of the forecast, so the rain in the window is the difference of two steps. IFS stores metres, AIFS millimetres."),
code('''def rain(model):
    ds = ekd.from_source("ecmwf-open-data", source="google", model=model, stream="oper", type="fc",
                         date=INIT, time=TIME, step=[S0, S1], param="tp").to_fieldlist().to_xarray()
    tp = ds["tp"].sel(latitude=slice(BOX[3] + 1, BOX[2] - 1), longitude=slice(BOX[0] - 1, BOX[1] + 1))
    if float(tp.max()) < 5:                 # metres (IFS) -> mm
        tp = tp * 1000
    return (tp.isel(step=1) - tp.isel(step=0)).clip(min=0).load()

r = {"IFS": rain("ifs"), "AIFS": rain("aifs-single")}
for k, v in r.items():
    print(f"{k:5s} wettest cell {float(v.max()):.0f} mm")'''),
md("## 3 · Add what the gauges measured\nOnly gauges with all 24 hours reported are kept."),
code(GAUGES + '''
import datetime as dt
t0 = dt.datetime.fromisoformat(INIT) + dt.timedelta(hours=TIME + S0)
t1 = t0 + dt.timedelta(hours=S1 - S0)
w = obs[(obs.time_utc > t0) & (obs.time_utc <= t1)]
g = w.groupby(["lat", "lon"]).precip_mm.agg(["sum", "count"]).reset_index()
g = g[g["count"] == S1 - S0]
print(f"{len(g)} gauges, wettest {g['sum'].max():.0f} mm")'''),
md("## 4 · Map them side by side"),
code('''cmap, norm = RAIN
fig, axs = plt.subplots(1, 2, figsize=(16, 7.4), subplot_kw={"projection": ccrs.PlateCarree()}, layout="constrained")
for ax, (k, v) in zip(axs, r.items()):
    dark_map(ax, BOX)
    smooth(ax, v, cmap, norm)
    ax.scatter(g.lon, g.lat, c=g["sum"].clip(lower=2.01), cmap=cmap, norm=norm, s=26, edgecolors=BG, linewidths=0.6,
               zorder=5, transform=ccrs.PlateCarree())
    sub = "physics-based · model 9 km" if k == "IFS" else "machine learning · model about 31 km"
    ax.set_title(f"{k}  ·  {sub}\\nwettest cell {float(v.max()):.0f} mm", loc="left", fontsize=14)
fig.suptitle("Same storm, two models · rain in 24 hours to 11 Aug 2025, 15:00 JST", x=0.02, ha="left",
             fontsize=20, fontweight="light")
cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=axs, orientation="horizontal", fraction=0.05,
                  pad=0.02, ticks=[10, 25, 50, 100, 250], shrink=0.5)
cb.set_label(f"mm · dots: {len(g)} rain gauges, wettest {g['sum'].max():.0f} mm (a gauge is a point, a cell an area)")
fig.text(0.02, -0.02, "Data: ECMWF Open Data (CC BY 4.0); gauges: Japan Meteorological Agency website, edited. "
         "Not an official ECMWF product.", color=MUTED, fontsize=9)
plt.savefig("twomodels_kyushu.png", dpi=110, bbox_inches="tight")
plt.show()'''),
md(OD_LICENCE)]


def ensemble():
    name = "ensemble_kyushu.ipynb"
    return name, ["ensemble_kyushu.png"], [
header("One storm, fifty AI forecasts", "AIFS ENS · the chance of heavy rain · Kyushu, August 2025 · no account needed",
       name, """From Umberto Modigliani's talk at the Weather & Climate Forecast Conference, Tokyo, December 2026.
**AIFS ENS** is ECMWF's machine-learned ensemble (about **31 km**): fifty forecasts started at the same moment,
each slightly different. Put together they give a **probability**: here, the share of members that forecast
more than 50 mm of rain in a day. The white dots are the rain gauges that actually measured more than that."""),
code(PIP_OD),
code("import pyproj                     # import before earthkit.data (avoids a crash at exit)\nimport earthkit.data as ekd\n" + STYLE),
md("## 1 · Choose the case"),
code('''INIT, TIME = "2025-08-09", 0
S0, S1 = 30, 54                     # the 24 hours to 11 Aug 2025, 15:00 JST
THRESHOLD = 50                      # mm in the window
BOX = [127.0, 133.6, 30.6, 34.6]'''),
md("## 2 · Fetch the fifty members\nAbout 30 MB per step for the whole globe; it is cut to the box straight away."),
code('''ds = ekd.from_source("ecmwf-open-data", source="google", model="aifs-ens", stream="enfo", type="pf",
                     number=list(range(1, 51)), date=INIT, time=TIME, step=[S0, S1], param="tp").to_fieldlist().to_xarray()
tp = ds["tp"].sel(latitude=slice(BOX[3] + 1, BOX[2] - 1), longitude=slice(BOX[0] - 1, BOX[1] + 1)).load()
members = (tp.isel(step=1) - tp.isel(step=0)).clip(min=0)        # (member, lat, lon), mm
prob = (members > THRESHOLD).mean("member") * 100
print(f"{members.sizes['member']} members; highest chance of > {THRESHOLD} mm: {float(prob.max()):.0f}%")'''),
md("## 3 · Fifty forecasts, side by side"),
code('''cmap, norm = RAIN
fig, axs = plt.subplots(5, 10, figsize=(18, 7), subplot_kw={"projection": ccrs.PlateCarree()})
for k, ax in enumerate(axs.flat):
    dark_map(ax, BOX)
    m = members.isel(member=k)
    smooth(ax, m, cmap, norm)
fig.suptitle("AIFS ENS: fifty forecasts of the same 24 hours of rain", x=0.02, ha="left", fontsize=18)
plt.show()'''),
md("## 4 · …become one probability"),
code(GAUGES + '''
w = obs[(obs.time_utc > "2025-08-10 06:00") & (obs.time_utc <= "2025-08-11 06:00")]
g = w.groupby(["lat", "lon"]).precip_mm.agg(["sum", "count"]).reset_index()
g = g[g["count"] == 24]
wet = g[g["sum"] > THRESHOLD]

pcmap = mcolors.LinearSegmentedColormap.from_list("p", [(0, (0.29, 0.20, 0.66, 0)), (0.1, (0.29, 0.20, 0.66, 0.3)),
        (0.4, (0.54, 0.32, 0.91, 0.6)), (0.7, (0.83, 0.41, 0.86, 0.75)), (1, (1.0, 0.82, 0.48, 0.95))])
fig, ax = plt.subplots(figsize=(13, 8), subplot_kw={"projection": ccrs.PlateCarree()})
dark_map(ax, BOX)
pm = smooth(ax, prob, pcmap, mcolors.Normalize(0, 100))
ax.scatter(wet.lon, wet.lat, s=24, color="white", edgecolors="#46d2eb", linewidths=1.2, zorder=6,
           transform=ccrs.PlateCarree(), label=f"rain gauges that measured more than {THRESHOLD} mm ({len(wet)})")
ax.legend(loc="lower left", facecolor=BG, edgecolor="#33455f", labelcolor=INK)
ax.set_title(f"Chance of more than {THRESHOLD} mm in 24 hours (share of 50 AIFS ENS members)", loc="left", fontsize=15)
fig.colorbar(pm, ax=ax, fraction=0.03, pad=0.02, label="% of members")
fig.text(0.02, 0.02, "Data: ECMWF Open Data, AIFS ENS (CC BY 4.0); gauges: Japan Meteorological Agency website, edited. "
         "Not an official ECMWF product.", color=MUTED, fontsize=9)
plt.savefig("ensemble_kyushu.png", dpi=110, bbox_inches="tight")
plt.show()'''),
md(OD_LICENCE)]


def indus():
    name = "indus_glofas.ipynb"
    return name, ["indus_glofas.png"], [
header("The Indus, monsoon 2022", "GloFAS river flow, day by day · free Copernicus key", name,
       """From Umberto Modigliani's talk at the Weather & Climate Forecast Conference, Tokyo, December 2026.
**GloFAS**, the Global Flood Awareness System of the Copernicus Emergency Management Service, simulates river flow for
the whole globe on a grid of about **5 km**. This notebook downloads its historical record (a simulation driven by the
ERA5 reanalysis: not a forecast and not gauge data) for Pakistan in the 2022 monsoon, maps the rivers as multiples of
their mid-June flow, and draws the hydrograph of the lower Indus near Kotri.

On 13 August 2022, GloFAS forecasts first pointed to a very large flood on the Indus (Copernicus EMS bulletin 162)."""),
code(PIP_EWDS),
md(KEY_MD),
code(KEY),
code("import pyproj\nimport xarray as xr\n" + STYLE),
md("## 1 · Choose the period and the box"),
code('''YEAR, MONTHS = "2022", ["06", "07", "08", "09"]
BOX = [60.0, 78.5, 23.4, 36.6]               # west, east, south, north
DAY = "2022-08-28"                           # the day to map
KOTRI = (68.37, 25.37)                       # lon, lat of the hydrograph'''),
md("## 2 · Download GloFAS river flow\nDaily mean discharge, about 40 MB. Queues on the Data Store can take a few minutes."),
code('''if not os.path.exists("indus.grib"):
    ewds.retrieve("cems-glofas-historical", {
        "system_version": ["version_4_0"], "hydrological_model": ["lisflood"], "product_type": ["consolidated"],
        "timespan": ["time_mean"], "variable": ["average_river_discharge_in_the_last_24_hours"],
        "year": [YEAR], "month": MONTHS, "day": [f"{d:02d}" for d in range(1, 32)],
        "data_format": "grib2", "download_format": "unarchived",
        "area": [BOX[3], BOX[0], BOX[2], BOX[1]]}, "indus.grib")
q = xr.open_dataset("indus.grib", engine="cfgrib", backend_kwargs={"indexpath": ""})["avg_dis"].load()
q = q.sel(time=slice("2022-06-15", "2022-09-30"))
print(q.sizes)'''),
md("## 3 · Map the rivers and draw the hydrograph\nRiver cells are those with a mean flow above 20 m³/s; colour shows the flow on `DAY` as a multiple of mid-June, size the flow itself."),
code('''base = q.sel(time=slice("2022-06-15", "2022-06-24")).mean("time").clip(min=40)
mean = q.mean("time")
day = q.sel(time=DAY)
ratio = (day / base).where(mean > 20)
LA, LO = np.meshgrid(q.latitude, q.longitude, indexing="ij")
ok = np.isfinite(ratio.values)
order = np.argsort(day.values[ok])
fcmap = mcolors.LinearSegmentedColormap.from_list("flow", ["#2a4a78", "#3f7fc0", "#46c8e8", "#c8f6ff", "#ff5ea8", "#ffb347"])

near = (abs(LA - KOTRI[1]) < 0.4) & (abs(LO - KOTRI[0]) < 0.4)
j, i = np.unravel_index(np.argmax(np.where(near, mean.values, -1)), near.shape)
hydro = q[:, j, i]

fig = plt.figure(figsize=(16, 8.5))
ax = fig.add_axes([0.33, 0.04, 0.66, 0.9], projection=ccrs.PlateCarree())
dark_map(ax, BOX)
sc = ax.scatter(LO[ok][order], LA[ok][order], c=ratio.values[ok][order], s=2 + 6 * np.log10(day.values[ok][order] / 10).clip(0),
                cmap=fcmap, norm=mcolors.LogNorm(0.5, 120), linewidths=0, zorder=4, transform=ccrs.PlateCarree())
ax.plot(LO[j, i], LA[j, i], "o", mfc="none", mec="white", ms=12, mew=1.5, zorder=6, transform=ccrs.PlateCarree())
fig.colorbar(sc, ax=ax, fraction=0.025, pad=0.01, label="× flow of mid-June")
fig.text(0.03, 0.88, "The Indus, monsoon 2022", fontsize=26, fontweight="light")
fig.text(0.03, 0.83, f"GloFAS river flow on {np.datetime_as_string(day.time.values, 'D')}", color=MUTED, fontsize=14)
hx = fig.add_axes([0.05, 0.18, 0.24, 0.45])
hx.plot(hydro.time, hydro, color="#c8f6ff", lw=2)
hx.axvline(np.datetime64("2022-08-13"), color="#f0962a", lw=1.5)
hx.text(np.datetime64("2022-07-01"), float(hydro.max()) * 0.98, "13 Aug: GloFAS points to\\na very large flood", color="#f0962a",
        fontsize=10, va="top")
hx.set_title("Lower Indus near Kotri (m³/s)", loc="left", fontsize=12)
hx.grid(color="#33455f", lw=0.5)
import matplotlib.dates as mdates
hx.xaxis.set_major_locator(mdates.MonthLocator()); hx.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
fig.text(0.03, 0.02, "Data: Copernicus Emergency Management Service, GloFAS v4 historical (consolidated). "
         "Not an official ECMWF product.", color=MUTED, fontsize=9)
plt.savefig("indus_glofas.png", dpi=110, bbox_inches="tight")
plt.show()
print(f"Simulated peak near Kotri: {float(hydro.max()):,.0f} m3/s on {str(hydro.idxmax('time').values)[:10]}")'''),
md(EWDS_LICENCE)]


def chain():
    name = "chain_kyushu.ipynb"
    return name, ["chain_kyushu.png"], [
header("One forecast, three realms", "Rain, soil and rivers from one start · Kyushu, August 2025 · free Copernicus key",
       name, """From Umberto Modigliani's talk at the Weather & Climate Forecast Conference, Tokyo, December 2026.
A flood forecast is a chain: **the atmosphere** (where and how much will it rain?), **the land** (will the ground
absorb it or shed it?) and **the river** (how will the channel respond?). This notebook takes all three from forecasts
started at 00 UTC on 9 August 2025: the rain from the IFS open data (about **28 km** grid) and the soil wetness and
river flow from the **GloFAS** forecast (about **5 km**) made from the same start.

(The talk's animation drew hourly rain and topsoil water from the 9 km IFS archive, which needs an ECMWF account.)"""),
code(PIP_EWDS),
md(KEY_MD),
code(KEY),
code("import pyproj\nimport xarray as xr\nimport earthkit.data as ekd\n" + STYLE),
md("## 1 · Choose the case"),
code('''INIT = "2025-08-09"
BOX = [128.0, 133.0, 30.8, 34.4]           # west, east, south, north
DAYS = 3                                    # how many days of rain, soil and river to show'''),
md("## 2 · Atmosphere: the rain\nAccumulated rain over the first `DAYS` days, from the IFS open-data archive (no key needed for this part)."),
code('''tp = ekd.from_source("ecmwf-open-data", source="google", model="ifs", stream="oper", type="fc", date=INIT, time=0,
                     step=[0, 24 * DAYS], param="tp").to_fieldlist().to_xarray()["tp"]
tp = tp.sel(latitude=slice(BOX[3] + 1, BOX[2] - 1), longitude=slice(BOX[0] - 1, BOX[1] + 1)).load()
rain = (tp.isel(step=-1) - tp.isel(step=0)) * 1000
print(f"wettest cell: {float(rain.max()):.0f} mm in {DAYS} days")'''),
md("## 3 · Land and river: the GloFAS forecast from the same start\nThe control member of the GloFAS ensemble, daily, and GloFAS's own record of early August for comparison."),
code('''area = [BOX[3], BOX[0], BOX[2], BOX[1]]
if not os.path.exists("glofas_fc.grib"):
    ewds.retrieve("cems-glofas-forecast", {
        "system_version": ["operational"], "hydrological_model": ["lisflood"], "product_type": ["control_forecast"],
        "variable": ["river_discharge_in_the_last_24_hours", "soil_wetness_index"],
        "year": [INIT[:4]], "month": [INIT[5:7]], "day": [INIT[8:10]],
        "leadtime_hour": [str(24 * d) for d in range(1, DAYS + 1)],
        "data_format": "grib2", "download_format": "unarchived", "area": area}, "glofas_fc.grib")
if not os.path.exists("glofas_early_aug.grib"):
    ewds.retrieve("cems-glofas-historical", {
        "system_version": ["version_4_0"], "hydrological_model": ["lisflood"], "product_type": ["intermediate"],
        "timespan": ["time_mean"], "variable": ["average_river_discharge_in_the_last_24_hours"],
        "year": ["2025"], "month": ["08"], "day": ["01", "02", "03", "04", "05"],
        "data_format": "grib2", "download_format": "unarchived", "area": area}, "glofas_early_aug.grib")
fc = xr.open_dataset("glofas_fc.grib", engine="cfgrib", backend_kwargs={"indexpath": ""})
print(list(fc.data_vars))
dis = fc["dis24"].isel(step=-1).load()
swv = fc[[v for v in fc.data_vars if v != "dis24"][0]].load()
swi = (swv.isel(step=-1) - swv.isel(step=0))                       # change in soil wetness since day 1
base = xr.open_dataset("glofas_early_aug.grib", engine="cfgrib", backend_kwargs={"indexpath": ""})["avg_dis"].mean("time").load()
ratio = (dis / base.clip(min=5)).where(base > 2)'''),
md("## 4 · One forecast, three realms"),
code('''rcmap, rnorm = RAIN
scmap = mcolors.LinearSegmentedColormap.from_list("soil", [(0, (0.11, 0.30, 0.29, 0.2)), (0.3, "#1f7a6a"),
                                                         (0.6, "#2bb08a"), (0.85, "#7be0b0"), (1, "#d8ffe9")])
fcmap = mcolors.LinearSegmentedColormap.from_list("flow", ["#2a4a78", "#3f7fc0", "#46c8e8", "#c8f6ff", "#ff5ea8", "#ffb347"])
fig, axs = plt.subplots(1, 3, figsize=(18, 7), subplot_kw={"projection": ccrs.PlateCarree()}, layout="constrained")
dark_map(axs[0], BOX); dark_map(axs[1], BOX); dark_map(axs[2], BOX)
a = smooth(axs[0], rain, rcmap, rnorm)
b = smooth(axs[1], swi.where(swi > 0.01), scmap, mcolors.Normalize(0, 0.2))
LA, LO = np.meshgrid(ratio.latitude, ratio.longitude, indexing="ij")
ok = np.isfinite(ratio.values)
c = axs[2].scatter(LO[ok], LA[ok], c=ratio.values[ok], s=2 + 8 * np.log10(dis.values[ok] / 2).clip(0), cmap=fcmap,
                   norm=mcolors.LogNorm(0.5, 120), linewidths=0, zorder=4, transform=ccrs.PlateCarree())
for ax, m, t, lab in ((axs[0], a, "1 · Atmosphere: where and how much will it rain?", f"mm in {DAYS} days (IFS)"),
                      (axs[1], b, "2 · Land: will the ground absorb or shed it?", f"rise in GloFAS soil wetness index, day 1 to {DAYS}"),
                      (axs[2], c, "3 · River: how will the rivers respond?", "× early-August flow (GloFAS)")):
    ax.set_title(t, loc="left", fontsize=13)
    cb = fig.colorbar(m, ax=ax, orientation="horizontal", fraction=0.05, pad=0.03, label=lab)
    if m is a:
        cb.set_ticks([10, 25, 50, 100, 250])
fig.suptitle(f"One forecast, three realms · Kyushu, started {INIT} 00 UTC, day {DAYS}", x=0.02, ha="left",
             fontsize=20, fontweight="light")
fig.text(0.02, -0.03, "Data: ECMWF Open Data (CC BY 4.0); Copernicus Emergency Management Service, GloFAS. "
         "Not an official ECMWF product.", color=MUTED, fontsize=9)
plt.savefig("chain_kyushu.png", dpi=110, bbox_inches="tight")
plt.show()'''),
md(EWDS_LICENCE)]


def write(name, cells, pngs, rundir=None):
    nb = nbf.v4.new_notebook(cells=cells, metadata={
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"}, "colab": {"provenance": []}})
    if rundir:
        from nbclient import NotebookClient
        os.makedirs(rundir, exist_ok=True)
        pip = nb.cells[1].source
        nb.cells[1].source = "# (install step skipped for the local run)"
        NotebookClient(nb, timeout=7200, kernel_name="python3", resources={"metadata": {"path": rundir}}).execute()
        nb.cells[1].source = pip; nb.cells[1].outputs = []; nb.cells[1].execution_count = None
        for c in nb.cells:
            if c.cell_type == "code":
                c.outputs = [o for o in c.outputs if not (o.get("output_type") == "stream" and o.get("name") == "stderr")]
        for p in pngs:
            shutil.copy(os.path.join(rundir, p), os.path.join(OUT, p))
    nbf.write(nb, os.path.join(OUT, name)); print("wrote", name, flush=True)


JOBS = {"twomodels": two_models, "ensemble": ensemble, "indus": indus, "chain": chain}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    rundir = sys.argv[sys.argv.index("--run") + 1] if "--run" in sys.argv else None
    only = [a for a in sys.argv[1:] if a in JOBS] or list(JOBS)
    for job in only:
        name, pngs, cells = JOBS[job]()
        write(name, cells, pngs, rundir)
