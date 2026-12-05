"""Generate API directives and configure APSIM during Sphinx builds."""
from __future__ import annotations

import atexit
import os
import sys
from contextlib import ExitStack
from importlib import import_module
from pathlib import Path

DOC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = DOC_DIR.parent
OUTPUT_FILE = DOC_DIR / "api.rst"
PACKAGE_NAME = "apsimNGpy"

MODULES = (
    "apsimNGpy.config",
    "apsimNGpy.exceptions",
    "apsimNGpy.core.apsim",
    "apsimNGpy.core.experiment",
    "apsimNGpy.core.mult_cores",
    "apsimNGpy.core.runner",
    "apsimNGpy.core.sensitivity_manager",
    "apsimNGpy.core_utils.database_utils",
    "apsimNGpy.optimizer.minimize.single_mixed",
    "apsimNGpy.optimizer.problems.back_end",
    "apsimNGpy.optimizer.problems.smp",
    "apsimNGpy.parallel.process",
    "apsimNGpy.sensitivity.sens_file",
    "apsimNGpy.sensitivity.sensitivity",
    "apsimNGpy.validation.evaluator",
)


def heading(title, char="-"):
    return f"{title}\n{char * len(title)}\n\n"


def docs(output_file=OUTPUT_FILE):
    """Generate directives; Sphinx imports and documents the modules later."""
    sections = [
        ".. _api_ref:\n\n",
        heading(f"{PACKAGE_NAME}: API Reference", "="),
        "Public classes, functions and their members.\n\n",
    ]
    for module in MODULES:
        sections.extend([
            heading(module),
            f".. automodule:: {module}\n",
            "   :members:\n",
            "   :undoc-members:\n",
            "   :inherited-members:\n",
            "   :show-inheritance:\n",
            "   :ignore-module-all:\n",
            "   :member-order: bysource\n\n",
        ])

    output = Path(output_file)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(sections), encoding="utf-8")
    print(f"Generated {output} with {len(MODULES)} module directives.")
    return output


def get_binary_path():
    """Load documentation settings before importing apsimNGpy."""
    from dotenv import load_dotenv

    load_dotenv(DOC_DIR / "apsimNGpy.env")
    configured = os.getenv("DOC_APSIM_BINARIES")
    if not configured:
        from apsimNGpy.config import get_apsim_bin_path
        configured = get_apsim_bin_path()

    if not configured:
        raise RuntimeError("Set DOC_APSIM_BINARIES to the APSIM bin directory.")

    path = Path(configured).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path = path.resolve()
    if not path.is_dir():
        raise FileNotFoundError(f"APSIM binary directory does not exist: {path}")
    return path


def setup(app):
    """Sphinx extension: keep the APSIM context active throughout the build."""
    sys.path.insert(0, str(PROJECT_ROOT))
    binary_path = get_binary_path()

    from apsimNGpy.config import apsim_bin_context

    runtime = ExitStack()
    try:
        runtime.enter_context(apsim_bin_context(binary_path))

        # Fail explicitly here rather than producing empty autodoc sections.
        for name in MODULES:
            try:
                import_module(name)
            except Exception as error:
                raise RuntimeError(
                    f"Cannot import {name} during the Sphinx build. "
                    f"APSIM directory: {binary_path}"
                ) from error

        docs()
    except BaseException:
        runtime.close()
        raise

    def close_runtime(app, exception):
        runtime.close()

    app.connect("build-finished", close_runtime)
    atexit.register(runtime.close)
    return {"version": "1.0", "parallel_read_safe": False,
            "parallel_write_safe": False}


if __name__ == "__main__":
    docs()