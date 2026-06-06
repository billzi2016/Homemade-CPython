# pyc-vm PRD

## 1. 背景

`Homemade-CPython` 当前已经具备三类基础资产：

- 大量 `tests/*.py` 样例
- 对应的 `.pyc` 编译产物
- 对应的 `dis` 反汇编文本

下一步需要建立 `pyc-vm`，让项目不仅能“看懂 `.pyc`”，还能够“执行 `.pyc`”。

## 2. 目标

`pyc-vm` 的长期目标是：

- 手写一个可逐步扩展的 Python 字节码虚拟机
- 能加载 `.pyc`
- 能执行 code object
- 能逐步支持更多 opcode、frame、调用协议、异常与对象模型

但第一版不追求一步到位实现完整手写解释器，而追求：

- 建立清晰的目录结构和运行入口
- 跑通当前 `dis-study/generated/pyc/` 下的所有 `.pyc`
- 明确后续如何从“兼容执行层”过渡到“真正的手写 VM”

## 3. 第一版范围

第一版 `pyc-vm` 的范围是：

- 读取 `.pyc`
- 跳过文件头
- 提取顶层 code object
- 为 code object 构造运行环境
- 执行 `.pyc`
- 批量运行目录中的所有 `.pyc`
- 输出成功/失败汇总

第一版**不**做这些事情：

- 不手写 opcode 解释循环
- 不自己维护 operand stack
- 不自己实现 frame object
- 不自己实现异常传播机制
- 不自己实现 Python 对象系统

## 4. 为什么第一版先这样做

原因很直接：

- 当前样例已经覆盖约 88 个 `.pyc` 文件
- 实际涉及的 opcode 约 70+ 个
- 其中包括函数、递归、闭包、类、异常、生成器、推导式、切片、属性访问等复杂语义

如果一开始就要求“纯手写 VM 一步跑通全部样例”，风险太高，反馈周期太长，也不利于 TDD/SDD。

所以第一版采用“兼容运行层”：

- `.pyc` 的读取和运行入口由我们自己写
- 真正的 code object 执行先交给 Python `exec(...)`

这样做的意义不是偷懒，而是先把：

- 输入边界
- 产物边界
- runner 接口
- 失败报告格式
- 目录级批运行能力

全部搭起来。之后再逐步替换掉执行内核。

## 5. 目录设计

建议第一版至少包含：

- `pyc-vm/src/loader.py`
  负责读取 `.pyc` 并提取 code object
- `pyc-vm/src/runtime.py`
  负责定义 `PycVM` 运行时接口
- `pyc-vm/src/run_pyc.py`
  负责运行单个 `.pyc` 或一个目录
- `pyc-vm/main_run_generated_pyc.py`
  负责一键运行 `dis-study/generated/pyc/`
- `pyc-vm/src/`
  存放辅助实现代码
- `pyc-vm/pyc-vm-prd.md`
  负责说明当前设计与分阶段路线

## 6. 第一版运行模型

第一版运行模型如下：

1. 从 `.pyc` 文件读取二进制内容
2. 跳过 `.pyc` header
3. 用 `marshal.load(...)` 得到顶层 code object
4. 构造执行命名空间
5. 调用 `exec(code, globals_dict, globals_dict)`
6. 如果执行中没有抛异常，则视为运行成功
7. 如果执行抛异常，则记录失败文件和异常信息

这里使用 `globals_dict` 同时作为 globals 和 locals，是为了让顶层模块执行行为尽量接近普通 Python 模块执行。

## 7. CLI 需求

需要支持两种入口：

### 7.1 通用入口

`src/run_pyc.py`

支持：

- 运行单个 `.pyc`
- 运行一个包含多个 `.pyc` 的目录
- 打印每个文件的成功/失败结果
- 打印最后汇总

### 7.2 项目快捷入口

`main_run_generated_pyc.py`

默认直接运行：

- `dis-study/generated/pyc/`

这样可以让整个项目的回归命令非常短。

## 8. 成功标准

第一版完成后，满足以下标准：

- 可以稳定读取当前 `.pyc`
- 可以批量运行 `dis-study/generated/pyc/` 下的全部文件
- 对当前已生成的 88 个 `.pyc`，应尽量做到全部通过
- 如果失败，输出必须足够清晰，方便继续补能力

## 9. 第二阶段方向

第一版完成后，第二阶段才开始逐步替换 `exec(...)`，向真正手写 VM 演进：

1. 先支持最简单的常量、变量与返回
2. 再支持算术、比较、跳转
3. 再支持函数调用
4. 再支持容器构造和迭代
5. 再支持闭包、类、异常、生成器

也就是说，当前 `pyc-vm` 的正确路径不是“马上伪装成完整 VM”，而是：

- 先把运行链路打通
- 再逐步把执行内核替换成手写逻辑

## 10. 与 pyc-parser 的关系

`pyc-vm` 与 `pyc-parser` 的关系应该是：

- `pyc-parser` 负责解释 `.pyc` 的结构
- `pyc-vm` 负责执行 `.pyc` 中的 code object

后续更理想的状态是：

- `pyc-parser` 先产出更清晰的 code object / instruction 结构
- `pyc-vm` 再消费这些结构来执行

第一版先不强绑定，后续再逐步整合。
