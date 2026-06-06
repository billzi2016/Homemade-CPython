"""本文件意图：

负责把编译过程里的中间信息整理成“人能看懂”的摘要文本。

phase1 的目标不是只生成 `.pyc`，还要让这条链路具备教学价值。
所以这里会把 AST 和 code object 的关键信息压缩成稳定、清楚的输出。

到了 phase2，这里还承担另一件事：
- 为每个样例产出一份接近 `dis` 风格的可读文本
- 让人既能看结构摘要，也能直接看 opcode 级别的反汇编结果
"""

from __future__ import annotations

import dis
import io
from dataclasses import dataclass
from pathlib import Path
from types import CodeType

from .bytecode_ir import ExperimentalCompiledScope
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
from .parser import AstSummary, StructuredNode
from .symbol_table import SymbolScopeInfo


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
    ir_module: ModuleIR
    symbol_scope: SymbolScopeInfo
    experimental_scope: ExperimentalCompiledScope
    code_summary: CodeSummary
    disassembly_text: str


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
    lines = [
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
        "structure:",
    ]
    lines.extend(format_structured_nodes(ast_summary.structured_module.statements, indent=1))
    lines.append("ir:")
    lines.extend(format_ir_nodes(report.ir_module.statements, indent=1))
    lines.append("symbols:")
    lines.extend(format_symbol_scope(report.symbol_scope, indent=1))
    lines.append("experimental_compile:")
    lines.extend(format_experimental_scope(report.experimental_scope, indent=1))
    return "\n".join(lines)


