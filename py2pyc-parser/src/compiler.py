"""本文件意图：

负责把 `.py` 批量推进到 `.pyc`：
1. 读取源码
2. 解析 AST
3. 生成 code object
4. 写出 `.pyc`
5. 返回一批结构化报告

phase1 允许借助标准库完成核心编译动作。
这样可以先把链路搭稳，再在 phase2 里逐步把关键环节手写化。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import ast
from types import CodeType

from .bytecode_ir import ExperimentalCompiledScope
from .experimental_compiler import compile_experimental_module
from .ir import ModuleIR
from .inspector import (
    CodeSummary,
    PycBuildReport,
    build_disassembly_text,
    format_text_report,
    summarize_code_object,
)
from .lowering import lower_module
from .parser import summarize_ast, parse_source_to_ast
from .reader import collect_python_files, read_source_text
from .symbol_table import SymbolScopeInfo, summarize_symbol_scope
from .writer import (
    DEFAULT_TEXT_OUTPUT_DIR,
    build_output_path,
    build_text_output_path,
    write_pyc_file,
    write_text_report,
)


@dataclass(slots=True)
class CompilationUnit:
    """保存单个源码文件在编译过程中的中间结果。"""

    source_path: Path
    source_text: str
    tree: ast.AST
    code_object: CodeType
    ast_summary: object
    ir_module: ModuleIR
    symbol_scope: SymbolScopeInfo
    experimental_scope: ExperimentalCompiledScope


def compile_source_to_code(source_path: Path, source_text: str, optimize: int) -> CodeType:
    """使用标准库 `compile` 生成 code object。"""
    # 这里显式使用 exec 模式，因为我们的测试样例是普通模块文件。
    return compile(
        source_text,
        filename=str(source_path),
        mode="exec",
        optimize=optimize,
    )


def build_compilation_unit(source_path: Path, optimize: int) -> CompilationUnit:
    """为单个 `.py` 文件构造一份完整的编译中间结果。"""
    source_text = read_source_text(source_path)
    tree = parse_source_to_ast(source_text, filename=str(source_path))
    ast_summary = summarize_ast(tree)
    ir_module = lower_module(tree)
    code_object = compile_source_to_code(source_path, source_text, optimize=optimize)
    symbol_scope = summarize_symbol_scope(code_object, kind="module")
    experimental_scope = compile_experimental_module(tree)
    return CompilationUnit(
        source_path=source_path,
        source_text=source_text,
        tree=tree,
        code_object=code_object,
        ast_summary=ast_summary,
        ir_module=ir_module,
        symbol_scope=symbol_scope,
        experimental_scope=experimental_scope,
    )


def build_report(
    unit: CompilationUnit,
    input_path: Path,
    output_dir: Path,
    text_output_dir: Path,
) -> PycBuildReport:
    """把单个编译单元整理成最终输出报告。"""
    output_path = build_output_path(
        source=unit.source_path,
        root=input_path,
        output_dir=output_dir,
    )
    write_pyc_file(
        code_object=unit.code_object,
        source_path=unit.source_path,
        output_path=output_path,
    )
    code_summary: CodeSummary = summarize_code_object(unit.code_object)
    return PycBuildReport(
        source_path=unit.source_path,
        output_path=output_path,
        ast_summary=unit.ast_summary,
        ir_module=unit.ir_module,
        symbol_scope=unit.symbol_scope,
        experimental_scope=unit.experimental_scope,
        code_summary=code_summary,
        disassembly_text=build_disassembly_text(unit.code_object),
    )


def compile_batch(
    input_path: Path,
    output_dir: Path,
    optimize: int,
    text_output_dir: Path = DEFAULT_TEXT_OUTPUT_DIR,
) -> list[PycBuildReport]:
    """批量把输入路径下的 `.py` 文件编译成 `.pyc` 并写出人类可读的 `.txt`。"""
    sources = collect_python_files(input_path)
    if not sources:
        raise ValueError(f"No .py files found under: {input_path}")

    reports: list[PycBuildReport] = []
    for source_path in sources:
        # 当前阶段每个文件独立编译，出问题时更容易定位是哪一个样例失败了。
        unit = build_compilation_unit(source_path, optimize=optimize)
        report = build_report(
            unit,
            input_path=input_path,
            output_dir=output_dir,
            text_output_dir=text_output_dir,
        )
        text_output_path = build_text_output_path(
            source=unit.source_path,
            root=input_path,
            output_dir=text_output_dir,
        )
        write_text_report(text_output_path, format_text_report(report))
        reports.append(report)
    return reports
