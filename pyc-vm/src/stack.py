"""
本文件意图：
这个文件只负责实现 pyc-vm phase2 里最基础的 value stack。

为什么要单独拆出来：
1. 栈是字节码虚拟机最核心的数据结构之一
2. 后面很多 opcode 都会直接操作它
3. 单独拆文件以后，教学时更容易聚焦“栈到底怎么变”
"""

from __future__ import annotations


class ValueStack:
    """phase2 手写 VM 使用的值栈。"""

    def __init__(self):
        # 栈底到栈顶按列表顺序保存。
        self._items: list[object] = []

    def push(self, value: object) -> None:
        # 普通入栈。
        self._items.append(value)

    def pop(self) -> object:
        # 普通出栈。
        # 如果栈空，直接让 Python 抛错，这对早期调试更直观。
        return self._items.pop()

    def peek(self) -> object:
        # 查看栈顶，但不弹出。
        return self._items[-1]

    def pop_n(self, count: int) -> list[object]:
        # 一次弹出多个值，并保持“原本从左到右的参数顺序”。
        #
        # 例子：
        # 栈顶依次是 a, b, c，count=3
        # 这里返回 [a, b, c]
        if count == 0:
            return []
        values = self._items[-count:]
        del self._items[-count:]
        return values

    def __len__(self) -> int:
        return len(self._items)

    def snapshot(self) -> list[object]:
        # 调试时有用：拿到当前栈内容副本。
        return list(self._items)
