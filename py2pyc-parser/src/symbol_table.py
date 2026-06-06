"""本文件意图：

负责把 code object 里的符号信息显式抽出来，形成教学友好的结构化结果。

phase2 stage4 的重点不是完整手写作用域分析器，而是先把这些关键信息从黑盒里拿出来：
- 常量表
- 名字表
- 局部变量
- 闭包变量
- 嵌套 code object 的层级关系
"""

from __future__ import annotations

from dataclasses import dataclass
from types import CodeType


@dataclass(slots=True)
class SymbolScopeInfo:
    """保存一个作用域层级里的符号信息。"""

    name: str
    kind: str
    argcount: int
    posonlyargcount: int
    kwonlyargcount: int
    varnames: list[str]
    names: list[str]
    cellvars: list[str]
    freevars: list[str]
    constants: list[str]
    children: list["SymbolScopeInfo"]


def summarize_symbol_scope(code_object: CodeType, kind: str = "module") -> SymbolScopeInfo:
    """从 code object 中抽出一份递归的符号信息。"""
    constants: list[str] = []
    children: list[SymbolScopeInfo] = []

    # co_consts 里既有普通常量，也可能有嵌套 code object。
    # 这里把两者拆开处理：普通常量保留摘要，子 code object 递归展开。
    for item in code_object.co_consts:
        if isinstance(item, CodeType):
            child_kind = "function"
            if item.co_name == "<lambda>":
                child_kind = "lambda"
            elif item.co_name == "<listcomp>":
                child_kind = "listcomp"
            elif item.co_name == "<setcomp>":
                child_kind = "setcomp"
            elif item.co_name == "<dictcomp>":
                child_kind = "dictcomp"
            elif item.co_name == "<genexpr>":
                child_kind = "genexpr"
            children.append(summarize_symbol_scope(item, kind=child_kind))
            constants.append(f"<code {item.co_name}>")
            continue
        constants.append(summarize_constant(item))

    return SymbolScopeInfo(
        name=code_object.co_name,
        kind=kind,
        argcount=code_object.co_argcount,
        posonlyargcount=code_object.co_posonlyargcount,
        kwonlyargcount=code_object.co_kwonlyargcount,
        varnames=list(code_object.co_varnames),
        names=list(code_object.co_names),
        cellvars=list(code_object.co_cellvars),
        freevars=list(code_object.co_freevars),
        constants=constants,
        children=children,
    )


def summarize_constant(value) -> str:
    """把常量值压缩成可读摘要。"""
    if isinstance(value, str):
        return repr(value)
    if value is Ellipsis:
        return "Ellipsis"
    if value is None:
        return "None"
    return repr(value)
