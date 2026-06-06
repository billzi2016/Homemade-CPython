"""
本文件意图：
这个文件是 pyc-vm phase2 的真正手写执行内核。

它负责的事情：
1. 自己维护 Frame
2. 自己维护 value stack
3. 自己解释 opcode
4. 自己推进 instruction pointer
5. 自己完成函数调用和返回

注意：
这里仍然只实现“最小可运行集合”，不是完整 CPython。
目标是先把真正手写执行内核立起来，再逐步扩展 opcode 覆盖面。
"""

from __future__ import annotations

import builtins as builtins_module
import operator
from pathlib import Path
from types import CodeType

from .frame import Frame
from .function import UserFunction


class Phase2UnsupportedOpcodeError(NotImplementedError):
    """phase2 当前还没支持的 opcode。"""


class HandwrittenPycVM:
    """phase2 的手写执行内核。"""

    def __init__(self):
        # 内建对象表后面统一从这里取。
        self.builtins_dict = builtins_module.__dict__

        # BINARY_OP 在 3.13 里把很多二元运算压成一个 opcode。
        # 这里先只实现当前基础样例必须用到的那几种。
        self.binary_operators = {
            "+": operator.add,
            "-": operator.sub,
            "*": operator.mul,
            "%": operator.mod,
        }

    def build_globals(self, pyc_path: Path) -> dict:
        # 顶层模块运行环境。
        return {
            "__builtins__": self.builtins_dict,
            "__name__": "__main__",
            "__file__": str(pyc_path),
            "__package__": None,
            "__doc__": None,
        }

    def run_module(self, code: CodeType, pyc_path: Path) -> object:
        # 运行顶层模块 code object。
        namespace = self.build_globals(pyc_path)
        frame = Frame(
            code=code,
            globals_dict=namespace,
            locals_dict=namespace,
            builtins_dict=self.builtins_dict,
        )
        return self.run_frame(frame)

    def call_user_function(self, function: UserFunction, args: tuple[object, ...]) -> object:
        # 用户函数调用时，需要创建新的 locals。
        # 这里先按位置参数最小模型处理。
        local_names = function.code.co_varnames[:function.code.co_argcount]
        locals_dict = dict(zip(local_names, args, strict=False))
        frame = Frame(
            code=function.code,
            globals_dict=function.globals_dict,
            locals_dict=locals_dict,
            builtins_dict=self.builtins_dict,
        )
        return self.run_frame(frame)

    def run_frame(self, frame: Frame) -> object:
        # 这是 phase2 的主循环。
        # 每一轮只做一件事：取一条指令，执行它，然后决定下一条去哪。
        while frame.instruction_index < len(frame.instructions):
            instruction = frame.current_instruction()

            # 默认先假设“顺序执行下一条”。
            next_index = frame.instruction_index + 1

            handler = getattr(self, f"op_{instruction.opname}", None)
            if handler is None:
                raise Phase2UnsupportedOpcodeError(
                    f"Unsupported opcode in phase2: {instruction.opname}"
                )

            jump_target = handler(frame, instruction)

            # 如果 handler 返回了 jump 目标 offset，就跳转；
            # 否则按顺序执行下一条。
            if jump_target is not None:
                frame.jump_to_offset(jump_target)
            else:
                frame.instruction_index = next_index

            # RETURN_VALUE / RETURN_CONST 会把 return_value 写进去。
            if frame.return_value is not None or (
                instruction.opname == "RETURN_CONST" and frame.return_value is None
            ):
                return frame.return_value

        return frame.return_value

    def resolve_name(self, frame: Frame, name: str) -> object:
        # LOAD_NAME / LOAD_GLOBAL 需要按 Python 的查找顺序取值。
        if name in frame.locals_dict:
            return frame.locals_dict[name]
        if name in frame.globals_dict:
            return frame.globals_dict[name]
        if name in frame.builtins_dict:
            return frame.builtins_dict[name]
        raise NameError(name)

    def store_name(self, frame: Frame, name: str, value: object) -> None:
        # 顶层模块下，名字直接写 locals 即可。
        frame.locals_dict[name] = value

    def compare(self, symbol: str, left: object, right: object) -> bool:
        # 这里只先实现当前基础样例会用到的比较运算。
        operations = {
            "==": operator.eq,
            "<=": operator.le,
            "<": operator.lt,
            ">": operator.gt,
            ">=": operator.ge,
        }
        if symbol not in operations:
            raise Phase2UnsupportedOpcodeError(
                f"Unsupported COMPARE_OP in phase2: {symbol}"
            )
        return operations[symbol](left, right)

    def call_callable(self, callable_obj: object, args: list[object]) -> object:
        # 用户函数走我们自己的调用流程；
        # Python 内建函数和普通可调用对象，先直接调用。
        if isinstance(callable_obj, UserFunction):
            return self.call_user_function(callable_obj, tuple(args))
        return callable_obj(*args)

    # ===== 基础 opcode =====

    def op_RESUME(self, frame: Frame, instruction) -> None:
        # 3.13 里的 RESUME 可以先视为无操作。
        return None

    def op_LOAD_CONST(self, frame: Frame, instruction) -> None:
        frame.stack.push(instruction.argval)
        return None

    def op_RETURN_CONST(self, frame: Frame, instruction) -> None:
        frame.return_value = instruction.argval
        return None

    def op_RETURN_VALUE(self, frame: Frame, instruction) -> None:
        frame.return_value = frame.stack.pop()
        return None

    def op_POP_TOP(self, frame: Frame, instruction) -> None:
        frame.stack.pop()
        return None

    def op_PUSH_NULL(self, frame: Frame, instruction) -> None:
        # 3.13 调用协议里常见。
        # 当前阶段直接用一个专门哨兵占位，CALL 时再忽略它。
        frame.stack.push(_NULL_SENTINEL)
        return None

    def op_STORE_NAME(self, frame: Frame, instruction) -> None:
        value = frame.stack.pop()
        self.store_name(frame, instruction.argval, value)
        return None

    def op_LOAD_NAME(self, frame: Frame, instruction) -> None:
        frame.stack.push(self.resolve_name(frame, instruction.argval))
        return None

    def op_STORE_FAST(self, frame: Frame, instruction) -> None:
        frame.locals_dict[instruction.argval] = frame.stack.pop()
        return None

    def op_LOAD_FAST(self, frame: Frame, instruction) -> None:
        frame.stack.push(frame.locals_dict[instruction.argval])
        return None

    def op_LOAD_FAST_LOAD_FAST(self, frame: Frame, instruction) -> None:
        # Python 3.13 的组合指令，一次把两个局部变量压栈。
        first_name, second_name = instruction.argval
        frame.stack.push(frame.locals_dict[first_name])
        frame.stack.push(frame.locals_dict[second_name])
        return None

    def op_STORE_FAST_STORE_FAST(self, frame: Frame, instruction) -> None:
        # 栈顶先弹出的值对应元组里的第一个名字。
        # 这样才能匹配 b, a = b, a + b 这一类模式。
        first_name, second_name = instruction.argval
        first_value = frame.stack.pop()
        second_value = frame.stack.pop()
        frame.locals_dict[first_name] = first_value
        frame.locals_dict[second_name] = second_value
        return None

    def op_LOAD_GLOBAL(self, frame: Frame, instruction) -> None:
        # Python 3.13 里，某些 LOAD_GLOBAL 会带出 “+ NULL” 标记。
        # 这意味着它不仅要把全局名字压栈，还要把调用协议用到的 NULL 哨兵也放进去。
        #
        # 当前样例里，dis 输出类似：
        # LOAD_GLOBAL 1 (range + NULL)
        #
        # 这里先按当前样例实际需要的顺序处理成：
        # [callable, NULL]
        value = self.resolve_name(frame, instruction.argval)
        frame.stack.push(value)
        if "NULL" in instruction.argrepr:
            frame.stack.push(_NULL_SENTINEL)
        return None

    def op_MAKE_FUNCTION(self, frame: Frame, instruction) -> None:
        # 当前 phase2 先只支持最简单的函数定义：
        # 栈顶直接是 code object，没有默认参数、闭包等附加结构。
        code = frame.stack.pop()
        function = UserFunction(
            vm=self,
            code=code,
            globals_dict=frame.globals_dict,
            name=code.co_name,
        )
        frame.stack.push(function)
        return None

    def op_CALL(self, frame: Frame, instruction) -> None:
        # 调用时，phase2 当前按 Python 3.13 基础样例里的这套顺序处理：
        # [ ... , callable, NULL/hidden_arg, arg1, arg2, ... ]
        #
        # 也就是说：
        # 1. 先弹出参数
        # 2. 再弹出 callable 后面的那个槽位
        #    这个槽位可能是：
        #    - NULL 哨兵
        #    - 绑定方法里的 self
        #    - 生成器表达式创建时传进去的隐藏迭代器
        # 3. 最后再取真正的 callable
        #
        # 前面之所以报：
        # TypeError: 'object' object is not callable
        # 就是因为之前把 NULL 哨兵错当成 callable 取出来了。
        arg_count = instruction.arg
        args = frame.stack.pop_n(arg_count)
        receiver_or_null = frame.stack.pop()
        callable_obj = frame.stack.pop()

        # 如果这不是 NULL，就说明它也是调用参数的一部分。
        # 当前最重要的场景就是生成器表达式：
        # MAKE_FUNCTION
        # LOAD_NAME nums
        # GET_ITER
        # CALL 0
        #
        # 这里的 iterator 会落在 receiver_or_null 这个位置上，
        # 必须把它补回参数列表最前面。
        if receiver_or_null is not _NULL_SENTINEL:
            args = [receiver_or_null, *args]

        result = self.call_callable(callable_obj, args)
        frame.stack.push(result)
        return None

    def op_COMPARE_OP(self, frame: Frame, instruction) -> None:
        right = frame.stack.pop()
        left = frame.stack.pop()
        frame.stack.push(self.compare(instruction.argval, left, right))
        return None

    def op_POP_JUMP_IF_TRUE(self, frame: Frame, instruction):
        value = frame.stack.pop()
        if value:
            return instruction.argval
        return None

    def op_POP_JUMP_IF_FALSE(self, frame: Frame, instruction):
        value = frame.stack.pop()
        if not value:
            return instruction.argval
        return None

    def op_LOAD_ASSERTION_ERROR(self, frame: Frame, instruction) -> None:
        frame.stack.push(AssertionError)
        return None

    def op_RAISE_VARARGS(self, frame: Frame, instruction) -> None:
        # 当前样例里最常见的是 raise AssertionError。
        arg_count = instruction.arg or 0
        if arg_count == 1:
            exc = frame.stack.pop()
            if isinstance(exc, type) and issubclass(exc, BaseException):
                raise exc()
            raise exc
        raise Phase2UnsupportedOpcodeError(
            f"Unsupported RAISE_VARARGS count in phase2: {arg_count}"
        )

    def op_BINARY_OP(self, frame: Frame, instruction) -> None:
        right = frame.stack.pop()
        left = frame.stack.pop()
        symbol = instruction.argrepr
        if symbol not in self.binary_operators:
            raise Phase2UnsupportedOpcodeError(
                f"Unsupported BINARY_OP in phase2: {symbol}"
            )
        frame.stack.push(self.binary_operators[symbol](left, right))
        return None

    def op_BUILD_LIST(self, frame: Frame, instruction) -> None:
        count = instruction.arg or 0
        frame.stack.push(frame.stack.pop_n(count))
        return None

    def op_LIST_EXTEND(self, frame: Frame, instruction) -> None:
        # 当前样例里主要用于：
        # BUILD_LIST 0
        # LOAD_CONST (tuple)
        # LIST_EXTEND 1
        iterable = frame.stack.pop()
        target = frame.stack.peek()
        target.extend(iterable)
        return None

    def op_GET_ITER(self, frame: Frame, instruction) -> None:
        frame.stack.push(iter(frame.stack.pop()))
        return None

    def op_FOR_ITER(self, frame: Frame, instruction):
        iterator = frame.stack.peek()
        try:
            value = next(iterator)
            frame.stack.push(value)
            return None
        except StopIteration:
            # 当前这批 3.13 字节码里，FOR_ITER 结束后通常会继续执行：
            # END_FOR
            # POP_TOP
            #
            # 所以后续还需要保留这个迭代器，让 POP_TOP 去完成真正清理。
            # 如果这里提前 pop，后面就会变成空栈报错。
            return instruction.argval

    def op_JUMP_BACKWARD(self, frame: Frame, instruction):
        return instruction.argval

    def op_END_FOR(self, frame: Frame, instruction) -> None:
        # 当前 phase2 先把 END_FOR 当成空操作。
        # 迭代器的最终清理留给后面的 POP_TOP。
        return None


# 用一个专门对象作为 PUSH_NULL 的占位哨兵。
_NULL_SENTINEL = object()
