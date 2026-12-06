import datetime as dt
from dataclasses import dataclass, field
from typing import Optional, Sequence, Tuple, Mapping

import numpy as np
from pandas import DataFrame

from apsimNGpy.core.model_tools import find_all_in_scope, CastHelper
from apsimNGpy.core.model_tools import find_child_of_class
from apsimNGpy.starter.starter import CLR
from apsimNGpy.logger import logger
from apsimNGpy.soils.helpers import _is_within_USA_mainland
from apsimNGpy.soils.soilgrid import get_soil_profile_soil_grid
from apsimNGpy.soils.soilmanager import DownloadsurgoSoiltables, OrganiseSoilProfile

Models = CLR.Models
Array, Double = CLR.System.Array, CLR.System.Double


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

# def _to_net_double_array(values) -> Array[Double]:
#     """Fast-ish conversion of a 1D numeric sequence to .NET double[]."""
#     a = np.asarray(values, dtype=np.float64)
#     # pythonnet marshaling from list -> double[] is reliable and reasonably fast
#     return Array[Double](a.tolist())


def _to_net_double_array(values) -> Array[Double]:
    """Safe conversion of a 1D numeric sequence to .NET double[]"""
    a = np.asarray(values, dtype=np.float64).ravel()

    net_arr = Array[Double](len(a))
    for i, v in enumerate(a):
        net_arr[i] = float(v)  # force System.Double-compatible value

    return net_arr


def fill_in_meta_info(*,
                      record_number=0,
                      asc_order=None,
                      asc_sub_order=None,
                      soil_type=None,
                      local_name=None,
                      site=None,
                      nearest_town=None,
                      region=None,
                      state=None,
                      country=None,
                      natural_vegetation=None,
                      apsoil_number=None,
                      latitude=0.0,
                      longitude=0.0,
                      location_accuracy=None,
                      year_of_sampling=None,
                      data_source=None,
                      comments=None):
    return {
        "RecordNumber": record_number,
        "ASCOrder": asc_order,
        "ASCSubOrder": asc_sub_order,
        "SoilType": soil_type,
        "LocalName": local_name,
        "Site": site,
        "NearestTown": nearest_town,
        "Region": region,
        "State": state,
        "Country": country,
        "NaturalVegetation": natural_vegetation,
        "ApsoilNumber": apsoil_number,
        "Latitude": latitude,
        "Longitude": longitude,
        "LocationAccuracy": location_accuracy,
        "YearOfSampling": year_of_sampling,
        "DataSource": data_source,
        "Comments": comments
    }


class Soils(Models.Soils.Soil):
    pass


