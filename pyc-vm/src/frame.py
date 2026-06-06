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


_EMPTY_CELL = object()


@dataclass
class Cell:
    """
    闭包里最小可用的 cell 对象。

    作用：
    1. 让内外层函数共享同一份变量槽位
    2. 支持 LOAD_DEREF / STORE_DEREF 这类闭包相关 opcode
    """

    value: object = _EMPTY_CELL

    def get(self, name: str) -> object:
        if self.value is _EMPTY_CELL:
            raise UnboundLocalError(name)
        return self.value

    def set(self, value: object) -> None:
        self.value = value


@dataclass
class Frame:
    """phase2 手写 VM 的最小执行帧。"""

    code: CodeType
    globals_dict: dict
    locals_dict: dict
    builtins_dict: object
    closure_cells: dict[str, Cell] = field(default_factory=dict)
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
        self.exception_entries = list(dis.Bytecode(self.code).exception_entries)

        # 建一个 offset -> index 的映射，后面 jump 指令可以直接跳到指定 offset。
        self.offset_to_index = {
            instruction.offset: index
            for index, instruction in enumerate(self.instructions)
        }

        # 闭包变量和 cell 变量统一放到这里管理。
        # freevars 来自外层函数，cellvars 由当前 frame 自己创建。
        self.cells: dict[str, Cell] = dict(self.closure_cells)
        self.current_exception: BaseException | None = None

    def current_instruction(self) -> dis.Instruction:
        return self.instructions[self.instruction_index]

    def jump_to_offset(self, target_offset: int) -> None:
        # jump 指令看到的是 offset，不是列表下标。
        self.instruction_index = self.offset_to_index[target_offset]

    def find_exception_entry(self, offset: int):
        # CPython 会按异常表决定跳到哪个 handler。
        # phase2 这里先做最小查找：找到覆盖当前 offset 的第一条即可。
        for entry in self.exception_entries:
            if entry.start <= offset < entry.end:
                return entry
        return None
