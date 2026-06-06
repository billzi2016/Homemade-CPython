"""本文件意图：

定义 phase2 stage5 使用的“实验性编译结果”结构。

这不是 CPython 的真实 code object，也不是最终 `.pyc` 文件格式。
它的定位是：
- 比 AST / IR 更接近“编译后的东西”
- 明确展示常量池、名字池、局部变量表、伪指令序列
- 为后续真正手写编译核心打地基
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class PseudoInstruction:
    """保存一条实验性伪指令。"""

    opcode: str
    argument: str = ""


@dataclass(slots=True)
class ExperimentalCompiledScope:
    """保存一个作用域的实验性编译结果。"""

    name: str
    kind: str
    constants: list[str]
    names: list[str]
    locals: list[str]
    instructions: list[PseudoInstruction]
    children: list["ExperimentalCompiledScope"]
    unsupported: list[str]

    @property
    def is_fully_supported(self) -> bool:
        """当前作用域是否完全落在已支持子集内。"""
        if self.unsupported:
            return False
        return all(child.is_fully_supported for child in self.children)
