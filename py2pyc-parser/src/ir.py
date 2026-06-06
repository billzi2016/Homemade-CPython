"""本文件意图：

定义 py2pyc-parser phase2 stage3 需要的最小 IR。

这里的目标不是一下子把 IR 设计得特别大，而是先明确：
- IR 是项目自己的内部表示
- 它不等于原始 `ast.AST`
- 它比 stage2 的结构化展示更稳定，也更适合后续编译阶段继续消费
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class IRNode:
    """所有 IR 节点的共同基类。"""


@dataclass(slots=True)
class ModuleIR(IRNode):
    """模块级 IR。"""

    statements: list[IRNode]


@dataclass(slots=True)
class FunctionIR(IRNode):
    """函数定义 IR。"""

    name: str
    params: list[str]
    body: list[IRNode]


@dataclass(slots=True)
class ClassIR(IRNode):
    """类定义 IR。"""

    name: str
    bases: list[str]
    body: list[IRNode]


@dataclass(slots=True)
class AssignIR(IRNode):
    """普通赋值 IR。"""

    targets: list[str]
    value: str


@dataclass(slots=True)
class AugAssignIR(IRNode):
    """增量赋值 IR。"""

    target: str
    operator: str
    value: str


@dataclass(slots=True)
class AssertIR(IRNode):
    """断言 IR。"""

    test: str


@dataclass(slots=True)
class ReturnIR(IRNode):
    """返回语句 IR。"""

    value: str


@dataclass(slots=True)
class ExprIR(IRNode):
    """表达式语句 IR。"""

    value: str


@dataclass(slots=True)
class IfIR(IRNode):
    """条件分支 IR。"""

    test: str
    body: list[IRNode]
    orelse: list[IRNode]


@dataclass(slots=True)
class ForIR(IRNode):
    """for 循环 IR。"""

    target: str
    iterator: str
    body: list[IRNode]
    orelse: list[IRNode]


@dataclass(slots=True)
class WhileIR(IRNode):
    """while 循环 IR。"""

    test: str
    body: list[IRNode]
    orelse: list[IRNode]


@dataclass(slots=True)
class TryIR(IRNode):
    """try 语句 IR。"""

    body: list[IRNode]
    handlers: list["ExceptHandlerIR"]
    orelse: list[IRNode]
    finalbody: list[IRNode]


@dataclass(slots=True)
class ExceptHandlerIR(IRNode):
    """except 分支 IR。"""

    header: str
    body: list[IRNode]


@dataclass(slots=True)
class BreakIR(IRNode):
    """break IR。"""


@dataclass(slots=True)
class ContinueIR(IRNode):
    """continue IR。"""


@dataclass(slots=True)
class PassIR(IRNode):
    """pass IR。"""


@dataclass(slots=True)
class RawIR(IRNode):
    """临时兜底 IR。

    对于 stage3 暂时没专门拆开的语句类型，先保留一份文本形式，
    这样不会因为覆盖面还不够就阻塞整个阶段。
    """

    kind: str
    detail: str
