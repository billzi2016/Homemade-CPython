"""
本文件意图：
这个文件定义 phase2 里最小可用的“用户自定义函数对象”。

为什么需要它：
1. MAKE_FUNCTION 不能只把 code object 原样塞回去
2. 后面 CALL 遇到用户函数时，必须能进入新的 Frame 执行
3. 这一步是从“只会跑顶层模块”走向“真的会函数调用”的关键
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import CodeType


@dataclass
class UserFunction:
    """手写 VM 里的最小函数对象。"""

    vm: object
    code: CodeType
    globals_dict: dict
    name: str
    defaults: tuple[object, ...] = ()
    closure: dict[str, object] = field(default_factory=dict)

    def __call__(self, *args):
        # 真正执行逻辑委托回 VM。
        # 这样函数对象只负责“保存函数定义时需要的上下文”。
        return self.vm.call_user_function(self, args)

    def __get__(self, instance, owner):
        # 让 UserFunction 在类属性场景下表现得像方法描述符。
        # 这样 obj.method 取出来以后，就能自动绑定 self。
        if instance is None:
            return self
        return BoundUserMethod(function=self, instance=instance)


@dataclass
class BoundUserMethod:
    """
    最小绑定方法对象。

    作用：
    - 把实例对象自动补成第一个参数
    - 让类里的 UserFunction 在实例访问时能像普通方法一样调用
    """

    function: UserFunction
    instance: object

    def __call__(self, *args, **kwargs):
        positional_args = (self.instance, *args)
        return self.function.vm.call_user_function_with_keywords(
            self.function,
            positional_args,
            dict(kwargs),
        )


@dataclass
class UserGenerator:
    """
    手写 VM 里的最小生成器对象。

    当前只支持最基础的 next() 语义：
    - 不支持 send(value)
    - 不支持 throw()
    - 不支持 close()
    """

    vm: object
    frame: object
    finished: bool = False
    needs_resume_none: bool = False

    def __iter__(self):
        return self

    def __next__(self):
        if self.finished:
            raise StopIteration

        # Python 的 next(generator) 在 yield 之后恢复时，会把 None 作为恢复值送回栈顶。
        # 这样生成器字节码里紧跟在 RESUME 后面的 POP_TOP 才有值可弹。
        send_value = None if self.needs_resume_none else _NO_SEND
        result = self.vm.run_generator_frame(self.frame, send_value)

        if isinstance(result, GeneratorYield):
            self.needs_resume_none = True
            return result.value

        self.finished = True
        raise StopIteration(result)


@dataclass
class GeneratorYield:
    """表示生成器本轮运行产出了一个 yield 值。"""

    value: object


_NO_SEND = object()
