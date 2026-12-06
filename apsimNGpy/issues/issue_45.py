import numpy as np, pandas as pd
from apsimNGpy.manager.weathermanager import calculate_tav_amp

days = pd.date_range("2001-01-01", "2010-12-31")
season = 15 + 10 * np.cos(2 * np.pi * (days.dayofyear - 196) / 365.25)
met = pd.DataFrame({"maxt": season + 5, "mint": season - 5}, index=days)   # 10 °C daily range

tav, amp = calculate_tav_amp(met)
monthly = ((met.maxt + met.mint) / 2).groupby(met.index.month).mean()
print(amp, round(monthly.max() - monthly.min(), 2))   # 10.0  19.75