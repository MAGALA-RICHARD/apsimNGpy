# This module does not directly import from `apsimNGpy.core` or `apsimNGpy.starter`
# to avoid errors when PythonNet is not configured or the APSIM binary path is unset.

from importlib import import_module
import os
import time
from pathlib import Path
from typing import TYPE_CHECKING
from apsimNGpy.config import configuration
from apsimNGpy.logger import logger
from apsimNGpy.config import get_apsim_bin_path, set_apsim_bin_path
_AutoBin = object()
from apsimNGpy.config import path_checker
#  Option 1
#############################
#
# Lazy-loading interface for apsimNGpy components.
#
# This module delays importing heavy submodules (e.g., APSIM, CLR bindings,
# optimization engines) until they are actually accessed.
# This allows users to use other utilities for setting APSIM bin path without raising errors
# -----------------------------------------------------------------------------
# Lazy import registry
# -----------------------------------------------------------------------------

_LAZY_IMPORTS = {
    # APSIM engine
    "ApsimModel": ("apsimNGpy.core.apsim", "ApsimModel"),

    # multicore utilities
    "MultiCoreManager": ("apsimNGpy.core.mult_cores", "MultiCoreManager"),

    'custom_parallel':('apsimNGpy.parallel.process', 'custom_parallel'),

    # runner
    "run_apsim_by_path": ("apsimNGpy.core.runner", "run_apsim_by_path"),

    # sensitivity analysis
    "run_sensitivity": ("apsimNGpy.sensitivity.sensitivity", "run_sensitivity"),
    "evaluate_model_sensitivity": ("apsimNGpy.sensitivity.sens_file", "evaluate_model_sensitivity"),
    "ConfigProblem": ("apsimNGpy.sensitivity.sensitivity", "ConfigProblem"),
    "SensitivityManager": ("apsimNGpy.core.sensitivity_manager", "SensitivityManager"),

    # experiments
    "ExperimentManager": ("apsimNGpy.core.experiment", "ExperimentManager"),
    "create_experiment_from_file": ("apsimNGpy.core.experiment", "create_experiment_from_file"),
    "create_factor_table": ("apsimNGpy.core.experiment", "create_factor_table"),

    # CLR runtime
    "CLR": ("apsimNGpy.starter.starter", "CLR"),

    # model utilities
    "model_tools": ("apsimNGpy.core.model_tools", None),

    # node utilities
    "get_node_by_path": ("apsimNGpy.core.model_loader", "get_node_by_path"),
    "get_node_and_type": ("apsimNGpy.core.model_loader", "get_node_and_type"),

    # optimization
    "MixedVariableOptimizer": (
        "apsimNGpy.optimizer.minimize.single_mixed",
        "MixedVariableOptimizer",
    ),
    "MixedProblem": ("apsimNGpy.optimizer.problems.smp", "MixedProblem"),

    # tests
    "unittests": ("apsimNGpy.tests.unittests", None),
    # variables
    'UniformVar': ('apsimNGpy.optimizer.problems.variables', 'UniformVar'),
    'QrandintVar': ('apsimNGpy.optimizer.problems.variables', 'UniformVar'),
    'QuniformVar': ('apsimNGpy.optimizer.problems.variables', 'UniformVar'),
    'RandintVar': ('apsimNGpy.optimizer.problems.variables', 'RandintVar'),
    'ChoiceVar': ('apsimNGpy.optimizer.problems.variables', 'ChoiceVar'),
    'GridVar': ('apsimNGpy.optimizer.problems.variables', 'GridVar'),
    # core utilities
    'set_apsim_bin_path': ('apsimNGpy.config', 'set_apsim_bin_path'),
    'get_apsim_bin_path': ('apsimNGpy.config', 'get_apsim_bin_path'),
    'path_checker': ('apsimNGpy.config', 'path_checker'),
    'apsim_bin_context': ('apsimNGpy.config', 'apsim_bin_context'),
    'load_crop_from_disk': ('apsimNGpy.config', 'load_crop_from_disk'),
    'configuration': ('apsimNGpy.config', 'configuration'),
    'start_pythonnet': ('apsimNGpy.config', 'start_pythonnet'),
    'DLL_DIR': ('apsimNGpy.config', 'DLL_DIR'),
    'Configuration': ('apsimNGpy.config', 'Configuration'),
    'locate_model_bin_path': ('apsimNGpy.config', 'locate_model_bin_path'),
    'scan_dir_for_bin': ('apsimNGpy.config', 'scan_dir_for_bin'),
    'auto_detect_apsim_bin_path': (
        'apsimNGpy.config',
        'auto_detect_apsim_bin_path',
    ),
    'is_scalar': ('apsimNGpy.core_utils.utils', 'is_scalar'),
    'timer': ('apsimNGpy.core_utils.utils', 'timer'),
    'collect_classes': ('apsimNGpy.core_utils.utils', 'collect_classes'),
    # error classes
    'ApsimRuntimeError': ('apsimNGpy.exceptions', 'ApsimRuntimeError'),
    'NodeNotFoundError': ('apsimNGpy.exceptions', 'NodeNotFoundError'),
    'TableNotFoundError': ('apsimNGpy.exceptions', 'TableNotFoundError'),
    'CastCompilationError': ('apsimNGpy.exceptions', 'CastCompilationError'),
}


