from __future__ import annotations

import argparse
from pathlib import Path
import py_compile
import sys


# 当前模块已经放进 dis-study/src/，但产物目录仍然应该保留在上一级的
# dis-study/generated/pyc，而不是写进 src/generated/pyc。
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "generated" / "pyc"


def iter_python_files(path: Path):
    # 统一处理“输入是单个文件”和“输入是一个目录”两种情况。
    # 如果是文件，只接受 .py；
    # 如果是目录，就递归扫描其中所有 .py 文件。
    if path.is_file():
        if path.suffix == ".py":
            yield path
        return
    for item in sorted(path.rglob("*.py")):
        if item.is_file():
            yield item


def build_output_path(source: Path, root: Path, output_dir: Path) -> Path:
    # 为 .pyc 生成一个稳定输出路径。
    #
    # 设计原则：
    # 1. 单文件输入时，直接输出成 <文件名>.pyc
    # 2. 目录输入时，尽量保留原始目录层级，便于之后反查来源
    #
    # 例如：
    # - 输入 tests/test_fib_basic.py
    #   输出 generated/pyc/test_fib_basic.pyc
    # - 如果未来 tests 下有子目录，也会一并保留相对路径结构
    if root.is_file():
        return output_dir / f"{source.stem}.pyc"
    relative = source.relative_to(root)
    return output_dir / relative.with_suffix(".pyc")


def compile_one(source: Path, root: Path, output_dir: Path) -> Path:
    # 先计算输出路径，并确保父目录存在。
    destination = build_output_path(source, root, output_dir)
    destination.parent.mkdir(parents=True, exist_ok=True)

    # 使用标准库 py_compile 显式指定 cfile。
    # 这样不会把结果丢到默认的 __pycache__，而是保存在我们项目约定的固定目录里。
    #
    # doraise=True 的作用是：
    # - 如果编译失败，直接抛异常
    # - 避免静默失败，方便批处理时及时发现问题
    py_compile.compile(
        str(source),
        cfile=str(destination),
        doraise=True,
    )
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compile a .py file or directory to persistent .pyc outputs."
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
    args = parser.parse_args()

    input_path = Path(args.input_path).resolve()
    output_dir = Path(args.output_dir).resolve()

    if not input_path.exists():
        print(f"Input path does not exist: {input_path}", file=sys.stderr)
        return 1

    # 先把目标列表收集出来，后续可以统一打印结果，也便于确认“目录里到底找到了哪些文件”。
    sources = list(iter_python_files(input_path))
    if not sources:
        print(f"No .py files found under: {input_path}", file=sys.stderr)
        return 1

    for source in sources:
        # 逐个编译并打印源文件与产物文件的映射关系。
        # 这对后续排查“某个 .pyc 是由哪个测试文件生成的”很有帮助。
        destination = compile_one(source, input_path, output_dir)
        print(f"compiled: {source} -> {destination}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
