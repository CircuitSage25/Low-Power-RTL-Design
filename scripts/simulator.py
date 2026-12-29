"""Run the compiler distributed with the installed Python package.

The upstream CLI prefers any system installation it finds on PATH.
Select the wheel explicitly so older distro headers and binaries cannot mix.
"""
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import os
import sys

requirements = Path(__file__).resolve().parents[1] / "requirements.txt"
for requirement in requirements.read_text().splitlines():
    package, expected = requirement.split("==")
    try:
        found = version(package)
    except PackageNotFoundError:
        found = "missing"
    if found != expected:
        sys.exit(f"{package} {found}. Run python3 -m pip install -r requirements.txt")

import verilator

root = Path(verilator.__file__).resolve().parent
exe = root / "bin" / "verilator"
if not exe.is_file():
    sys.exit(f"Missing simulator at {exe}. Reinstall the pinned wheel.")
os.environ.pop("VERILATOR_BIN", None)
os.environ["VERILATOR_ROOT"] = str(root)
os.environ["CXXFLAGS"] = os.environ.get("CXXFLAGS", "") + " --std=c++20 -DVL_TIME_CONTEXT"
os.execv(str(exe), [str(exe), *sys.argv[1:]])