# -----------------------------------------------------------------------------
# Lazy loader
# -----------------------------------------------------------------------------

def __getattr__(name):
    """
    Dynamically load apsimNGpy objects on first access.

    Parameters
    ----------
    name : str
        Attribute name requested from the module.

    Returns
    -------
    object
        Imported object or module.

    Raises
    ------
    AttributeError
        If attribute does not exist.
    """

    if name not in _LAZY_IMPORTS:
        raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

    module_name, attr_name = _LAZY_IMPORTS[name]

    module = import_module(module_name)

    value = module if attr_name is None else getattr(module, attr_name)

    # cache the object so future access is fast
    globals()[name] = value

    return value


# For static type checking
# -----------------------------------------------------------------
# NOTE:
# TYPE_CHECKING is False at runtime but True for static analyzers.
# This allows IDEs (VSCode, PyCharm) to detect class attributes
# without triggering heavy imports or CLR initialization.
# ______________________________________________________________
if TYPE_CHECKING:
    from apsimNGpy.core.apsim import ApsimModel  # noqa: F401
    from apsimNGpy.core.mult_cores import MultiCoreManager  # noqa: F401
    from apsimNGpy.core.runner import run_apsim_by_path  # noqa: F401
    from apsimNGpy.sensitivity.sens_file import evaluate_model_sensitivity, ConfigProblem  # noqa: F401
    from apsimNGpy.core.experiment import ExperimentManager  # noqa: F401
    from apsimNGpy.core.sensitivity_manager import SensitivityManager  # noqa: F401
    from apsimNGpy.starter.starter import CLR  # noqa: F401
    from apsimNGpy.core import model_tools  # noqa: F401
    from apsimNGpy.core.model_loader import get_node_by_path, get_node_and_type  # noqa: F401
    from apsimNGpy.optimizer.minimize.single_mixed import MixedVariableOptimizer  # noqa: F401
    from apsimNGpy.optimizer.problems.smp import MixedProblem  # noqa: F401
    from apsimNGpy.tests import unittests  # noqa: F401
    from apsimNGpy.optimizer.problems.variables import (UniformVar, QrandintVar, QuniformVar  # noqa: F401
                                                        )  # noqa: F401
    from apsimNGpy.config import (get_apsim_bin_path, path_checker,
                                  apsim_bin_context, load_crop_from_disk, configuration, start_pythonnet, DLL_DIR,
                                  Configuration, locate_model_bin_path, scan_dir_for_bin, auto_detect_apsim_bin_path
                                  )  # noqa: F401
    from apsimNGpy.core_utils.utils import is_scalar, timer, collect_classes # noqa: F401

    from apsimNGpy.exceptions import ApsimRuntimeError, NodeNotFoundError, TableNotFoundError, CastCompilationError  # noqa: F401
    from apsimNGpy.parallel.process import custom_parallel # noqa: F401


# option 2
# define the run time objects inside a callable class
# that way even if the APSIM bin configuration is not set packages errors do not affect entry point
# this is a refactoring class, I did not want to reconfigure apsim_bin-context

