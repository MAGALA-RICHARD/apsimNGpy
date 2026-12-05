# see issue 45 here; https://github.com/MAGALA-RICHARD/apsimNGpy/issues/46
import pandas as pd
import apsimNGpy.soils.soilgrid as sg

bands = pd.DataFrame({"depth": ["0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm"],
                      "LL15": [0.20, 0.21, 0.22, 0.23, 0.24]})
crop_df, crops = sg.soil_crop_params(bands, thickness_values_mm=[150, 150, 300, 300])
# we are returning a dict for each crop
for k, v in crop_df.items():
    # ('Maize', 'Wheat', 'Soybean') ['KL', 'LL', 'XF', 'KL', 'LL', 'XF', 'KL', 'LL', 'XF']
    print(k, v['KL'].to_numpy().ravel())   # what the writer sets as SoilCrop.KL
    # 12 values for 4 layers: [0.08 0.08 0.08 0.0655 0.0655 0.0655 ...]