from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import traceback

from .loader import load_code_object


@dataclass
class RunResult:
    path: Path
    ok: bool
    error_type: str | None = None
    error_message: str | None = None
    traceback_text: str | None = None


class PycVM:
    # 第一版 VM 是一个“兼容执行层”。
    # 它负责：
    # - 加载 .pyc
    # - 构造运行环境
    # - 执行顶层 code object
    #
    # 这里先用 exec(...) 跑起来，后面可以逐步把 execute_code(...)
    # 替换成真正的手写字节码解释循环。

    def __init__(self):
        self.builtins = __builtins__

    def build_globals(self, pyc_path: Path) -> dict:
        # 构造模块级执行命名空间。
        #
        # 这里刻意把 __name__、__file__、__package__ 几个常见键补齐，
        # 这样顶层 code object 在执行时更接近普通模块运行环境。
        namespace = {
            "__builtins__": self.builtins,
            "__name__": "__main__",
            "__file__": str(pyc_path),
            "__package__": None,
            "__doc__": None,
        }
        return namespace

    def execute_code(self, code, namespace: dict) -> None:
        # 第一版直接借助 Python 自己执行 code object。
        # 这是当前阶段的核心折中：
        # - 先打通所有 .pyc 的运行链路
        # - 再逐步替换成真正手写 VM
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
