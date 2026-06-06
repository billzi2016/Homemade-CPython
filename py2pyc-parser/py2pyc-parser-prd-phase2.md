# py2pyc-parser PRD Phase2

## 1. Phase2 的目标

`phase1` 已经把 `py -> pyc` 的基本链路搭起来了：

- 能接收 `.py`
- 能观察 AST
- 能生成 `.pyc`
- 能输出适合教学阅读的中间摘要

但 `phase1` 仍然大量依赖标准库的现成能力，所以 `phase2` 的核心目标是：

- 开始把真正重要的编译环节逐步“自己造”

这里的“自己造”不是为了形式，而是为了让这个项目更接近：

- 手写版的 Python 编译链路

## 2. Phase2 不再满足于什么

`phase2` 不再满足于：

- 只调用 `py_compile` 就结束
- 只把 AST 当成观察对象
- 只做一层工具包装

`phase2` 要开始明确回答这些问题：

- Python 源码怎样变成 AST
- AST 怎样变成更接近字节码的中间结构
- code object 的哪些核心信息值得自己组织
- `.pyc` 文件到底由哪些部分组成

## 3. Phase2 的核心思路

这一阶段不追求“一步写完整个 CPython 编译器”，而是追求：

- 挑出最核心、最值得手写的部分自己实现

可以继续借助少量标准库做参考和校验，但核心链路要逐步往手写推进。

## 4. 建议优先自己造的部分

### 4.1 AST 观察进一步结构化

`phase1` 只是输出 AST 摘要。

`phase2` 建议开始自己整理一层更稳定的内部表示，例如：

- 模块级语句列表
- 函数定义
- 参数列表
- 赋值
- 条件分支
- 循环
- 返回语句
- 调用表达式

这样做的价值是：

- 后续不必每一步都直接依赖原始 `ast.AST` 节点树

### 4.2 自己组织一层 IR

建议加入一层简单的中间表示，例如：

- `ModuleIR`
- `FunctionIR`
- `AssignIR`
- `IfIR`
- `WhileIR`
- `ForIR`
- `CallIR`
- `ReturnIR`

这一步非常关键，因为它会把项目从“标准库观察器”推进到“真正的编译器实现”。

### 4.3 自己组织更多 code object 关键字段

虽然完整的 `CodeType` 仍然可以先借助标准库生成，但 `phase2` 应该开始自己显式管理一些关键数据：

- 常量表
- 名字表
- 局部变量表
- 自由变量 / 闭包变量
- 指令序列
- 栈深度估计

也就是说，应该逐步把“编译结果”的核心结构显式化，而不是完全埋在 `compile(...)` 里面。

### 4.4 自己写 `.pyc` 文件结构

这是 `phase2` 非常值得做的一块。

建议把 `.pyc` 写出拆成两部分：

1. header
2. marshal 后的 code object 字节流

这里可以允许使用：

- `importlib.util.MAGIC_NUMBER`
- `marshal`

但写文件结构、组织 header、控制输出格式这些工作，应该自己来做。

这样才能真正理解：

- `.pyc` 不是一个黑盒文件

## 5. Phase2 建议保留、但不应过度依赖的标准库

仍然可以使用：

- `ast`
- `tokenize`
- `marshal`
- `types`
- `importlib.util`
- `struct`
- `pathlib`
- `dataclasses`

但要逐步减少对这些能力的“整段托管”：

- `py_compile`
- 一步到位的 `compile(...)`

其中最应该优先减少依赖的，是：

- `py_compile`

因为它直接把 `.py -> .pyc` 整体做完了，教学价值最低。

## 6. Phase2 的推荐实现范围

这一阶段建议先挑一小批最基础语法自己推进：

- 常量
- 名字读取
- 赋值
- 算术表达式
- `if`
- `while`
- `for`
- 简单函数定义
- 简单函数调用
- `return`

不要一开始就做：

- 类
- 异常
- 生成器
- 闭包
- 推导式
- 导入系统

这样更符合“先做核心、再扩展”的路线。

## 7. Phase2 的目录建议

建议在 `src/` 下继续细化：

- `reader.py`
  输入读取
- `parser.py`
  AST 处理
- `ir.py`
  内部中间表示
- `lowering.py`
  AST -> IR
- `symbol_table.py`
  变量和作用域分析
- `compiler.py`
  IR -> 编译结果
- `writer.py`
  `.pyc` header 和内容写出
- `inspector.py`
  中间结果展示

## 8. Phase2 的成功标准

这一阶段的成功标准不是“完全脱离标准库”，而是：

- `py2pyc-parser` 继续明确负责 `py -> pyc`
- 至少有一部分核心环节开始手写
- `.pyc` 写出不再完全依赖 `py_compile`
- 项目里能清楚看到“编译器真正开始成形”

## 9. 和 pyc-vm 的关系

这条边界仍然必须保持稳定：

- `py2pyc-parser`
  负责 `py -> pyc`
- `pyc-vm`
  负责 `pyc -> run`

理想情况下，后续可以形成这样的回归链路：

1. `tests/*.py`
2. `py2pyc-parser` 自己生成 `.pyc`
3. `dis-study` 观察 `.txt`
4. `pyc-vm` 运行 `.pyc`
5. 对照样例行为检查是否一致
