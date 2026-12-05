# see issue description here; https://github.com/MAGALA-RICHARD/apsimNGpy/issues/47
import pandas as pd
import apsimNGpy.soils.soilgrid as sg

top = pd.DataFrame({"depth": ["0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm"],
                    "soc": [30.0, 20.0, 12.0, 8.0, 5.0]})
print(sg.extend_soil_profile("soc", top, thickness_mm=[20, 150, 300]))
# [34.  25.5 11.73]: the 0-20 mm layer gets 34, but SoilGrids' values only go up to 30