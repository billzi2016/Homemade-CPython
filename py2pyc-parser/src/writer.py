"""本文件意图：

负责 `.pyc` 输出路径规则和实际写文件动作。

phase2 的第一步从这里开始：
- 不再调用 `py_compile` 直接生成 `.pyc`
- 自己写 `.pyc` header
- 自己把 `marshal` 后的 code object 字节流落盘

这样做还不等于完整手写编译器，但至少真正进入了“核心过程自己做”的阶段。
"""

from __future__ import annotations

import importlib.util
import marshal
import struct
from pathlib import Path
from types import CodeType


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "generated" / "pyc"
DEFAULT_TEXT_OUTPUT_DIR = PROJECT_DIR / "generated" / "txt"


def build_output_path(source: Path, root: Path, output_dir: Path) -> Path:
    """为源码文件计算一个稳定的 `.pyc` 输出路径。"""
    # 单文件输入时，直接输出成 <文件名>.pyc。
    if root.is_file():
        return output_dir / f"{source.stem}.pyc"

    # 目录输入时，保留相对目录结构，方便反查来源文件。
    relative = source.relative_to(root)
    return output_dir / relative.with_suffix(".pyc")


def build_text_output_path(source: Path, root: Path, output_dir: Path) -> Path:
    """为源码文件计算一个稳定的 `.txt` 输出路径。"""
    if root.is_file():
        return output_dir / f"{source.stem}.txt"

    relative = source.relative_to(root)
    return output_dir / relative.with_suffix(".txt")


def build_pyc_header(source_path: Path) -> bytes:
    """构造 timestamp-based `.pyc` header。"""
    # 这里采用 CPython 常见的 timestamp-based pyc 结构：
    # 1. 4 字节 magic number
    # 2. 4 字节 flags
    # 3. 4 字节 mtime
    # 4. 4 字节 source size
    #
    # phase2 的第一步先把这层格式自己写出来，后续再继续扩展更深的编译环节。
    source_stat = source_path.stat()
    magic_number = importlib.util.MAGIC_NUMBER
    flags = 0
    mtime = int(source_stat.st_mtime) & 0xFFFFFFFF
    source_size = int(source_stat.st_size) & 0xFFFFFFFF
    payload = struct.pack("<III", flags, mtime, source_size)
    return magic_number + payload


def build_pyc_bytes(code_object: CodeType, source_path: Path) -> bytes:
    """把 header 和 marshal 字节流拼成完整 `.pyc` 内容。"""
    # code object 的字节化仍然借助 marshal。
    # 这里先不自己实现 marshal 协议，但文件结构和写出动作已经自己接管。
    header = build_pyc_header(source_path)
    marshalled_code = marshal.dumps(code_object)
    return header + marshalled_code


def write_pyc_file(code_object: CodeType, source_path: Path, output_path: Path) -> None:
    """把 code object 写成固定路径的 `.pyc`。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # phase2 stage1 的关键改动就在这里：
    # `.pyc` 不再由标准库一把做完，而是先在内存里拼好字节，再自己写文件。
    pyc_bytes = build_pyc_bytes(code_object, source_path)
    output_path.write_bytes(pyc_bytes)


def write_text_report(output_path: Path, report_text: str) -> None:
    """把人类可读的报告文本写入 `.txt`。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report_text, encoding="utf-8")
