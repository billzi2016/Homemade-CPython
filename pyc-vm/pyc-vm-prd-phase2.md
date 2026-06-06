# pyc-vm PRD Phase2

## 1. Phase2 的定位

`phase1` 的目标是把 `.pyc` 的加载、运行入口、批量回归链路先打通。

但 `phase1` 的执行内核仍然依赖：

- `exec(code_object, globals_dict, globals_dict)`

所以 `phase1` 只能算“兼容运行层”，不能算真正的手写 Python VM。

`phase2` 才是 `pyc-vm` 真正开始进入“手写 CPython 风格虚拟机”的阶段。

## 2. Phase2 的核心目标

`phase2` 必须开始亲自完成这三件事：

1. 自己维护栈
2. 自己解释 opcode
3. 自己做跳转、调用、返回

也就是说，从这一阶段开始，执行一段 `.pyc` 里的 code object，不能再直接交给 `exec(...)`。

## 3. Phase2 的非目标

`phase2` 不要求一步到位支持当前全部 88 个 `.pyc`。

当前阶段不追求：

- 一次性支持全部 opcode
- 一次性支持类、闭包、异常、生成器
- 一次性支持完整 Python 对象模型
- 一次性支持所有 Python 3.13 字节码细节

`phase2` 的目标是先把“手写执行内核”立起来，再逐步扩展。

## 4. 为什么 Phase2 才重要

如果继续依赖 `exec(...)`，那项目虽然能跑 `.pyc`，但本质上没有解决最核心的问题：

- 字节码是怎么被执行的
- 栈是怎么变化的
- 跳转是怎么工作的
- 调用和返回是怎么建立执行上下文的

而这几件事，正是 Homemade-CPython 这个项目真正有价值的部分。

## 5. Phase2 的交付目标

这阶段应该交付一个“最小可运行的手写 VM 内核”，至少包括：

- 自定义 `Frame`
- 自定义 value stack
- instruction pointer
- 基于 `dis.get_instructions(...)` 或等价结构的指令迭代
- opcode dispatch 机制
- 基础调用协议
- 顶层 code object 执行入口

## 6. 必须手写的核心结构

### 6.1 Frame

第一版手写 frame 至少应包含：

- `code`
- `globals`
- `locals`
- `builtins`
- `stack`
- `instruction_index`
- `return_value`

如果后续扩展，再加：

- `cellvars`
- `freevars`
- `block stack`
- `exception state`

### 6.2 Value Stack

必须手写一套基础栈操作：

- `push(value)`
- `pop()`
- `peek()`
- `pop_n(n)`

后续很多 opcode 都依赖它：

- `LOAD_CONST`
- `BINARY_OP`
- `CALL`
- `COMPARE_OP`
- `RETURN_VALUE`

### 6.3 Instruction Pointer

不能再依赖 Python 自动控制执行流。

必须自己维护：

- 当前执行到哪条 instruction
- 普通顺序执行如何前进
- jump opcode 如何改写下一条 instruction

### 6.4 VM 主循环

需要类似这样的执行模型：

1. 取当前 instruction
2. 根据 `opname` 找到 handler
3. 执行 handler
4. 决定下一条 instruction
5. 遇到返回时结束 frame

## 7. 推荐实现方式

为了避免一开始就陷进 CPython 真实字节码编码细节，`phase2` 可以先采用：

- 用 `marshal` 读取 code object
- 用 `dis.get_instructions(code)` 得到结构化 instruction 列表
- 但真正的执行逻辑、栈变化、跳转、调用由我们自己实现

这不算作弊，因为：

- 我们没有用 Python 帮我们执行字节码
- 只是借标准库把原始字节码解码成 instruction 结构
- 真正的 VM 语义仍然是手写

## 8. Phase2 第一批优先支持的 opcode

建议按“先跑最简单样例”的顺序来。

第一批：

- `RESUME`
- `LOAD_CONST`
- `STORE_NAME`
- `LOAD_NAME`
- `STORE_FAST`
- `LOAD_FAST`
- `RETURN_VALUE`
- `RETURN_CONST`
- `POP_TOP`

第二批：

- `BINARY_OP`
- `COMPARE_OP`
- `UNARY_NEGATIVE`
- `UNARY_NOT`
- `TO_BOOL`

第三批：

- `POP_JUMP_IF_TRUE`
- `POP_JUMP_IF_FALSE`
- `JUMP_FORWARD`
- `JUMP_BACKWARD`
- `FOR_ITER`
- `GET_ITER`

第四批：

- `MAKE_FUNCTION`
- `CALL`
- `PUSH_NULL`
- `LOAD_GLOBAL`

第五批：

- `BUILD_LIST`
- `BUILD_TUPLE`
- `BUILD_SET`
- `BUILD_MAP`
- `BINARY_SUBSCR`
- `STORE_SUBSCR`
- `BUILD_SLICE`

## 9. Phase2 的样例推进策略

不要一开始就用 88 个 `.pyc` 全量压测。

建议按层次推进：

### 第 1 组：最简单模块执行

优先跑：

- 常量
- 简单赋值
- 简单断言
- 简单算术

### 第 2 组：函数与返回

优先跑：

- `fib` 的非递归简化版
- 简单函数调用
- 带参数函数

### 第 3 组：条件与循环

优先跑：

- `if`
- `while`
- `for`
- `break`
- `continue`

### 第 4 组：容器与索引

优先跑：

- 列表
- 字典
- 集合
- 下标访问
- 切片

### 第 5 组：更复杂结构

再逐步推进：

- 递归
- 闭包
- 类
- 异常
- 生成器

## 10. 运行时设计建议

建议在 `pyc-vm/` 后续逐步形成这些模块：

- `src/loader.py`
  负责读取 `.pyc`
- `frame.py`
  定义 frame 结构
- `stack.py`
  定义栈操作
- `instructions.py`
  把 code object 转成 VM 自己使用的 instruction 列表
- `vm.py`
  主执行循环
- `handlers.py`
  各 opcode handler
- `function.py`
  自定义函数对象与调用协议

## 11. Phase2 与 Phase1 的关系

`phase1` 不应该被删除，它仍然有价值：

- 作为回归基线
- 作为 `.pyc` 是否“理论上可运行”的参考
- 作为排查问题时的对照执行器

更合理的做法是：

- `phase1` runner 保留
- `phase2` 另起一个手写 VM runner
- 两者都能跑相同 `.pyc`
- 对比结果差异

## 12. Phase2 的成功标准

`phase2` 完成时，至少应该做到：

- 不再用 `exec(...)` 执行目标 code object
- 有明确的 frame 和 stack 结构
- 有 opcode dispatch 机制
- 至少跑通一小批基础样例
- 能清楚知道下一批缺失的 opcode 是什么

## 13. 一个重要原则

`phase2` 的目标不是“看起来像 VM”，而是真的：

- 自己推进 instruction pointer
- 自己操作 value stack
- 自己解释 opcode
- 自己建立函数调用和返回过程

只有做到这些，这个项目才真正开始从“会运行 `.pyc`”走向“会手写 CPython VM”。
