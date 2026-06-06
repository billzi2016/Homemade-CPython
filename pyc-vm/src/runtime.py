"""
本文件意图：
这个文件统一放 pyc-vm 对外暴露的运行时接口。

为什么不把所有逻辑都堆在这里：
1. phase1 和 phase2 是两套不同目标的执行器
2. phase1 是兼容运行层，phase2 是手写执行内核
3. 统一从 runtime 暴露入口，CLI 层会更干净
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import traceback

from .loader import load_code_object
from .vm import HandwrittenPycVM


@dataclass
class RunResult:
    path: Path
    ok: bool
    error_type: str | None = None
    error_message: str | None = None
    traceback_text: str | None = None


class Phase1PycVM:
    """
    本类意图：
    保留 phase1 的兼容运行层，方便和 phase2 手写内核做对照。
    """

    def __init__(self):
        self.builtins = __builtins__

    def build_globals(self, pyc_path: Path) -> dict:
        return {
            "__builtins__": self.builtins,
            "__name__": "__main__",
            "__file__": str(pyc_path),
            "__package__": None,
            "__doc__": None,
        }

    def execute_code(self, code, namespace: dict) -> None:
        # phase1 仍然直接借助 Python 自己执行 code object。
        exec(code, namespace, namespace)

    def run_file(self, pyc_path: Path) -> RunResult:
        try:
            code = load_code_object(pyc_path)
            namespace = self.build_globals(pyc_path)
            self.execute_code(code, namespace)
            return RunResult(path=pyc_path, ok=True)
        except Exception as exc:  # noqa: BLE001
            return RunResult(
                path=pyc_path,
                ok=False,
                error_type=type(exc).__name__,
                error_message=str(exc),
                traceback_text=traceback.format_exc(),
            )


class Phase2PycVM:
    """
    本类意图：
    对外包装 phase2 手写 VM，让 CLI 层仍然拿统一的 RunResult。
    """

    def __init__(self):
        self.vm = HandwrittenPycVM()

    def run_file(self, pyc_path: Path) -> RunResult:
        try:
            code = load_code_object(pyc_path)
            self.vm.run_module(code, pyc_path)
            return RunResult(path=pyc_path, ok=True)
        except Exception as exc:  # noqa: BLE001
            return RunResult(
                path=pyc_path,
                ok=False,
                error_type=type(exc).__name__,
                error_message=str(exc),
                traceback_text=traceback.format_exc(),
            )


# 为了不把原有外部调用全部打断，先让 PycVM 默认指向 phase1。
PycVM = Phase1PycVM
