from __future__ import annotations

import argparse
import contextlib
import dis
import marshal
from pathlib import Path
import sys


# 当前模块已经放进 dis-study/src/，但默认产物目录仍然应该保留在上一级的
# dis-study/generated/txt，而不是写进 src/generated/txt。
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "generated" / "txt"

# 这里先按当前常见 CPython 版本的 .pyc 头大小 16 字节处理。
# 这 16 字节不是 code object 本身，而是 .pyc 的元信息头部。
# 真正可供 marshal.load(...) 读取的 code object 从后面才开始。
PYC_HEADER_SIZE = 16


def iter_pyc_files(path: Path):
    # 与 compile_to_pyc.py 保持一致，统一兼容单文件与目录两种输入模式。
    if path.is_file():
        if path.suffix == ".pyc":
            yield path
        return
    for item in sorted(path.rglob("*.pyc")):
        if item.is_file():
            yield item


def load_code_object(pyc_path: Path):
    # 读取 .pyc 的核心步骤：
    # 1. 以二进制方式打开
    # 2. 先跳过文件头
    # 3. 再用 marshal.load 读出 code object
    #
    # 这里拿到的 code object 才是 dis.dis(...) 需要的输入。
    with pyc_path.open("rb") as handle:
        handle.read(PYC_HEADER_SIZE)
        return marshal.load(handle)


def build_output_path(source: Path, root: Path, output_dir: Path) -> Path:
    # 输出命名规则与 compile_to_pyc.py 保持一致：
    # 单文件输入时，test_fib_basic.pyc -> test_fib_basic.txt
    # 目录输入时，保留相对目录层级
    if root.is_file():
        return output_dir / f"{source.stem}.txt"
    relative = source.relative_to(root)
    return output_dir / relative.with_suffix(".txt")


def disassemble_one(pyc_path: Path, root: Path, output_dir: Path) -> Path:
    # 先计算输出路径并创建父目录。
    destination = build_output_path(pyc_path, root, output_dir)
    destination.parent.mkdir(parents=True, exist_ok=True)

    # 从 .pyc 中取出 code object。
    code = load_code_object(pyc_path)

    # dis.dis 默认把结果打印到标准输出。
    # 这里用 redirect_stdout 把它重定向到文本文件中，得到可长期保留的 .txt 产物。
    #
    # 这样 generated/txt 下的文件就能直接作为：
    # - 人工阅读材料
    # - 与 pyc-parser 对照的参考输出
    # - 后续回归 diff 的基础样本
    with destination.open("w", encoding="utf-8") as handle:
        with contextlib.redirect_stdout(handle):
            dis.dis(code)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Disassemble .pyc files into persistent .txt outputs using dis."
    )
    parser.add_argument(
        "input_path",
        help="Path to a .pyc file or a directory containing .pyc files.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory used to store generated disassembly .txt files.",
    )
    args = parser.parse_args()

    input_path = Path(args.input_path).resolve()
    output_dir = Path(args.output_dir).resolve()

    if not input_path.exists():
        print(f"Input path does not exist: {input_path}", file=sys.stderr)
        return 1

    # 先统一收集待处理的 .pyc 文件。
    sources = list(iter_pyc_files(input_path))
    if not sources:
        print(f"No .pyc files found under: {input_path}", file=sys.stderr)
        return 1

    for source in sources:
        # 逐个反汇编，并打印“输入 .pyc -> 输出 .txt”的映射关系。
        destination = disassemble_one(source, input_path, output_dir)
        print(f"disassembled: {source} -> {destination}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
