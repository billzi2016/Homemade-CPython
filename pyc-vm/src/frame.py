"""
本文件意图：
这个文件定义 pyc-vm phase2 的执行帧 Frame。

为什么 phase2 必须有 Frame：
1. 每个 code object 都需要自己的 locals、stack、instruction pointer
2. 函数调用时，会进入新的执行上下文
3. 如果没有 Frame，就没法真正手写调用与返回
"""

from __future__ import annotations

from dataclasses import dataclass, field
import dis
from types import CodeType

from .stack import ValueStack


@dataclass
class Frame:
    """phase2 手写 VM 的最小执行帧。"""

    code: CodeType
    globals_dict: dict
    locals_dict: dict
    builtins_dict: object
    instructions: list[dis.Instruction] = field(init=False)
    instruction_index: int = 0
    stack: ValueStack = field(default_factory=ValueStack)
    return_value: object | None = None
    yielded_value: object | None = None
    did_yield: bool = False

    def __post_init__(self) -> None:
        # 这里直接借标准库 dis 把 code object 转成结构化指令列表。
        # 注意：这一步只是“解码指令”，真正怎么执行仍然完全由我们手写。
        self.instructions = list(dis.get_instructions(self.code))

        # 建一个 offset -> index 的映射，后面 jump 指令可以直接跳到指定 offset。
        self.offset_to_index = {
            instruction.offset: index
            for index, instruction in enumerate(self.instructions)
        }

    def current_instruction(self) -> dis.Instruction:
        return self.instructions[self.instruction_index]

    def jump_to_offset(self, target_offset: int) -> None:
        # jump 指令看到的是 offset，不是列表下标。
        self.instruction_index = self.offset_to_index[target_offset]