class Apsim:
    # see apsim_bin_context doc string
    """
   Lazy loader for APSIM modules dependent on .NET environment and a valid APSIM bin path.

   Avoids direct imports from `apsimNGpy.core` and `apsimNGpy.starter`
   until PythonNet and the APSIM binary are configured.

   After initialization, the following objects are loaded
   ApsimModel, MultiCoreManager, run_apsim_by_path,
   run_sensitivity, ConfigProblem,
   ExperimentManager, SensitivityManager.
   """
    # NOTE:
    # TYPE_CHECKING is False at runtime but True for static analyzers.
    # This allows IDEs (VSCode, PyCharm) to detect class attributes
    # without triggering heavy imports or CLR initialization.
    if TYPE_CHECKING:
        from apsimNGpy.core.apsim import ApsimModel  # noqa: F401
        from apsimNGpy.core.mult_cores import MultiCoreManager  # noqa: F401
        from apsimNGpy.core.runner import run_apsim_by_path  # noqa: F401
        from apsimNGpy.sensitivity.sensitivity import run_sensitivity, ConfigProblem  # noqa: F401
        from apsimNGpy.core.experiment import ExperimentManager  # noqa: F401
        from apsimNGpy.core.sensitivity_manager import SensitivityManager  # noqa: F401
        from apsimNGpy.starter.starter import CLR  # noqa: F401
        from apsimNGpy.core import model_tools  # noqa: F401
        from apsimNGpy.core.model_loader import get_node_by_path, get_node_and_type  # noqa: F401
        from apsimNGpy.optimizer.minimize.single_mixed import MixedVariableOptimizer  # noqa: F401
        from apsimNGpy.optimizer.problems.smp import MixedProblem  # noqa: F401
        from apsimNGpy.tests import unittests  # noqa: F401
        from apsimNGpy.optimizer.problems.variables import (UniformVar, QrandintVar, QuniformVar  # noqa: F401
                                                            )  # noqa: F401
        _ = ApsimModel

    def __init__(self, apsim_bin_path=_AutoBin, dotenv_path=None, bin_key=None):
        """
        Temporarily configure the APSIM-NG ``bin`` path used by ``apsimNGpy``

        Parameters
        ----------
        apsim_bin_path : str or os.PathLike or None, optional
            Explicit path to the APSIM ``bin`` directory
            (e.g., ``C:/APSIM/2025.05.1234/bin`` or
            ``/opt/apsim/2025.05.1234/bin``).

            If ``None`` (default), path on disk from config.ini file is used via get_apsim_bin_path method.

        dotenv_path : str or os.PathLike or None, optional
            Path to a ``.env`` file to load *before* resolution. expected key is "APSIM_BIN_PATH" or "APSIM_MODEL_PATH", or explicitly provided through `bin_key`

        bin_key : str, optional
            Custom environment variable name to read from the loaded ``.env``
            file (e.g., ``"APSIM_BIN_PATH_2025"``). Ignored when empty.
            Default is ``""``.

        Returns
        -------
        object
            A runtime context exposing the following ``apsimNGpy`` attributes:

            - ``ApsimModel`` from ``apsimNGpy.core.apsim``
            - ``MultiCoreManager`` from ``apsimNGpy.core.mult_cores``
            - ``run_apsim_by_path`` from ``apsimNGpy.core.runner``
            - ``run_sensitivity`` from ``apsimNGpy.sensitivity.sensitivity``
            - ``ConfigProblem`` from ``apsimNGpy.sensitivity.sensitivity``
            - ``ExperimentManager`` from ``apsimNGpy.core.experiment``
            - ``SensitivityManager`` from ``apsimNGpy.core.sensitivitymanager``

        Raises
        ------
        ValueError
            If no APSIM ``bin`` path can be resolved from ``dotenv_path``,
            ``apsim_bin_path``, or the process environment.

        FileNotFoundError
            If the resolved path does not exist.

        Notes
        -----
        - Python.NET assemblies cannot be unloaded from a running process.
          This context only restores path configuration for **future imports**.
        - Do not nest this context across different bin paths in the same script; the underlying configuration
          is process-global.

        Examples
        --------
        Use an explicit path::

            with Apsim(r"C:/APSIM/2025.05.1234/bin") as apsim:
                model = apsim.ApsimModel("Wheat")

        Use a ``.env`` file with a custom key::

            from pathlib import Path

            with Apsim(dotenv_path=Path(".env",
                bin_key="APSIM_BIN_PATH") as apsim:
                model =apsim.ApsimModel('Wheat")

        Use automatic resolution (``.env`` in project root)::

            with Apsim() as apsim:
                 model =apsim.ApsimModel('Wheat")

        Verify restoration::

            prev = get_apsim_bin_path()

            with apsim_bin_context(r"C:/APSIM/X.Y.Z/bin"):
                pass

            assert get_apsim_bin_path() != prev

        .. versionadded:: 0.39.10.20

        """
        self._previous = configuration.bin_path
        # Case 1: Explicit APSIM path provided
        if apsim_bin_path is not None and apsim_bin_path is not _AutoBin:
            apsim_bin_path = Path(apsim_bin_path).resolve()

        # Case 2: dotenv provided (and explicit path not provided)
        elif isinstance(dotenv_path, (str, Path)):
            dep = Path(dotenv_path).resolve()

            if not dep.exists():
                raise FileNotFoundError(
                    f"Cannot find specified env path {dotenv_path} on disk"
                )

            from dotenv import load_dotenv
            load_dotenv(dotenv_path=dep)

            apsim_bin_path = (

                    os.getenv("APSIM_BIN_PATH")
                    or os.getenv("APSIM_MODEL_PATH")
            ) if not bin_key else os.getenv(str(bin_key))

            if apsim_bin_path is None:
                raise EnvironmentError(
                    f"Could not find APSIM bin path in {dep}"
                )

            apsim_bin_path = Path(apsim_bin_path).resolve()

        # Case 3: Auto-detect
        elif apsim_bin_path is _AutoBin:
            apsim_bin_path = get_apsim_bin_path()

        # Case 4: Nothing provided
        else:
            raise ValueError(
                "Specify either apsim_bin_path, dotenv_path, or use _AutoBin."
            )
        if Path(str(apsim_bin_path)).resolve() != Path(str(self._previous)).resolve():
            # no need to change because it will be automatically discovered by the starter module or config module
            # in addition, reloading a binary path will create trouble
            configuration.bin_path = apsim_bin_path
            configuration.set_temporal_bin_path(apsim_bin_path)
        self.bin_path = apsim_bin_path

    def __getattr__(self, name):
        """
            Load modules dynamically when accessed.
            """

        if name not in _LAZY_IMPORTS:
            raise AttributeError(f"{self.__class__.__name__} has no attribute {name}")

        module_name, attr_name = _LAZY_IMPORTS[name]

        module = import_module(module_name)

        value = module if attr_name is None else getattr(module, attr_name)

        # cache the loaded attribute
        setattr(self, name, value)

        return value

    def __dir__(self):
        """
        Expose lazily loaded attributes to dir() and IDE autocomplete.
        """
        return sorted(
            set(super().__dir__()) |
            set(_LAZY_IMPORTS.keys())
        )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Context manager exit hook.

        This method intentionally performs no action.

        After several tests,I have come to a conclusion that APSIM binaries (via Python.NET) cannot be unloaded from a running
        process once the CLR has been initialized. As a result, switching
        or reloading different APSIM binary versions within the same
        process is not supported.

        The context manager therefore does not attempt any cleanup or
        restoration of the loaded assemblies. It exists only to preserve
        backward compatibility.
        """
        if self.path_checker(self._previous):
            if Path(self._previous).resolve() != Path(configuration.bin_path).resolve():
                configuration.bin_path = self._previous


__all__ = [
    'Apsim',
    'start_pythonnet',
    'DLL_DIR',
    'logger', 'configuration',
    *_LAZY_IMPORTS.keys()
]

if __name__ == '__main__':
    with Apsim() as app:
        pass
    evp = '../.env'
    if Path(evp).exists():
        with Apsim(dotenv_path='../.env', bin_key=7990) as apsim:
            with apsim.ApsimModel('Maize') as m:
                a = time.perf_counter()
                m.add_crop_replacements()
                m.add_replacements(*m.inspect_model('Models.Climate.Weather'))
                print(m.inspect_model('Models.Soils.Physical'))
                print(m.has_node('.Simulations.Simulation.Field.Soil.Physical.MaizeSoil',
                                 node_type='Models.Soils.SoilCrop'))
                m.tree()
                m.run(verbose=True)
                df = m.results
                b = time.perf_counter()
                print(b - a, 'seconds')
                print(apsim.unittests)
                print(apsim.MultiCoreManager)
                print(apsim.ConfigProblem)
                # print(m.results)
                import Models

                cc = collect_classes(Models)
                cc.append_simulation(Models.Functions.Constant)
                bg = []
                for i in set(cc):
                    try:
                        names = m.inspect_model(i, fullpath=False)
                        paths = m.inspect_model(i)
                        if names:
                            data = dict(zip(paths, names))
                            bg.append(data)
                    except TypeError:
                        print(i, 'failed')
                    except AttributeError:
                        print(i, 'failed due to AttributeError')
                m.inspect_model(Models.Functions.Constant)
                import re

                params = m.inspect_model_parameters(
                    model_type="Models.Report",
                    model_name="Report"
                )

                v = [re.sub(r"\[|\]", "", s) for s in params['VariableNames']]
                out = []
                for values in v:
                    obj = re.search(r"as\s+(\w+)$", values)
                    str_var = obj.group(1) if obj else []
                    if str_var:
                        out.append(str_var)
                    else:
                        out.append(values)
