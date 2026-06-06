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
import inspect
import operator
from pathlib import Path
from types import CodeType

from .frame import Cell
from .frame import Frame
from .frame import _EMPTY_CELL
from .function import UserFunction
from .function import UserGenerator
from .function import GeneratorYield
from .function import _NO_SEND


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
            "*=": operator.imul,
            "%": operator.mod,
            "//": operator.floordiv,
            "/": operator.truediv,
            "+=": operator.iadd,
            "-=": operator.isub,
        }

        # 推导式里临时清空局部变量时，需要一个“之前没有这个名字”的占位值。
        self.missing_local = _MISSING_LOCAL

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

    def is_generator_code(self, code: CodeType) -> bool:
        # 先按 CPython 的 code flag 判断是否是生成器 code object。
        return bool(code.co_flags & inspect.CO_GENERATOR)

    def build_generator_start_index(self, frame: Frame) -> int:
        # 生成器 code object 开头常见形态是：
        # RETURN_GENERATOR
        # POP_TOP
        # RESUME 0
        #
        # 这里创建生成器对象时，不直接从 offset 0 开始执行，
        # 而是跳到真正第一次恢复的位置。
        for index, instruction in enumerate(frame.instructions):
            if instruction.opname == "RESUME" and instruction.arg == 0:
                return index
        return 0

    def call_user_function(self, function: UserFunction, args: tuple[object, ...]) -> object:
        # 纯位置参数调用统一走更完整的绑定逻辑。
        return self.call_user_function_with_keywords(function, args, {})

    def call_user_function_with_keywords(
        self,
        function: UserFunction,
        args: tuple[object, ...],
        kwargs: dict[str, object],
    ) -> object:
        # 这里开始支持：
        # 1. 普通位置参数
        # 2. 默认参数
        # 3. *args
        # 4. **kwargs
        argcount = function.code.co_argcount
        local_names = function.code.co_varnames
        positional_names = list(local_names[:argcount])
        defaults = tuple(function.defaults)
        required_count = argcount - len(defaults)
        locals_dict: dict[str, object] = {}

        positional_args = list(args)
        for index, name in enumerate(positional_names):
            if index < len(positional_args):
                locals_dict[name] = positional_args[index]
            elif name in kwargs:
                locals_dict[name] = kwargs.pop(name)
            elif index >= required_count:
                default_index = index - required_count
                locals_dict[name] = defaults[default_index]
            else:
                raise TypeError(f"Missing required positional argument: {name}")

        extra_positional = positional_args[argcount:]
        varname_index = argcount

        if function.code.co_flags & inspect.CO_VARARGS:
            locals_dict[local_names[varname_index]] = tuple(extra_positional)
            varname_index += 1
        elif extra_positional:
            raise TypeError("Too many positional arguments")

        if function.code.co_flags & inspect.CO_VARKEYWORDS:
            locals_dict[local_names[varname_index]] = dict(kwargs)
        elif kwargs:
            unknown = next(iter(kwargs))
            raise TypeError(f"Unexpected keyword argument: {unknown}")

        frame = Frame(
            code=function.code,
            globals_dict=function.globals_dict,
            locals_dict=locals_dict,
            builtins_dict=self.builtins_dict,
            closure_cells=function.closure,
        )

        # 如果这是生成器函数，调用本身不立即跑完函数体，
        # 而是返回一个生成器对象，等 next() 时再继续执行。
        if self.is_generator_code(function.code):
            frame.instruction_index = self.build_generator_start_index(frame)
            return UserGenerator(vm=self, frame=frame)

        return self.run_frame(frame)

    def run_generator_frame(self, frame: Frame, send_value: object) -> object:
        # 生成器恢复时，如果是 next()，恢复值就是 None。
        # 这会给 RESUME 后的 POP_TOP 提供一个可弹出的值。
        if send_value is not _NO_SEND:
            frame.stack.push(send_value)

        result = self.run_frame(frame, allow_yield=True)
        if isinstance(result, GeneratorYield):
            return result
        return result

    def run_frame(self, frame: Frame, allow_yield: bool = False) -> object:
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

            try:
                jump_target = handler(frame, instruction)
            except BaseException as exc:
                entry = frame.find_exception_entry(instruction.offset)
                if entry is None:
                    raise

                # phase2 先实现最小异常分派：
                # 1. 把栈裁到异常表要求的深度
                # 2. 记录当前异常对象
                # 3. 直接跳到 handler 入口
                frame.stack._items = frame.stack._items[:entry.depth]
                frame.current_exception = exc
                frame.jump_to_offset(entry.target)
                continue

            # 如果 handler 返回了 jump 目标 offset，就跳转；
            # 否则按顺序执行下一条。
            if jump_target is not None:
                frame.jump_to_offset(jump_target)
            else:
                frame.instruction_index = next_index

            # 生成器遇到 YIELD_VALUE 时，要把值先交还给调用方，
            # 不能继续一口气跑完整个 frame。
            if frame.did_yield:
                value = frame.yielded_value
                frame.did_yield = False
                frame.yielded_value = None
                if allow_yield:
                    return GeneratorYield(value)
                raise Phase2UnsupportedOpcodeError(
                    "YIELD_VALUE appeared in a non-generator execution path"
                )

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

    def load_fast_value(self, frame: Frame, name: str) -> object:
        # 如果这个名字已经是 cell 变量，就优先取 cell 中的值。
        if name in frame.cells:
            # 递归内层函数构造 closure 时，像 dfs 这种 cell 可能还没真正赋值。
            # 这时先把 cell 对象本身交出去，后面的 SET_FUNCTION_ATTRIBUTE(closure)
            # 会重新按名字把共享 cell 绑定回去。
            if frame.cells[name].value is _EMPTY_CELL:
                return frame.cells[name]
            return frame.cells[name].get(name)
        if name not in frame.locals_dict:
            raise UnboundLocalError(name)
        return frame.locals_dict[name]

    def store_fast_value(self, frame: Frame, name: str, value: object) -> None:
        # 推导式结束恢复现场时，可能会把“原本不存在”的占位值写回来。
        # 这时不应该真的存一个对象，而是应该删除这个名字。
        if value is self.missing_local:
            frame.locals_dict.pop(name, None)
            if name in frame.cells:
                frame.cells[name].value = _EMPTY_CELL
            return

        if name in frame.cells:
            frame.cells[name].set(value)
        frame.locals_dict[name] = value

    def compare(self, symbol: str, left: object, right: object) -> bool:
        # 这里只先实现当前基础样例会用到的比较运算。
        operations = {
            "==": operator.eq,
            "!=": operator.ne,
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

    def build_class(self, function: UserFunction, name: str, bases: tuple[object, ...]) -> object:
        # 这里实现最小 class 构造流程：
        # 1. 跑 class body，对应一个独立的 locals 命名空间
        # 2. 用 type(name, bases, namespace) 构造类对象
        class_namespace: dict[str, object] = {}
        frame = Frame(
            code=function.code,
            globals_dict=function.globals_dict,
            locals_dict=class_namespace,
            builtins_dict=self.builtins_dict,
        )
        self.run_frame(frame)
        return type(name, bases, class_namespace)

    def call_callable(self, callable_obj: object, args: list[object]) -> object:
        # 用户函数走我们自己的调用流程；
        # Python 内建函数和普通可调用对象，先直接调用。
        if callable_obj is _BUILD_CLASS_SENTINEL:
            body_function = args[0]
            class_name = args[1]
            bases = tuple(args[2:])
            return self.build_class(body_function, class_name, bases)
        if isinstance(callable_obj, UserFunction):
            return self.call_user_function(callable_obj, tuple(args))
        return callable_obj(*args)

    def call_callable_with_keywords(
        self,
        callable_obj: object,
        args: list[object],
        kwargs: dict[str, object],
    ) -> object:
        if isinstance(callable_obj, UserFunction):
            return self.call_user_function_with_keywords(
                callable_obj,
                tuple(args),
                dict(kwargs),
            )
        return callable_obj(*args, **kwargs)

    # ===== 基础 opcode =====

    def op_RESUME(self, frame: Frame, instruction) -> None:
        # 3.13 里的 RESUME 可以先视为无操作。
        return None

    def op_NOP(self, frame: Frame, instruction) -> None:
        # NOP 就是什么都不做。
        return None

    def op_LOAD_BUILD_CLASS(self, frame: Frame, instruction) -> None:
        # phase2 先不直接把 CPython 内建 __build_class__ 放进栈，
        # 而是压入我们自己的 class builder 哨兵。
        frame.stack.push(_BUILD_CLASS_SENTINEL)
        return None

    def op_RETURN_GENERATOR(self, frame: Frame, instruction) -> None:
        # 生成器对象创建阶段已经在 call_user_function 里处理掉了，
        # 所以真正恢复执行时，这条指令应当被跳过。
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

    def op_PUSH_EXC_INFO(self, frame: Frame, instruction) -> None:
        # 当前 phase2 先把“当前正在处理的异常对象”压栈。
        frame.stack.push(frame.current_exception)
        return None

    def op_POP_JUMP_IF_NOT_NONE(self, frame: Frame, instruction):
        value = frame.stack.pop()
        if value is not None:
            return instruction.argval
        return None

    def op_POP_JUMP_IF_NONE(self, frame: Frame, instruction):
        value = frame.stack.pop()
        if value is None:
            return instruction.argval
        return None

    def op_COPY(self, frame: Frame, instruction) -> None:
        # COPY n：复制“距离栈顶第 n 个”的值到栈顶。
        # 这里的 n 是从 1 开始数。
        frame.stack.push(frame.stack.snapshot()[-instruction.arg])
        return None

    def op_SWAP(self, frame: Frame, instruction) -> None:
        # SWAP n：把栈顶元素和“距离栈顶第 n 个”的元素交换。
        items = frame.stack._items
        top_index = len(items) - 1
        other_index = len(items) - instruction.arg
        items[top_index], items[other_index] = items[other_index], items[top_index]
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

    def op_STORE_ATTR(self, frame: Frame, instruction) -> None:
        # 当前 phase2 按常见栈顺序处理：
        # [..., value, object]
        obj = frame.stack.pop()
        value = frame.stack.pop()
        setattr(obj, instruction.argval, value)
        return None

    def op_LOAD_NAME(self, frame: Frame, instruction) -> None:
        frame.stack.push(self.resolve_name(frame, instruction.argval))
        return None

    def op_STORE_FAST(self, frame: Frame, instruction) -> None:
        self.store_fast_value(frame, instruction.argval, frame.stack.pop())
        return None

    def op_LOAD_FAST(self, frame: Frame, instruction) -> None:
        frame.stack.push(self.load_fast_value(frame, instruction.argval))
        return None

    def op_LOAD_FAST_AND_CLEAR(self, frame: Frame, instruction) -> None:
        # 推导式会先保存旧值，再清掉当前局部变量，最后再恢复。
        name = instruction.argval
        if name in frame.cells:
            old_value = frame.cells[name].value
            frame.cells[name].value = _EMPTY_CELL
            frame.locals_dict.pop(name, None)
        elif name in frame.locals_dict:
            old_value = frame.locals_dict.pop(name)
        else:
            old_value = self.missing_local
        frame.stack.push(old_value)
        return None

    def op_STORE_FAST_LOAD_FAST(self, frame: Frame, instruction) -> None:
        # 这是 3.13 的组合指令。
        # 当前样例里形态是：
        # STORE_FAST_LOAD_FAST (x, x)
        #
        # 语义就是：
        # 1. 先把栈顶值存到第一个局部变量
        # 2. 再把第二个局部变量重新压回栈顶
        store_name, load_name = instruction.argval
        value = frame.stack.pop()
        self.store_fast_value(frame, store_name, value)
        frame.stack.push(self.load_fast_value(frame, load_name))
        return None

    def op_LOAD_FAST_LOAD_FAST(self, frame: Frame, instruction) -> None:
        # Python 3.13 的组合指令，一次把两个局部变量压栈。
        first_name, second_name = instruction.argval
        frame.stack.push(self.load_fast_value(frame, first_name))
        frame.stack.push(self.load_fast_value(frame, second_name))
        return None

    def op_STORE_FAST_STORE_FAST(self, frame: Frame, instruction) -> None:
        # 栈顶先弹出的值对应元组里的第一个名字。
        # 这样才能匹配 b, a = b, a + b 这一类模式。
        first_name, second_name = instruction.argval
        first_value = frame.stack.pop()
        second_value = frame.stack.pop()
        self.store_fast_value(frame, first_name, first_value)
        self.store_fast_value(frame, second_name, second_value)
        return None

    def op_MAKE_CELL(self, frame: Frame, instruction) -> None:
        # cell 变量是“普通局部变量 + 共享引用槽位”的组合。
        name = instruction.argval
        initial_value = frame.locals_dict.get(name, _EMPTY_CELL)
        frame.cells[name] = Cell(initial_value)
        if initial_value is _EMPTY_CELL:
            frame.locals_dict.pop(name, None)
        else:
            frame.locals_dict[name] = initial_value
        return None

    def op_LOAD_DEREF(self, frame: Frame, instruction) -> None:
        frame.stack.push(frame.cells[instruction.argval].get(instruction.argval))
        return None

    def op_STORE_DEREF(self, frame: Frame, instruction) -> None:
        value = frame.stack.pop()
        frame.cells[instruction.argval].set(value)
        frame.locals_dict[instruction.argval] = value
        return None

    def op_COPY_FREE_VARS(self, frame: Frame, instruction) -> None:
        # 进入 inner function 之前，closure_cells 已经准备好了。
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

    def op_LOAD_ATTR(self, frame: Frame, instruction) -> None:
        # Python 3.13 里，LOAD_ATTR 也可能带 “+ NULL|self” 语义。
        # 这常见于对象方法调用，例如：
        # state.append(...)
        #
        # 当前 phase2 先按“Python getattr 已经返回绑定方法”这个现实来处理：
        # 1. 先弹出对象
        # 2. 取出属性
        # 3. 如果 argrepr 里带 self，就额外压一个 NULL 哨兵占位，
        #    这样后续 CALL 仍然能走统一协议，但不会把 self 重复传进去
        obj = frame.stack.pop()
        attr = getattr(obj, instruction.argval)
        frame.stack.push(attr)
        if "self" in instruction.argrepr:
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

    def op_SET_FUNCTION_ATTRIBUTE(self, frame: Frame, instruction) -> None:
        # 这里开始支持：
        # 1. 默认参数
        # 2. 闭包引用
        function = frame.stack.pop()
        value = frame.stack.pop()
        if instruction.arg == 1:
            function.defaults = tuple(value)
            frame.stack.push(function)
            return None
        if instruction.arg == 8:
            closure = {}
            for index, name in enumerate(function.code.co_freevars):
                if name in frame.cells:
                    closure[name] = frame.cells[name]
                else:
                    closure[name] = Cell(value[index])
            function.closure = closure
            frame.stack.push(function)
            return None
        raise Phase2UnsupportedOpcodeError(
            f"Unsupported SET_FUNCTION_ATTRIBUTE kind in phase2: {instruction.arg}"
        )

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

    def op_CALL_KW(self, frame: Frame, instruction) -> None:
        kw_names = frame.stack.pop()
        total_arg_count = instruction.arg
        keyword_count = len(kw_names)
        positional_count = total_arg_count - keyword_count

        all_args = frame.stack.pop_n(total_arg_count)
        positional_args = all_args[:positional_count]
        keyword_values = all_args[positional_count:]
        kwargs = dict(zip(kw_names, keyword_values, strict=False))

        receiver_or_null = frame.stack.pop()
        callable_obj = frame.stack.pop()

        if receiver_or_null is not _NULL_SENTINEL:
            positional_args = [receiver_or_null, *positional_args]

        result = self.call_callable_with_keywords(
            callable_obj,
            positional_args,
            kwargs,
        )
        frame.stack.push(result)
        return None

    def op_COMPARE_OP(self, frame: Frame, instruction) -> None:
        right = frame.stack.pop()
        left = frame.stack.pop()
        frame.stack.push(self.compare(instruction.argval, left, right))
        return None

    def op_CHECK_EXC_MATCH(self, frame: Frame, instruction) -> None:
        expected = frame.stack.pop()
        current_exception = frame.stack.peek()
        frame.stack.push(isinstance(current_exception, expected))
        return None

    def op_UNARY_NOT(self, frame: Frame, instruction) -> None:
        frame.stack.push(not frame.stack.pop())
        return None

    def op_UNARY_NEGATIVE(self, frame: Frame, instruction) -> None:
        frame.stack.push(-frame.stack.pop())
        return None

    def op_IS_OP(self, frame: Frame, instruction) -> None:
        right = frame.stack.pop()
        left = frame.stack.pop()
        result = left is right
        if instruction.arg == 1:
            result = not result
        frame.stack.push(result)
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

    def op_POP_EXCEPT(self, frame: Frame, instruction) -> None:
        frame.current_exception = None
        return None

    def op_RERAISE(self, frame: Frame, instruction) -> None:
        if frame.current_exception is None:
            raise RuntimeError("No active exception to reraise")
        raise frame.current_exception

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

    def op_BUILD_TUPLE(self, frame: Frame, instruction) -> None:
        count = instruction.arg or 0
        frame.stack.push(tuple(frame.stack.pop_n(count)))
        return None

    def op_BUILD_MAP(self, frame: Frame, instruction) -> None:
        # BUILD_MAP n：从栈顶取出 n 组 key/value，构造 dict。
        count = instruction.arg or 0
        items = frame.stack.pop_n(count * 2)
        result = {}
        for index in range(0, len(items), 2):
            key = items[index]
            value = items[index + 1]
            result[key] = value
        frame.stack.push(result)
        return None

    def op_BUILD_SET(self, frame: Frame, instruction) -> None:
        count = instruction.arg or 0
        frame.stack.push(set(frame.stack.pop_n(count)))
        return None

    def op_BUILD_CONST_KEY_MAP(self, frame: Frame, instruction) -> None:
        # 当前字节码形态通常是：
        # value1
        # value2
        # ...
        # ('k1', 'k2', ...)
        # BUILD_CONST_KEY_MAP n
        keys = frame.stack.pop()
        values = frame.stack.pop_n(instruction.arg or 0)
        frame.stack.push(dict(zip(keys, values, strict=False)))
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

    def op_LIST_APPEND(self, frame: Frame, instruction) -> None:
        value = frame.stack.pop()
        target = frame.stack.snapshot()[-instruction.arg]
        target.append(value)
        return None

    def op_SET_UPDATE(self, frame: Frame, instruction) -> None:
        iterable = frame.stack.pop()
        target = frame.stack.peek()
        target.update(iterable)
        return None

    def op_SET_ADD(self, frame: Frame, instruction) -> None:
        value = frame.stack.pop()
        target = frame.stack.snapshot()[-instruction.arg]
        target.add(value)
        return None

    def op_MAP_ADD(self, frame: Frame, instruction) -> None:
        value = frame.stack.pop()
        key = frame.stack.pop()
        target = frame.stack.snapshot()[-instruction.arg]
        target[key] = value
        return None

    def op_UNPACK_SEQUENCE(self, frame: Frame, instruction) -> None:
        values = list(frame.stack.pop())
        if len(values) != instruction.arg:
            raise ValueError(
                f"UNPACK_SEQUENCE expected {instruction.arg} values, got {len(values)}"
            )
        # 逆序压回去，这样后续 STORE_* 顺序才对。
        for value in reversed(values):
            frame.stack.push(value)
        return None

    def op_UNPACK_EX(self, frame: Frame, instruction) -> None:
        values = list(frame.stack.pop())
        before_count = instruction.arg & 0xFF
        after_count = instruction.arg >> 8

        if len(values) < before_count + after_count:
            raise ValueError("UNPACK_EX received too few values")

        before_values = values[:before_count]
        if after_count == 0:
            after_values = []
            star_values = values[before_count:]
        else:
            after_values = values[-after_count:]
            star_values = values[before_count:-after_count]

        # 为了匹配后续一串 STORE_* 的弹栈顺序，这里要逆着压栈。
        for value in reversed(after_values):
            frame.stack.push(value)
        frame.stack.push(star_values)
        for value in reversed(before_values):
            frame.stack.push(value)
        return None

    def op_BINARY_SUBSCR(self, frame: Frame, instruction) -> None:
        key = frame.stack.pop()
        container = frame.stack.pop()
        frame.stack.push(container[key])
        return None

    def op_BINARY_SLICE(self, frame: Frame, instruction) -> None:
        stop = frame.stack.pop()
        start = frame.stack.pop()
        container = frame.stack.pop()
        frame.stack.push(container[start:stop])
        return None

    def op_BUILD_SLICE(self, frame: Frame, instruction) -> None:
        count = instruction.arg or 0
        values = frame.stack.pop_n(count)
        frame.stack.push(slice(*values))
        return None

    def op_STORE_SUBSCR(self, frame: Frame, instruction) -> None:
        # 当前 phase2 按 CPython 常见栈顺序处理：
        # [..., value, container, key]
        key = frame.stack.pop()
        container = frame.stack.pop()
        value = frame.stack.pop()
        container[key] = value
        return None

    def op_TO_BOOL(self, frame: Frame, instruction) -> None:
        frame.stack.push(bool(frame.stack.pop()))
        return None

    def op_CONTAINS_OP(self, frame: Frame, instruction) -> None:
        right = frame.stack.pop()
        left = frame.stack.pop()
        result = left in right
        if instruction.arg == 1:
            result = left not in right
        frame.stack.push(result)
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

    def op_JUMP_BACKWARD_NO_INTERRUPT(self, frame: Frame, instruction):
        return instruction.argval

    def op_JUMP_FORWARD(self, frame: Frame, instruction):
        return instruction.argval

    def op_END_FOR(self, frame: Frame, instruction) -> None:
        # 当前 phase2 先把 END_FOR 当成空操作。
        # 迭代器的最终清理留给后面的 POP_TOP。
        return None

    def op_YIELD_VALUE(self, frame: Frame, instruction) -> None:
        # 遇到 yield 时：
        # 1. 把栈顶值记录下来
        # 2. 交还给生成器调用方
        frame.yielded_value = frame.stack.pop()
        frame.did_yield = True
        return None


# 用一个专门对象作为 PUSH_NULL 的占位哨兵。
_NULL_SENTINEL = object()

# 用一个专门对象表示“这个 fast local 之前并不存在”。
_MISSING_LOCAL = object()

# 用一个专门对象表示“由我们自己实现的最小 class builder”。
_BUILD_CLASS_SENTINEL = object()
