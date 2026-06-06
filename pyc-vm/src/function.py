"""
本文件意图：
这个文件定义 phase2 里最小可用的“用户自定义函数对象”。

为什么需要它：
1. MAKE_FUNCTION 不能只把 code object 原样塞回去
2. 后面 CALL 遇到用户函数时，必须能进入新的 Frame 执行
3. 这一步是从“只会跑顶层模块”走向“真的会函数调用”的关键
"""

from __future__ import annotations

from dataclasses import dataclass
from types import CodeType


@dataclass
class UserFunction:
    """手写 VM 里的最小函数对象。"""

    vm: object
    code: CodeType
    globals_dict: dict
    name: str

    def __call__(self, *args):
        # 真正执行逻辑委托回 VM。
        # 这样函数对象只负责“保存函数定义时需要的上下文”。
        return self.vm.call_user_function(self, args)