@dataclass(order=True, slots=True, repr=False)
class SoilManager:
    simulation_model: Models.Core.Simulation
    lonlat: Optional[Tuple[float, float]] = None
    soil_tables: Optional[Mapping] = None
    soil_series: str = None
    thickness_sequence: Optional[Sequence[float] | str] = 'auto'
    thickness_value: int = None  # mm
    max_depth: Optional[int] = 2400  # mm
    n_layers: int = 10
    thinnest_layer: int = 100  # mm
    thickness_growth_rate: float = 1.5  # unit less
    soil_profile: Optional[Mapping] = None  # cached once
    source: str = 'soil grid'
    top_finert: float = 0.65
    top_fom: float = 180
    top_fbiom: float = 0.04
    fom_cnr: float = 40
    soil_cnr: float = 12
    top_urea: float = 0
    top_nh3: float = 0.5
    top_nh4: float = 0.05
    swcon: float = 0.3
    _profile_thickness: Optional[np.ndarray] = field(init=False, default=None, compare=False)

    def _target_thickness(self) -> np.ndarray:
        physical = find_child_of_class(self.simulation_model, child_class=Models.Soils.Physical)
        if physical is None:
            raise ValueError("The target APSIM simulation must have a Soil Physical model.")
        physical = CastHelper.CastAs[Models.Soils.Physical](physical) or physical
        thickness = np.asarray(physical.Thickness, dtype=float)
        if thickness.ndim != 1 or not thickness.size or not np.all(np.isfinite(thickness) & (thickness > 0)):
            raise ValueError("Target APSIM Physical.Thickness must contain positive, finite layer sizes in mm.")
        return thickness

    @staticmethod
    def _check_thickness(label, values, target) -> None:
        thickness = np.asarray(values, dtype=float)
        if not np.array_equal(thickness, target):
            raise ValueError(
                f"{label} has layer thicknesses {thickness.tolist()} mm. "
                f"Expected APSIM Physical.Thickness {target.tolist()} mm in the same order."
            )

    def _check_layer_table(self, name, table, target) -> None:
        if len(table) != target.size:
            raise ValueError(f"Soil table {name!r} has {len(table)} layers. Expected {target.size} APSIM layers.")
        if 'Thickness' in table:
            self._check_thickness(f"{name!r}.Thickness", table['Thickness'], target)

    def _ensure_soil_profile(self) -> np.ndarray:
        """Prepare a profile on the target grid and validate all replacement tables.

        Tables without explicit thicknesses must already be ordered on the target grid.
        """
        target = self._target_thickness()
        if self.thickness_sequence is not None and not (
            isinstance(self.thickness_sequence, str) and self.thickness_sequence == 'auto'
        ):
            self._check_thickness("thickness_sequence", self.thickness_sequence, target)
        elif self.thickness_value is not None:
            self._check_thickness("thickness_value", np.full(target.shape, self.thickness_value), target)

        if self._profile_thickness is not None:
            self._check_thickness("Prepared profile", self._profile_thickness, target)
        profile = self.soil_profile
        if profile is None:
            profile = self.soil_tables if isinstance(self.soil_tables, Mapping) else None
        if profile is None:
            if self.lonlat is None:
                raise ValueError("Supply a soil profile, soil tables, or coordinates for the replacement.")
            source = self.source.lower()
            if source == 'ssurgo':
                if not _is_within_USA_mainland(self.lonlat):
                    raise ValueError(f"Coordinates {self.lonlat} are outside the USA. Use source='isric'.")
                profile = self.get_soil_profile_from_lonlat_ssurgo(
                    self.lonlat, soil_series=self.soil_series, thickness_sequence=target.tolist(),
                    n_layers=target.size, max_depth=target.sum(),
                )
            elif source in ('isric', 'soil grid'):
                profile = get_soil_profile_soil_grid(
                    lonlat=self.lonlat, thickness_values_mm=target.tolist(), top_finert=self.top_finert,
                    top_fom=self.top_fom, top_fbiom=self.top_fbiom, fom_cnr=self.fom_cnr, soil_cnr=self.soil_cnr,
                    top_urea=self.top_urea, top_nh3=self.top_nh3, top_nh4=self.top_nh4, swcon=self.swcon,
                )
            else:
                raise NotImplementedError(f"Source {self.source!r} is unsupported. Choose 'isric' or 'ssurgo'.")

        if 'Thickness' in profile:
            self._check_thickness("Profile Thickness", profile['Thickness'], target)
        for name, table in profile.items():
            if name == 'soil_crop' and self._has_crop_tables(table):
                for crop, crop_table in table.items():
                    self._check_layer_table(f"soil_crop.{crop}", crop_table, target)
            elif name not in ('Thickness', 'meta_info') and isinstance(table, (DataFrame, Mapping)):
                self._check_layer_table(name, DataFrame(table) if isinstance(table, Mapping) else table, target)
        self.soil_profile = profile
        self._profile_thickness = target.copy()
        return target

    # @staticmethod
    def get_soil_profile_from_lonlat_ssurgo(self,
                                            lonlat,
                                            *,
                                            thickness_sequence=None,
                                            soil_series=None,
                                            thickness=None,
                                            max_depth=2400,
                                            n_layers=10, ):
        if thickness_sequence is None and thickness is None:
            raise ValueError("Supply thickness_sequence or thickness.")
        if thickness_sequence is not None and thickness is not None:
            logger.warning(
                'Both "thickness_sequence" and "thickness" are provided; only "thickness_sequence" will be used.'
            )

        date_str = dt.datetime.now().isoformat(timespec="seconds")

        sdf = DownloadsurgoSoiltables(lonlat=lonlat, select_componentname=soil_series, summarytable=False)
        if soil_series in sdf.componentname.unique():
            sdf = sdf[sdf['componentname'] == soil_series]
        elif soil_series is None:
            max_compo_value = sdf.prcent.max()
            sdf = sdf[sdf['prcent'] == max_compo_value]

        else:

            print(sdf.componentname.unique())
            raise KeyError(f"{soil_series} not any of the available ones: {', '.join(sdf.componentname.unique())}")
        # update
        soil_series = sdf['componentname'].iloc[0]
        mu_name = sdf['muname'].iloc[0]
        chkey = sdf['chkey'].iloc[0]
        soil_profile = OrganiseSoilProfile(sdf,
                                           thickness_values=thickness_sequence)
        try:
            rn = int(int(chkey))
        except TypeError as e:
            rn = 0
        meta_info = fill_in_meta_info(
            soil_type=mu_name,
            record_number=rn,
            latitude=lonlat[1],
            longitude=lonlat[0],
            local_name=soil_series,
            data_source=(
                f"{soil_series}: downloaded by apsimNGpy: `DownloadsurgoSoiltables` \n accessed from SSURGO on: {date_str}"

            ),
            comments=f"number of layers: {n_layers}, max depth: {max_depth}mm"
        )
        return soil_profile.cal_missingFromSurgo(metadata=meta_info,
                                                 top_finert=self.top_finert,
                                                 top_fom=self.top_fom,
                                                 top_fbiom=self.top_fbiom,
                                                 fom_cnr=self.fom_cnr,
                                                 soil_cnr=self.soil_cnr,
                                                 top_urea=self.top_urea,
                                                 top_nh3=self.top_nh3,
                                                 top_nh4=self.top_nh4)

    # ------------------------ Editors ------------------------

    def _set_layer_values(self, section, name, table, target) -> None:
        """Write layer values without letting depth labels redefine the layer grid."""
        if isinstance(table, Mapping):
            table = DataFrame(table)
        self._check_layer_table(name, table, target)
        attrs = set(dir(section))
        properties = [prop for prop in table if prop in attrs and prop != 'Depth']
        current = getattr(section, 'Thickness', None)
        if properties and 'Thickness' not in properties and current is not None and len(current):
            self._check_thickness(f"Target {name!r}.Thickness", current, target)
        values = {prop: _to_net_double_array(table[prop].to_numpy(copy=False)) for prop in properties}
        for prop, value in values.items():
            setattr(section, prop, value)

    def _edit_soil_section(self, section_key: str, model_type, data=None) -> None:
        target = self._ensure_soil_profile()
        section = find_child_of_class(self.simulation_model, child_class=model_type)
        if section is not None:
            section = CastHelper.CastAs[model_type](section) or section
        else:
            section = model_type()
        table = self.soil_profile[section_key] if data is None else data
        self._set_layer_values(section, section_key, table, target)

    def edit_solute_sections(self) -> None:
        target = self._ensure_soil_profile()
        for solute in find_all_in_scope(self.simulation_model, child_class=Models.Soils.Solute) or ():
            solute = CastHelper.CastAs[Models.Soils.Solute](solute) or solute
            table = self.soil_profile.get(solute.Name)
            if table is not None:
                self._set_layer_values(solute, solute.Name, table, target)

    @staticmethod
    def _has_crop_tables(table) -> bool:
        return isinstance(table, Mapping) and any(isinstance(value, DataFrame) for value in table.values())

    def edit_soil_crop(self, crops_in: Sequence[str] = ()) -> None:
        """Update existing crop profiles and add requested crops on the APSIM grid."""
        target = self._ensure_soil_profile()
        table = self.soil_profile.get('soil_crop')
        if table is None:
            return
        physical = find_child_of_class(parent=self.simulation_model, child_class=Models.Soils.Physical)
        if physical is None:
            return
        physical = CastHelper.CastAs[Models.Soils.Physical](physical) or physical
        crop_soils = find_all_in_scope(physical, child_class=Models.Soils.SoilCrop) or ()
        crop_tables = None
        if self._has_crop_tables(table):
            crop_tables = {name.casefold().removesuffix('soil'): values for name, values in table.items()}

        for crop_soil in crop_soils:
            crop_soil = CastHelper.CastAs[Models.Soils.SoilCrop](crop_soil) or crop_soil
            name = crop_soil.Name
            values = table if crop_tables is None else crop_tables.get(name.casefold().removesuffix('soil'))
            if values is not None:
                self._set_layer_values(crop_soil, name, values, target)
        for crop in crops_in or ():
            values = table if crop_tables is None else crop_tables.get(crop.casefold().removesuffix('soil'))
            if values is None:
                raise ValueError(f"No layer data available for requested crop {crop!r}.")
            crop_soil = Models.Soils.SoilCrop()
            crop_soil.Name = crop
            self._set_layer_values(crop_soil, crop, values, target)
            physical.Children.Add(crop_soil)

    # Thin wrappers
    def edit_soil_physical(self) -> None:
        self._edit_soil_section('physical', Models.Soils.Physical)

    def edit_soil_organic(self) -> None:
        self._edit_soil_section('organic', Models.Soils.Organic)

    def edit_soil_chemical(self) -> None:
        self._edit_soil_section('chemical', Models.Soils.Chemical)

    def edit_meta_info(self) -> None:
        self._ensure_soil_profile()
        soils = find_child_of_class(self.simulation_model, Models.Soils.Soil)
        cast__a_soil = CastHelper.CastAs[Models.Soils.Soil](soils)
        meta_info = self.soil_profile['meta_info']
        for key in meta_info:
            if hasattr(cast__a_soil, key):

                if key == 'RecordNumber':
                    value = int(meta_info[key])
                else:
                    value = meta_info[key]

                setattr(cast__a_soil, key, value)

    def edit_soil_water_balance(self) -> None:
        self._edit_soil_section('soil_water', Models.WaterModel.WaterBalance)

    def edit_soil_initial_water(self) -> None:
        self._edit_soil_section('water', Models.Soils.Water)

    # Stubs kept for future parity
    def edit_som(self) -> None:
        pass

    def edit_sim3(self) -> None:
        pass

    def edit_meta_data(self) -> None:
        pass

    def edit_soil_layer_structure(self) -> None:
        pass

    def edit_soil_crops(self) -> None:
        pass

    def edit_sim3_solute(self) -> None:
        pass


if __name__ == "__main__":
    from apsimNGpy.core.apsim import ApsimModel

    model = ApsimModel('Maize', out_path='out__maize.apsimx')
    soil = SoilManager(simulation_model=model.simulations[0], lonlat=(-93.97702, 42.8780025), soil_tables=[])
    # sp = soil.get_soil_profile_from_lonlat(lonlat=(-92.297702, 41.321), thickness=100)
    soil.edit_soil_physical()
    soil.edit_soil_chemical()
    soil.edit_soil_organic()
    soil.edit_soil_initial_water()
    soil.edit_solute_sections()
    soil.edit_soil_water_balance()
    soil.edit_soil_crop(crops_in=['Soybean'])
    model.save()
    model.preview_simulation()
