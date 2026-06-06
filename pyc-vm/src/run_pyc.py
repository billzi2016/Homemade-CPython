"""
本文件意图：
这个文件是 pyc-vm 的通用运行入口。

它本身不实现字节码语义，只负责：
1. 解析命令行参数
2. 选择 phase1 或 phase2 运行模式
3. 批量执行 .pyc
4. 输出汇总结果
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .loader import iter_pyc_files
from .runtime import Phase1PycVM
from .runtime import Phase2PycVM


def build_vm(mode: str):
    # 统一从这里选择运行模式，避免 main() 里堆太多分支。
    if mode == "phase1":
        return Phase1PycVM()
    if mode == "phase2":
        return Phase2PycVM()
    raise ValueError(f"Unknown mode: {mode}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run one .pyc file or a directory of .pyc files with pyc-vm."
    )
    parser.add_argument(
        "input_path",
        help="Path to a .pyc file or a directory containing .pyc files.",
    )
    parser.add_argument(
        "--mode",
        choices=["phase1", "phase2"],
        default="phase1",
        help="Choose compatibility mode or handwritten phase2 mode.",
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

    vm = build_vm(args.mode)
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
    print(f"  mode:    {args.mode}")
    print(f"  total:   {len(files)}")
    print(f"  passed:  {success_count}")
    print(f"  failed:  {len(failed)}")

    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
