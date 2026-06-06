"""本文件意图：

负责把 Python 源码解析成 AST，并提取适合教学展示的 AST 摘要。

phase1 不追求自己手写语法分析器，所以这里允许直接使用标准库 `ast`。
重点是把“源码长什么样”和“AST 大概长什么样”清楚地暴露出来。
"""

from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass(slots=True)
class AstSummary:
    """保存一份轻量的 AST 摘要信息。"""

    module_node_count: int
    top_level_statements: list[str]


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
    )
