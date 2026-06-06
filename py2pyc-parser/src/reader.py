"""本文件意图：

负责读取 `.py` 输入源，并统一处理“单文件输入”和“目录输入”两种情况。

这个文件只关心输入收集，不关心 AST、code object 或 `.pyc` 写出。
这样做的好处是：
- 文件职责单一
- 后续如果要支持更多输入来源，改动范围更小
"""

from __future__ import annotations

from pathlib import Path


def iter_python_files(path: Path):
    """遍历输入路径下的所有 `.py` 文件。"""
    # 如果输入本身就是一个文件，就只接受 `.py`。
    if path.is_file():
        if path.suffix == ".py":
            yield path
        return

    # 如果输入是目录，就递归扫描。
    # 统一排序可以让输出顺序稳定，便于教学和回归。
    for item in sorted(path.rglob("*.py")):
        if item.is_file():
            yield item


def collect_python_files(path: Path) -> list[Path]:
    """收集并返回稳定排序后的 `.py` 文件列表。"""
    return list(iter_python_files(path))


def read_source_text(path: Path) -> str:
    """读取源码文本。"""
    # phase1 先固定按 UTF-8 读取，足够覆盖当前项目的测试样例。
    return path.read_text(encoding="utf-8")
