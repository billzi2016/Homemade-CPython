"""本文件意图：

负责把 Python 源码解析成 AST，并提取适合教学展示的 AST 摘要。

phase1 不追求自己手写语法分析器，所以这里允许直接使用标准库 `ast`。
重点是把“源码长什么样”和“AST 大概长什么样”清楚地暴露出来。
"""

from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass(slots=True)
class StructuredNode:
    """保存一条结构化后的语句节点。"""

    kind: str
    detail: str
    children: list["StructuredNode"]


@dataclass(slots=True)
class StructuredModule:
    """保存模块级结构化结果。"""

    statements: list[StructuredNode]


@dataclass(slots=True)
class AstSummary:
    """保存一份轻量的 AST 摘要信息。"""

    module_node_count: int
    top_level_statements: list[str]
    structured_module: StructuredModule


def parse_source_to_ast(source_text: str, filename: str) -> ast.AST:
    """把源码文本解析成 AST。"""
    return ast.parse(source_text, filename=filename, mode="exec")


def summarize_ast(tree: ast.AST) -> AstSummary:
    """从 AST 中抽出一份适合终端展示的摘要。"""
    # 统计节点总数，帮助快速感知这个样例的结构复杂度。
    node_count = sum(1 for _ in ast.walk(tree))

    # 只展示顶层语句类型，避免把整个 AST 打爆终端。
    top_level_statements: list[str] = []
    module_body = getattr(tree, "body", [])
    for node in module_body:
        top_level_statements.append(type(node).__name__)

    return AstSummary(
        module_node_count=node_count,
        top_level_statements=top_level_statements,
        structured_module=build_structured_module(tree),
    )


def build_structured_module(tree: ast.AST) -> StructuredModule:
    """把模块 AST 整理成更稳定的结构化结果。"""
    module_body = getattr(tree, "body", [])
    statements = [structure_statement(node) for node in module_body]
    return StructuredModule(statements=statements)


def structure_block(nodes: list[ast.stmt]) -> list[StructuredNode]:
    """结构化一个语句块。"""
    return [structure_statement(node) for node in nodes]


def structure_statement(node: ast.stmt) -> StructuredNode:
    """把单条语句转成稳定的结构节点。"""
    if isinstance(node, ast.FunctionDef):
        params = [argument.arg for argument in node.args.args]
        detail = f"{node.name}({', '.join(params)})"
        return StructuredNode(
            kind="FunctionDef",
            detail=detail,
            children=structure_block(node.body),
        )

    if isinstance(node, ast.ClassDef):
        bases = [expression_to_text(base) for base in node.bases]
        base_text = f"({', '.join(bases)})" if bases else ""
        return StructuredNode(
            kind="ClassDef",
            detail=f"{node.name}{base_text}",
            children=structure_block(node.body),
        )

    if isinstance(node, ast.Assign):
        targets = ", ".join(expression_to_text(target) for target in node.targets)
        value = expression_to_text(node.value)
        return StructuredNode(
            kind="Assign",
            detail=f"{targets} = {value}",
            children=[],
        )

    if isinstance(node, ast.AugAssign):
        target = expression_to_text(node.target)
        operator_text = operator_to_text(node.op)
        value = expression_to_text(node.value)
        return StructuredNode(
            kind="AugAssign",
            detail=f"{target} {operator_text}= {value}",
            children=[],
        )

    if isinstance(node, ast.Assert):
        return StructuredNode(
            kind="Assert",
            detail=expression_to_text(node.test),
            children=[],
        )

    if isinstance(node, ast.Return):
        value = expression_to_text(node.value) if node.value is not None else "None"
        return StructuredNode(
            kind="Return",
            detail=value,
            children=[],
        )

    if isinstance(node, ast.Expr):
        return StructuredNode(
            kind="Expr",
            detail=expression_to_text(node.value),
            children=[],
        )

    if isinstance(node, ast.If):
        children = structure_block(node.body)
        if node.orelse:
            children.append(
                StructuredNode(
                    kind="Else",
                    detail="else",
                    children=structure_block(node.orelse),
                )
            )
        return StructuredNode(
            kind="If",
            detail=expression_to_text(node.test),
            children=children,
        )

    if isinstance(node, ast.For):
        detail = f"{expression_to_text(node.target)} in {expression_to_text(node.iter)}"
        children = structure_block(node.body)
        if node.orelse:
            children.append(
                StructuredNode(
                    kind="ForElse",
                    detail="else",
                    children=structure_block(node.orelse),
                )
            )
        return StructuredNode(
            kind="For",
            detail=detail,
            children=children,
        )

    if isinstance(node, ast.While):
        children = structure_block(node.body)
        if node.orelse:
            children.append(
                StructuredNode(
                    kind="WhileElse",
                    detail="else",
                    children=structure_block(node.orelse),
                )
            )
        return StructuredNode(
            kind="While",
            detail=expression_to_text(node.test),
            children=children,
        )

    if isinstance(node, ast.Try):
        children = [
            StructuredNode(
                kind="TryBody",
                detail="try",
                children=structure_block(node.body),
            )
        ]
        for handler in node.handlers:
            if handler.type is None:
                header = "except"
            else:
                header = f"except {expression_to_text(handler.type)}"
            children.append(
                StructuredNode(
                    kind="ExceptHandler",
                    detail=header,
                    children=structure_block(handler.body),
                )
            )
        if node.finalbody:
            children.append(
                StructuredNode(
                    kind="Finally",
                    detail="finally",
                    children=structure_block(node.finalbody),
                )
            )
        if node.orelse:
            children.append(
                StructuredNode(
                    kind="TryElse",
                    detail="else",
                    children=structure_block(node.orelse),
                )
            )
        return StructuredNode(
            kind="Try",
            detail="try",
            children=children,
        )

    if isinstance(node, ast.Break):
        return StructuredNode(kind="Break", detail="break", children=[])

    if isinstance(node, ast.Continue):
        return StructuredNode(kind="Continue", detail="continue", children=[])

    if isinstance(node, ast.Pass):
        return StructuredNode(kind="Pass", detail="pass", children=[])

    # 剩余暂未单独处理的语句，先退回到 ast.unparse。
    # 这样 phase2 stage2 仍然能稳定展示结构，不会因为漏了某个语句类型直接报错。
    return StructuredNode(
        kind=type(node).__name__,
        detail=ast.unparse(node),
        children=[],
    )


def expression_to_text(node: ast.AST | None) -> str:
    """把表达式节点转成可读文本。"""
    if node is None:
        return "None"
    return ast.unparse(node)


def operator_to_text(node: ast.AST) -> str:
    """把增量赋值运算符转成文本。"""
    mapping = {
        ast.Add: "+",
        ast.Sub: "-",
        ast.Mult: "*",
        ast.Div: "/",
        ast.FloorDiv: "//",
        ast.Mod: "%",
        ast.Pow: "**",
        ast.BitAnd: "&",
        ast.BitOr: "|",
        ast.BitXor: "^",
        ast.LShift: "<<",
        ast.RShift: ">>",
    }
    return mapping.get(type(node), "?")
