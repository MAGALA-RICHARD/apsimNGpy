import apsimNGpy.soils.soilgrid as sg

seen = []
def spy(**kw):
    seen.append((kw["lat"], kw["lon"]))
    raise SystemExit

sg.get_soil_grid_by_lonlat = spy
try:
    sg.get_soil_profile_soil_grid(lonlat=(137.6, -34.9), thickness_values_mm=[150, 150, 300])
except SystemExit:
    pass
print(seen)   # asked for Adelaide, (-34.9, 138.6); prints [(42.0, -92.5)]