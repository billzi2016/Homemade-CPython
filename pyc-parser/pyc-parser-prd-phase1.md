# pyc-parser PRD

## 1. 背景

`Homemade-CPython` 已经有：

- `.py` 样例
- `.pyc` 编译产物
- `dis` 反汇编文本
- 第一版 `pyc-vm`

下一步 `pyc-parser` 的职责，是把 `.pyc` 从“二进制文件”变成“结构化数据”。

## 2. 核心目标

`pyc-parser` 的目标不是只打印几行 header 信息，而是逐步建立：

1. `.pyc` 文件级结构解析
2. code object 结构解析
3. 指令级结构解析
4. 基于字节码的 AST / IR 重建

## 3. 一个必须先说清楚的事实

从 `.pyc` **不能保证精确还原原始源码 AST**。

原因是：

- 编译后很多源码层级信息已经丢失
- 某些语法糖在字节码层已经被规约
- 常量折叠、跳转整理、局部优化会改变结构
- 不同源码可能编译成相同或近似的字节码形态

所以 `pyc-parser` 的现实目标不应表述为：

- “100% 还原原始源码 AST”

而应表述为：

- “手写构建一个语义尽量等价的 AST / IR”

这里的 AST 更准确地说，是：

- 面向字节码语义重建的结构树
- 或者一个更适合后续 VM / 分析工具使用的中间表示 IR

## 4. 非目标

当前阶段不做这些事：

- 不依赖第三方反编译器
- 不直接调用现成工具把 `.pyc` 一步还原成源码
- 不追求一开始就覆盖所有 Python 语法
- 不追求精确恢复原始格式、注释、变量命名风格

## 5. 允许使用的能力

为了避免“太作弊”，但又不至于浪费大量 token 在重复造低层轮子上，建议允许：

- `marshal`
  读取 `.pyc` 中的 code object
- `types.CodeType`
  识别与递归处理嵌套 code object
- `dis`
  获取 instruction 流
- `opcode`
  查询 opcode 元信息
- `dataclasses`
  定义结构化节点

不建议作为核心方案使用：

- 完整第三方 decompiler
- 直接把源码 AST 当答案喂回去
- 用现成大而全库绕开手写结构恢复

## 6. 分阶段目标

### Phase 1: 文件和 code object 解析

输出结构至少包括：

- `.pyc` header 原始信息
- 顶层 code object
- `co_consts`
- `co_names`
- `co_varnames`
- `co_freevars`
- `co_cellvars`
- `co_filename`
- `co_name`

### Phase 2: 指令流解析

把 code object 进一步转换为结构化 instruction 列表，例如：

- offset
- opname
- arg
- argval
- jump target
- line 信息

### Phase 3: 控制流结构恢复

从线性 instruction 流恢复更高层结构：

- 顺序语句块
- if / else
- while
- for
- 短路逻辑
- 函数定义
- 返回语句

### Phase 4: AST / IR 重建

手写输出一个可遍历的树状结构，例如：

- `ModuleNode`
- `FunctionDefNode`
- `AssignNode`
- `IfNode`
- `WhileNode`
- `ForNode`
- `CallNode`
- `ReturnNode`
- `BinaryOpNode`
- `CompareNode`

这里建议优先称为“AST / IR”，而不是过早宣称“源码 AST 完全恢复”。

## 7. 为什么 AST / IR 要手写

这个项目的目标是“手写 CPython 风格能力”，不是简单拼装现成工具。

所以 parser 的关键价值在于：

- 你真正理解 `.pyc` 里有什么
- 你真正理解 instruction 怎样对应控制流
- 你真正理解语义结构是如何从字节码重建出来的

如果直接依赖现成 decompiler，这一层学习价值会基本丢失。

## 8. 推荐目录设计

建议后续至少包含：

- `pyc-parser/pyc-parser-prd.md`
- `pyc-parser/loader.py`
  读取 `.pyc`，拆出 header 和顶层 code object
- `pyc-parser/models.py`
  定义 code object、instruction、AST / IR 节点模型
- `pyc-parser/instructions.py`
  把 code object 转成 instruction 列表
- `pyc-parser/cfg.py`
  做基础控制流恢复
- `pyc-parser/ast_builder.py`
  从 instruction / CFG 生成 AST / IR
- `pyc-parser/run_parser.py`
  CLI 入口

## 9. 输入与输出

输入：

- 单个 `.pyc`
- 或一整个目录的 `.pyc`

输出建议同时支持三种层级：

1. header + code object 摘要
2. 结构化 instruction 列表
3. AST / IR 文本或 JSON 形式

## 10. 与 pyc-vm 的关系

`pyc-parser` 和 `pyc-vm` 后续应该相互促进：

- parser 负责把 `.pyc` 变成更清晰的结构
- vm 负责消费这些结构去执行

理想状态下，后续可以让 `pyc-vm` 不直接依赖原始 code object，而是逐步过渡到：

- `pyc-parser` 先解析
- `pyc-vm` 再执行 parser 产出的中间结构

## 11. 第一版成功标准

第一版 `pyc-parser` PRD 所定义的成功标准应是：

- 明确承认“源码 AST 无法总是精确恢复”
- 明确把目标定义为“手写 AST / IR 重建”
- 明确分阶段路线
- 明确允许和禁止使用的能力边界

这样后续真正动手实现 parser 时，技术方向才不会跑偏。
