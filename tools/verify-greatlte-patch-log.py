#!/usr/bin/env python3
"""Fail a GreatLTE build if any board patch was skipped or not attempted."""

import re
import sys
from pathlib import Path


def main() -> int:
    log_path = Path("build.log")
    patch_dir = Path("xnu/patches")
    if not log_path.is_file():
        print(f"missing XNU build log: {log_path}", file=sys.stderr)
        return 2

    expected = sorted(p.name for p in patch_dir.glob("*-greatlte-*.patch"))
    if not expected:
        print(f"no GreatLTE patches found in {patch_dir}", file=sys.stderr)
        return 2

    log = re.sub(r"\x1b\[[0-9;]*m", "", log_path.read_text(errors="replace"))
    lines = log.splitlines()
    failures = []
    for name in expected:
        mentions = [line for line in lines if name in line]
        if any("Skipping patch" in line for line in mentions):
            failures.append(f"{name}: skipped")
        elif not any("Applying patch:" in line for line in mentions):
            failures.append(f"{name}: no successful apply entry")

    if failures:
        print("GreatLTE patch application is incomplete:", file=sys.stderr)
        for failure in failures:
            print(f"  {failure}", file=sys.stderr)
        return 1

    print(f"Verified application of all {len(expected)} GreatLTE patches.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
