"""本文件意图：

负责把编译过程里的中间信息整理成“人能看懂”的摘要文本。

phase1 的目标不是只生成 `.pyc`，还要让这条链路具备教学价值。
所以这里会把 AST 和 code object 的关键信息压缩成稳定、清楚的输出。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import CodeType

from .parser import AstSummary


@dataclass(slots=True)
class CodeSummary:
    """保存 code object 的摘要。"""

    code_name: str
    argcount: int
    posonlyargcount: int
    kwonlyargcount: int
    nlocals: int
    stacksize: int
    flags: int
    const_count: int
    names_count: int


@dataclass(slots=True)
class PycBuildReport:
    """保存单个 `.py -> .pyc` 结果的展示信息。"""

    source_path: Path
    output_path: Path
    ast_summary: AstSummary
    code_summary: CodeSummary


def summarize_code_object(code_object: CodeType) -> CodeSummary:
    """抽取 code object 的核心元信息。"""
    return CodeSummary(
        code_name=code_object.co_name,
        argcount=code_object.co_argcount,
        posonlyargcount=code_object.co_posonlyargcount,
        kwonlyargcount=code_object.co_kwonlyargcount,
        nlocals=code_object.co_nlocals,
        stacksize=code_object.co_stacksize,
        flags=code_object.co_flags,
        const_count=len(code_object.co_consts),
        names_count=len(code_object.co_names),
    )


def format_report(report: PycBuildReport) -> str:
    """把单个报告格式化成终端输出。"""
    ast_summary = report.ast_summary
    code_summary = report.code_summary

    top_level = ", ".join(ast_summary.top_level_statements) or "(empty)"
    return "\n".join(
        [
            f"source: {report.source_path}",
            f"output: {report.output_path}",
            (
                "ast: "
                f"nodes={ast_summary.module_node_count}, "
                f"top_level=[{top_level}]"
            ),
            (
                "code: "
                f"name={code_summary.code_name}, "
                f"argcount={code_summary.argcount}, "
                f"posonly={code_summary.posonlyargcount}, "
                f"kwonly={code_summary.kwonlyargcount}, "
                f"nlocals={code_summary.nlocals}, "
                f"stacksize={code_summary.stacksize}, "
                f"flags={code_summary.flags}, "
                f"consts={code_summary.const_count}, "
                f"names={code_summary.names_count}"
            ),
        ]
    )


def format_batch_report(reports: list[PycBuildReport]) -> str:
    """把整批报告格式化成一段稳定输出。"""
    lines: list[str] = []
    lines.append(f"compiled_count: {len(reports)}")

    # 每个样例之间空一行，阅读起来更清楚。
    for index, report in enumerate(reports, start=1):
        lines.append("")
        lines.append(f"[{index}]")
        lines.append(format_report(report))

    return "\n".join(lines)
