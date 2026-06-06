from __future__ import annotations

import marshal
from pathlib import Path
import types


# 当前项目是用 Python 3.13 生成 .pyc，所以这里先按 16 字节 header 处理。
# 后续如果要支持更多版本，可以把 header 解析独立出来，而不是写死常量。
PYC_HEADER_SIZE = 16


def read_pyc_header(path: Path) -> bytes:
    # 读取并返回 .pyc 头部原始字节。
    # 第一版 VM 暂时只需要“跳过它”，但把它单独保留成函数，
    # 后续做版本识别、magic number 校验会更方便。
    with path.open("rb") as handle:
        return handle.read(PYC_HEADER_SIZE)


def load_code_object(path: Path) -> types.CodeType:
    # 从 .pyc 中取出顶层 code object。
    #
    # 流程：
    # 1. 打开 .pyc
    # 2. 先跳过 header
    # 3. 用 marshal.load(...) 读出 code object
    with path.open("rb") as handle:
        handle.read(PYC_HEADER_SIZE)
        code = marshal.load(handle)
    if not isinstance(code, types.CodeType):
        raise TypeError(f"Expected code object in {path}, got {type(code)!r}")
    return code


def iter_pyc_files(path: Path):
    # 统一支持单文件和目录两种输入模式。
    if path.is_file():
        if path.suffix == ".pyc":
            yield path
        return
    for item in sorted(path.rglob("*.pyc")):
        if item.is_file():
            yield item
