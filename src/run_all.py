"""Run all Polars + Iceberg + Polaris test scripts in order and report results."""

import subprocess
import sys
from pathlib import Path

SCRIPTS = [
    "01_create_table.py",
    "02_write_append.py",
    "03_read_scan.py",
    "04_write_overwrite.py",
    "05_sink_lazy.py",
]


def main() -> None:
    here = Path(__file__).parent
    results: list[tuple[str, bool]] = []

    for script in SCRIPTS:
        print(f"\n{'=' * 60}\n>>> {script}\n{'=' * 60}")
        proc = subprocess.run([sys.executable, str(here / script)])
        results.append((script, proc.returncode == 0))

    print(f"\n{'=' * 60}\nSUMMARY\n{'=' * 60}")
    for script, ok in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {script}")

    failed = sum(1 for _, ok in results if not ok)
    print(f"\n{len(results) - failed}/{len(results)} passed.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
