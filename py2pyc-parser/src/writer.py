"""本文件意图：

负责 `.pyc` 输出路径规则和实际写文件动作。

phase1 允许先借助标准库 `py_compile` 完成 `.pyc` 写出。
这样可以先保证产物正确，再在 phase2 中考虑自己掌控更多底层细节。
"""

from __future__ import annotations

from pathlib import Path
import py_compile


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "generated" / "pyc"


def build_output_path(source: Path, root: Path, output_dir: Path) -> Path:
    """为源码文件计算一个稳定的 `.pyc` 输出路径。"""
    # 单文件输入时，直接输出成 <文件名>.pyc。
    if root.is_file():
        return output_dir / f"{source.stem}.pyc"

    # 目录输入时，保留相对目录结构，方便反查来源文件。
    relative = source.relative_to(root)
    return output_dir / relative.with_suffix(".pyc")


def write_pyc_file(code_object, source_path: Path, output_path: Path) -> None:
    """把 `.py` 文件编译并写成固定路径的 `.pyc`。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # phase1 先使用 py_compile 产出可靠的 `.pyc` 文件格式。
    # 这样不会把产物写到默认的 __pycache__，而是保留在项目自己的 generated 目录里。
    #
    # 虽然这里没有直接把传入的 code object 写进文件，但 code object 仍然会被
    # compiler/inspector 用来做教学展示，所以编译观察链路依然是完整的。
    py_compile.compile(
        str(source_path),
        cfile=str(output_path),
        doraise=True,
    )
