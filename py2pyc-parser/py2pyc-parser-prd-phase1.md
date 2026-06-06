# py2pyc-parser PRD Phase1

## 1. 这次要做的到底是什么

这个目录的职责不是“把 `.pyc` 解析回 AST”，而是：

- 把 `.py` 编译成 `.pyc`

也就是：

- `py -> pyc`

所以它和 `pyc-vm` 的分工应该非常清楚：

- `py2pyc-parser`
  负责 `py -> pyc`
- `pyc-vm`
  负责 `pyc -> run`

## 2. 背景

`Homemade-CPython` 当前已经有：

- 大量 `tests/*.py` 样例
- `dis-study/` 里基于标准库跑通的 `.py -> .pyc -> .txt`
- `pyc-vm/`，后续负责把 `.pyc` 放到 VM 上执行

但从项目分层上看，还需要一个专门目录负责“编译这一层”的设计与实现。

所以 `py2pyc-parser` 的目标不是执行，也不是反编译，而是：

- 研究并实现“Python 源码怎样变成 `.pyc`”

## 3. Phase1 的目标

`phase1` 的目标是先把“`py -> pyc` 这一层”定义清楚，并建立第一版实现路线。

第一版重点是：

1. 明确输入是 `.py`
2. 明确输出是 `.pyc`
3. 明确中间最少要经过哪些阶段
4. 先允许使用少量标准库辅助
5. 为后续逐步走向“更手写的编译器前端”打基础

## 4. Phase1 的非目标

当前阶段不追求：

- 直接手写完整 Python 编译器
- 一次性覆盖全部 Python 语法
- 一次性替换 CPython 官方完整编译流程
- 一开始就完全脱离标准库

`phase1` 的重点是先把方向写对、分层写清楚、能力边界讲明白。

## 5. 允许使用的能力

为了避免“太作弊”，但也不至于浪费大量时间重复造基础轮子，`phase1` 允许适度使用标准库：

- `ast`
  读取并观察 Python 源码的 AST
- `tokenize`
  观察词法层输入
- `py_compile`
  生成 `.pyc` 参考产物
- `compile`
  获得 code object，帮助理解源码到字节码之间的中间结果
- `marshal`
  观察 code object 如何写进 `.pyc`
- `pathlib`
- `dataclasses`

这里要强调：

- 可以用标准库帮助理解和验证
- 但后续真正想体现“手写 CPython”的价值，就不能长期只停留在直接调用 `py_compile` 这一层

## 6. `py -> pyc` 这条链路怎么理解

`phase1` 建议把整条链路拆成下面几层：

1. 读取 `.py` 源码文本
2. 解析源码结构
3. 形成 AST
4. 把 AST 变成 code object
5. 把 code object 写入 `.pyc`

从教学角度，这条链路比“直接运行 `py_compile`”更重要，因为项目真正想理解的是：

- Python 源码如何被编译
- AST 在哪里进入流程
- code object 是什么
- `.pyc` 文件里到底装的是什么

## 7. Phase1 的现实交付目标

`phase1` 不要求一步到位手写出完整编译器，而是要求先建立：

### 7.1 输入输出模型

输入：

- 单个 `.py`
- 或一个目录下的一批 `.py`

输出：

- 对应 `.pyc`

### 7.2 最小工具链

第一版至少要能提供：

- 一个主入口
- 一个从 `.py` 生成 `.pyc` 的 runner
- 一个能打印中间信息的观察工具

例如可以输出：

- 源码路径
- AST 摘要
- code object 摘要
- 最终 `.pyc` 路径

### 7.3 教学可读性

因为这个项目完全用 Python 实现，并且本身偏教学用途，所以 `phase1` 的实现应该强调：

- 中文注释
- 文件职责单一
- 输入输出清楚
- 中间结果可观察

## 8. 推荐的 Phase1 目录设计

建议后续至少包含这些文件：

- `py2pyc-parser/py2pyc-parser-prd-phase1.md`
- `py2pyc-parser/main_*.py`
  这个目录未来的主入口
- `py2pyc-parser/src/reader.py`
  读取 `.py`
- `py2pyc-parser/src/parser.py`
  处理源码结构，观察 AST
- `py2pyc-parser/src/compiler.py`
  把源码 / AST 关联到 code object
- `py2pyc-parser/src/writer.py`
  把结果写入 `.pyc`

注意：

- `phase1` 里可以先让其中部分步骤借助标准库
- 后续 phase2 / phase3 再逐步替换成更手写的实现

## 9. 与 dis-study 的关系

`dis-study` 现在已经能稳定产出：

- `.pyc`
- `dis` 文本

但它更像“产物生成与观察层”。

`py2pyc-parser` 则更偏：

- 编译过程本身的前端与中间过程研究

所以两者关系应该是：

- `dis-study`
  偏工具和产物
- `py2pyc-parser`
  偏编译链路和实现本身

## 10. 与 pyc-vm 的关系

这两个目录的关系要写死，避免以后再混：

- `py2pyc-parser`
  负责 `py -> pyc`
- `pyc-vm`
  负责 `pyc -> run`

也就是说，未来理想链路是：

1. `tests/*.py`
2. `py2pyc-parser` 生成 `.pyc`
3. `pyc-vm` 读取 `.pyc`
4. VM 执行并对照样例行为

## 11. Phase1 的成功标准

这一版 PRD 的成功标准不是“已经做完编译器”，而是：

- 明确这个目录负责的是 `py -> pyc`
- 明确它不负责 `pyc -> run`
- 明确它和 `pyc-vm`、`dis-study` 的边界
- 明确第一阶段允许用哪些标准库帮助理解和落地

只要这几个点写清楚，后续实现就不会再跑偏。
