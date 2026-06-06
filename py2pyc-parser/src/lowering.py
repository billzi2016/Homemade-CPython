"""本文件意图：

负责把 AST 降到项目自己的最小 IR。

这是 phase2 stage3 的核心：
- 不再只停留在 AST 展示
- 开始拥有一层能被后续编译阶段消费的内部表示
"""

from __future__ import annotations

import ast

from .ir import (
    AssertIR,
    AssignIR,
    AugAssignIR,
    BreakIR,
    ClassIR,
    ContinueIR,
    ExceptHandlerIR,
    ExprIR,
    ForIR,
    FunctionIR,
    IfIR,
    ModuleIR,
    PassIR,
    RawIR,
    ReturnIR,
    TryIR,
    WhileIR,
)
from .parser import expression_to_text, operator_to_text


def lower_module(tree: ast.AST) -> ModuleIR:
    """把模块 AST 降成 ModuleIR。"""
    module_body = getattr(tree, "body", [])
    return ModuleIR(statements=[lower_statement(node) for node in module_body])


def lower_block(nodes: list[ast.stmt]) -> list:
    """把一个语句块降成 IR 列表。"""
    return [lower_statement(node) for node in nodes]


def lower_statement(node: ast.stmt):
    """把单条语句 AST 降成对应的 IR。"""
    if isinstance(node, ast.FunctionDef):
        params = [argument.arg for argument in node.args.args]
        return FunctionIR(
            name=node.name,
            params=params,
            body=lower_block(node.body),
        )

    if isinstance(node, ast.ClassDef):
        bases = [expression_to_text(base) for base in node.bases]
        return ClassIR(
            name=node.name,
            bases=bases,
            body=lower_block(node.body),
        )

    if isinstance(node, ast.Assign):
        return AssignIR(
            targets=[expression_to_text(target) for target in node.targets],
            value=expression_to_text(node.value),
        )

    if isinstance(node, ast.AugAssign):
        return AugAssignIR(
            target=expression_to_text(node.target),
            operator=operator_to_text(node.op),
            value=expression_to_text(node.value),
        )

    if isinstance(node, ast.Assert):
        return AssertIR(test=expression_to_text(node.test))

    if isinstance(node, ast.Return):
        value = expression_to_text(node.value) if node.value is not None else "None"
        return ReturnIR(value=value)

    if isinstance(node, ast.Expr):
        return ExprIR(value=expression_to_text(node.value))

    if isinstance(node, ast.If):
        return IfIR(
            test=expression_to_text(node.test),
            body=lower_block(node.body),
            orelse=lower_block(node.orelse),
        )

    if isinstance(node, ast.For):
        return ForIR(
            target=expression_to_text(node.target),
            iterator=expression_to_text(node.iter),
            body=lower_block(node.body),
            orelse=lower_block(node.orelse),
        )

    if isinstance(node, ast.While):
        return WhileIR(
            test=expression_to_text(node.test),
            body=lower_block(node.body),
            orelse=lower_block(node.orelse),
        )

    if isinstance(node, ast.Try):
        handlers: list[ExceptHandlerIR] = []
        for handler in node.handlers:
            if handler.type is None:
                header = "except"
            else:
                header = f"except {expression_to_text(handler.type)}"
            handlers.append(
                ExceptHandlerIR(
                    header=header,
                    body=lower_block(handler.body),
                )
            )
        return TryIR(
            body=lower_block(node.body),
            handlers=handlers,
            orelse=lower_block(node.orelse),
            finalbody=lower_block(node.finalbody),
        )

    if isinstance(node, ast.Break):
        return BreakIR()

    if isinstance(node, ast.Continue):
        return ContinueIR()

    if isinstance(node, ast.Pass):
        return PassIR()

    return RawIR(kind=type(node).__name__, detail=ast.unparse(node))
