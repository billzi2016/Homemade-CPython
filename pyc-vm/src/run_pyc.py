from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .loader import iter_pyc_files
from .runtime import PycVM


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run one .pyc file or a directory of .pyc files with the phase-1 pyc-vm."
    )
    parser.add_argument(
        "input_path",
        help="Path to a .pyc file or a directory containing .pyc files.",
    )
    parser.add_argument(
        "--show-traceback",
        action="store_true",
        help="Print full traceback text for failed files.",
    )
    args = parser.parse_args()

    input_path = Path(args.input_path).resolve()
    if not input_path.exists():
        print(f"Input path does not exist: {input_path}", file=sys.stderr)
        return 1

    files = list(iter_pyc_files(input_path))
    if not files:
        print(f"No .pyc files found under: {input_path}", file=sys.stderr)
        return 1

    vm = PycVM()
    success_count = 0
    failed = []

    for path in files:
        result = vm.run_file(path)
        if result.ok:
            success_count += 1
            print(f"ok:   {path}")
        else:
            failed.append(result)
            print(
                f"fail: {path} [{result.error_type}] {result.error_message}"
            )
            if args.show_traceback and result.traceback_text:
                print(result.traceback_text.rstrip())

    print()
    print("summary:")
    print(f"  total:   {len(files)}")
    print(f"  passed:  {success_count}")
    print(f"  failed:  {len(failed)}")

    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
