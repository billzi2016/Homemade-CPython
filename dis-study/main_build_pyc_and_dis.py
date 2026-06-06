from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.compile_to_pyc import DEFAULT_OUTPUT_DIR as DEFAULT_PYC_OUTPUT_DIR
from src.compile_to_pyc import compile_one
from src.compile_to_pyc import iter_python_files
from src.pyc_to_dis_txt import DEFAULT_OUTPUT_DIR as DEFAULT_TXT_OUTPUT_DIR
from src.pyc_to_dis_txt import disassemble_one


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compile .py sources to .pyc and then disassemble them to .txt in one run."
    )
    parser.add_argument(
        "input_path",
        help="Path to a .py file or a directory containing .py files.",
    )
    parser.add_argument(
        "--pyc-output-dir",
        default=str(DEFAULT_PYC_OUTPUT_DIR),
        help="Directory used to store generated .pyc files.",
    )
    parser.add_argument(
        "--txt-output-dir",
        default=str(DEFAULT_TXT_OUTPUT_DIR),
        help="Directory used to store generated disassembly .txt files.",
    )
    args = parser.parse_args()

    input_path = Path(args.input_path).resolve()
    pyc_output_dir = Path(args.pyc_output_dir).resolve()
    txt_output_dir = Path(args.txt_output_dir).resolve()

    if not input_path.exists():
        print(f"Input path does not exist: {input_path}", file=sys.stderr)
        return 1

    # 先从输入路径中找出所有待编译的 .py 文件。
    # 这里沿用 compile_to_pyc.py 的扫描规则，保证单文件模式和目录模式行为一致。
    sources = list(iter_python_files(input_path))
    if not sources:
        print(f"No .py files found under: {input_path}", file=sys.stderr)
        return 1

    # 第一阶段：把所有 .py 编译成稳定保存的 .pyc。
    # compiled_outputs 会保留“本次刚刚生成/覆盖”的 .pyc 路径列表，
    # 这样第二阶段只处理这批文件，不会误扫其他历史产物。
    compiled_outputs = []
    for source in sources:
        pyc_path = compile_one(source, input_path, pyc_output_dir)
        compiled_outputs.append(pyc_path)
        print(f"[1/2] compiled: {source} -> {pyc_path}")

    # 第二阶段：把本次生成的 .pyc 继续反汇编成 .txt。
    # 这里把 pyc_output_dir 作为 root 传入，是为了让 .txt 输出路径与 .pyc 的相对结构保持一致。
    for pyc_path in compiled_outputs:
        txt_path = disassemble_one(pyc_path, pyc_output_dir, txt_output_dir)
        print(f"[2/2] disassembled: {pyc_path} -> {txt_path}")

    print()
    print("done:")
    print(f"  pyc count: {len(compiled_outputs)}")
    print(f"  pyc dir:   {pyc_output_dir}")
    print(f"  txt dir:   {txt_output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
