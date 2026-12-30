"""Run the workbench's production readiness checks."""
import argparse
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1] / "workbench")
parser.add_argument("--json", action="store_true")
args = parser.parse_args()
doctor = args.root.resolve() / "doctor.py"
if not doctor.is_file():
    print("找不到工作台 doctor.py：", doctor, file=sys.stderr)
    raise SystemExit(1)
raise SystemExit(subprocess.call([sys.executable, str(doctor), *(["--json"] if args.json else [])],
                                 cwd=doctor.parent))
