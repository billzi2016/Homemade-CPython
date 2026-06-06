"""本文件意图：

这是 py2pyc-parser 的主入口。

phase1 的目标不是手写完整编译器，而是先把 `py -> pyc` 这条链路搭起来：
1. 接收单个 `.py` 或一个目录
2. 读取源码并观察 AST
3. 生成 code object
4. 把结果写成 `.pyc`
5. 打印适合教学阅读的中间信息
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.compiler import compile_batch
from src.inspector import format_batch_report
from src.writer import DEFAULT_OUTPUT_DIR


def build_argument_parser() -> argparse.ArgumentParser:
    """构造命令行参数解析器。"""
    parser = argparse.ArgumentParser(
        description="Build persistent .pyc files from a .py file or directory.",
    )
    parser.add_argument(
        "input_path",
        help="Path to a .py file or a directory containing .py files.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory used to store generated .pyc files.",
    )
    parser.add_argument(
        "--optimize",
        type=int,
        default=-1,
        help="Optimization level passed to compile/pyc writer. Default keeps interpreter setting.",
    )
    return parser


def main() -> int:
    """主程序入口。"""
    parser = build_argument_parser()
    args = parser.parse_args()

    input_path = Path(args.input_path).resolve()
    output_dir = Path(args.output_dir).resolve()

    # 入口层只负责参数检查和结果展示。
    # 具体的读取、解析、编译、写出逻辑都下沉到 src/ 里。
    if not input_path.exists():
        print(f"Input path does not exist: {input_path}", file=sys.stderr)
        return 1

    try:
        reports = compile_batch(
            input_path=input_path,
            output_dir=output_dir,
            optimize=args.optimize,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except SyntaxError as exc:
        # 这里保留 SyntaxError 的基础信息，方便用户快速定位写错的样例。
        print(
            f"SyntaxError: {exc.filename}:{exc.lineno}:{exc.offset}: {exc.msg}",
            file=sys.stderr,
        )
        return 1

    print(format_batch_report(reports))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
