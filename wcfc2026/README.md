# Floods and AI — Weather & Climate Forecast Conference, Tokyo, December 2026

Four notebooks that recreate the figures in Umberto Modigliani's special lecture, *Flood early warning in the AI era*.
**Scan a QR** (or click a Colab badge), press **Runtime → Run all**, then change one line to try your own case.
Model resolutions are given in kilometres: IFS 9 km, AIFS about 31 km, GloFAS about 5 km; the open-data grid is about 28 km.

Not an official ECMWF product. Model output is guidance, not a warning: for official forecasts and warnings use your
national meteorological service (in Japan, the Japan Meteorological Agency).

### ECMWF open data (no account)

**Same storm, two models.** IFS and AIFS rain for the same 24 hours over Kyushu, August 2025, with the JMA rain gauges.
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/piddy376/visits-weather-notebooks/blob/main/wcfc2026/twomodels_kyushu.ipynb)

<img src="twomodels_qr.png" width="200" align="left" hspace="20"/>
<img src="twomodels_kyushu.png" width="420"/>

<br clear="all"/>

**One storm, fifty AI forecasts.** The fifty AIFS ENS members, and the chance of more than 50 mm in a day they add up to.
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/piddy376/visits-weather-notebooks/blob/main/wcfc2026/ensemble_kyushu.ipynb)

<img src="ensemble_qr.png" width="200" align="left" hspace="20"/>
<img src="ensemble_kyushu.png" width="420"/>

<br clear="all"/>

### GloFAS (free Copernicus key)

GloFAS, the Global Flood Awareness System of the Copernicus Emergency Management Service, is free and open; the
Early Warning Data Store asks you to register once. Each notebook asks for your key with a hidden prompt and keeps it
only for the Colab session.

**One forecast, three realms.** Rain, soil wetness and river flow over Kyushu from forecasts started on 9 August 2025.
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/piddy376/visits-weather-notebooks/blob/main/wcfc2026/chain_kyushu.ipynb)

<img src="chain_qr.png" width="200" align="left" hspace="20"/>
<img src="chain_kyushu.png" width="420"/>

<br clear="all"/>

**The Indus, monsoon 2022.** GloFAS river flow across Pakistan, and the hydrograph of the lower Indus near Kotri.
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/piddy376/visits-weather-notebooks/blob/main/wcfc2026/indus_glofas.ipynb)

<img src="indus_qr.png" width="200" align="left" hspace="20"/>
<img src="indus_glofas.png" width="420"/>

<br clear="all"/>

---

Data: ECMWF Open Data (CC BY 4.0); Copernicus Emergency Management Service, GloFAS (CC BY 4.0); rain gauges: Japan
Meteorological Agency website, edited (`amedas_kyushu_20250809_20250812.csv`: hourly totals, times in UTC, station
names removed). Built by `tools/build_wcfc2026.py`.