def format_text_report(report: PycBuildReport) -> str:
    """把单个报告格式化成写入 `.txt` 的完整文本。"""
    # 这里故意把两段内容分开：
    # 1. 结构化的人类可读摘要
    # 2. 接近 dis 的反汇编文本
    #
    # 这样既保留教学型总览，也方便直接对照 opcode。
    return "\n".join(
        [
            "========== HUMAN READABLE SUMMARY ==========",
            format_report(report),
            "",
            "========== DISASSEMBLY ==========",
            report.disassembly_text.rstrip(),
            "",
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


def format_structured_nodes(nodes: list[StructuredNode], indent: int) -> list[str]:
    """把结构化节点递归格式化成缩进文本。"""
    lines: list[str] = []
    prefix = "  " * indent
    for node in nodes:
        lines.append(f"{prefix}- {node.kind}: {node.detail}")
        if node.children:
            lines.extend(format_structured_nodes(node.children, indent=indent + 1))
    return lines


def build_disassembly_text(code_object: CodeType) -> str:
    """生成接近 `dis` 命令输出风格的反汇编文本。"""
    # 使用标准库 dis 生成 opcode 级别的文本。
    # 这里不自己重新实现反汇编排版，先复用 CPython 已验证的展示形式，
    # 让 txt 输出尽量接近用户希望看到的那种格式。
    buffer = io.StringIO()
    dis.dis(code_object, file=buffer)
    return buffer.getvalue()


def format_ir_nodes(nodes: list, indent: int) -> list[str]:
    """把 IR 节点递归格式化成稳定文本。"""
    lines: list[str] = []
    prefix = "  " * indent

    for node in nodes:
        if isinstance(node, FunctionIR):
            signature = ", ".join(node.params)
            lines.append(f"{prefix}- FunctionIR: {node.name}({signature})")
            lines.extend(format_ir_nodes(node.body, indent + 1))
            continue

        if isinstance(node, ClassIR):
            bases = f"({', '.join(node.bases)})" if node.bases else ""
            lines.append(f"{prefix}- ClassIR: {node.name}{bases}")
            lines.extend(format_ir_nodes(node.body, indent + 1))
            continue

        if isinstance(node, AssignIR):
            targets = ", ".join(node.targets)
            lines.append(f"{prefix}- AssignIR: {targets} = {node.value}")
            continue

        if isinstance(node, AugAssignIR):
            lines.append(f"{prefix}- AugAssignIR: {node.target} {node.operator}= {node.value}")
            continue

        if isinstance(node, AssertIR):
            lines.append(f"{prefix}- AssertIR: {node.test}")
            continue

        if isinstance(node, ReturnIR):
            lines.append(f"{prefix}- ReturnIR: {node.value}")
            continue

        if isinstance(node, ExprIR):
            lines.append(f"{prefix}- ExprIR: {node.value}")
            continue

        if isinstance(node, IfIR):
            lines.append(f"{prefix}- IfIR: {node.test}")
            lines.extend(format_ir_nodes(node.body, indent + 1))
            if node.orelse:
                lines.append(f"{prefix}  - ElseIR: else")
                lines.extend(format_ir_nodes(node.orelse, indent + 2))
            continue

        if isinstance(node, ForIR):
            lines.append(f"{prefix}- ForIR: {node.target} in {node.iterator}")
            lines.extend(format_ir_nodes(node.body, indent + 1))
            if node.orelse:
                lines.append(f"{prefix}  - ForElseIR: else")
                lines.extend(format_ir_nodes(node.orelse, indent + 2))
            continue

        if isinstance(node, WhileIR):
            lines.append(f"{prefix}- WhileIR: {node.test}")
            lines.extend(format_ir_nodes(node.body, indent + 1))
            if node.orelse:
                lines.append(f"{prefix}  - WhileElseIR: else")
                lines.extend(format_ir_nodes(node.orelse, indent + 2))
            continue

        if isinstance(node, TryIR):
            lines.append(f"{prefix}- TryIR: try")
            lines.append(f"{prefix}  - TryBodyIR: try")
            lines.extend(format_ir_nodes(node.body, indent + 2))
            for handler in node.handlers:
                if isinstance(handler, ExceptHandlerIR):
                    lines.append(f"{prefix}  - ExceptHandlerIR: {handler.header}")
                    lines.extend(format_ir_nodes(handler.body, indent + 2))
            if node.orelse:
                lines.append(f"{prefix}  - TryElseIR: else")
                lines.extend(format_ir_nodes(node.orelse, indent + 2))
            if node.finalbody:
                lines.append(f"{prefix}  - FinallyIR: finally")
                lines.extend(format_ir_nodes(node.finalbody, indent + 2))
            continue

        if isinstance(node, BreakIR):
            lines.append(f"{prefix}- BreakIR: break")
            continue

        if isinstance(node, ContinueIR):
            lines.append(f"{prefix}- ContinueIR: continue")
            continue

        if isinstance(node, PassIR):
            lines.append(f"{prefix}- PassIR: pass")
            continue

        if isinstance(node, RawIR):
            lines.append(f"{prefix}- RawIR[{node.kind}]: {node.detail}")
            continue

        lines.append(f"{prefix}- UnknownIR: {node}")

    return lines


def format_symbol_scope(scope: SymbolScopeInfo, indent: int) -> list[str]:
    """把符号信息递归格式化成稳定文本。"""
    lines: list[str] = []
    prefix = "  " * indent

    lines.append(f"{prefix}- scope: {scope.kind} {scope.name}")
    lines.append(
        (
            f"{prefix}  args: argcount={scope.argcount}, "
            f"posonly={scope.posonlyargcount}, kwonly={scope.kwonlyargcount}"
        )
    )
    lines.append(f"{prefix}  varnames: {scope.varnames}")
    lines.append(f"{prefix}  names: {scope.names}")
    lines.append(f"{prefix}  cellvars: {scope.cellvars}")
    lines.append(f"{prefix}  freevars: {scope.freevars}")
    lines.append(f"{prefix}  consts: {scope.constants}")

    for child in scope.children:
        lines.extend(format_symbol_scope(child, indent + 1))

    return lines


def format_experimental_scope(scope: ExperimentalCompiledScope, indent: int) -> list[str]:
    """把实验性编译结果格式化成稳定文本。"""
    lines: list[str] = []
    prefix = "  " * indent

    lines.append(f"{prefix}- scope: {scope.kind} {scope.name}")
    lines.append(f"{prefix}  fully_supported: {scope.is_fully_supported}")
    lines.append(f"{prefix}  const_pool: {scope.constants}")
    lines.append(f"{prefix}  name_pool: {scope.names}")
    lines.append(f"{prefix}  local_pool: {scope.locals}")
    lines.append(f"{prefix}  instructions:")
    if scope.instructions:
        for index, instruction in enumerate(scope.instructions):
            argument = f" {instruction.argument}" if instruction.argument else ""
            lines.append(f"{prefix}    [{index:02d}] {instruction.opcode}{argument}")
    else:
        lines.append(f"{prefix}    (empty)")

    if scope.unsupported:
        lines.append(f"{prefix}  unsupported:")
        for item in scope.unsupported:
            lines.append(f"{prefix}    - {item}")
    else:
        lines.append(f"{prefix}  unsupported: []")

    for child in scope.children:
        lines.extend(format_experimental_scope(child, indent + 1))

    return lines
