# dis-study PRD

## 1. 背景

`Homemade-CPython` 的第一阶段目标不是马上实现完整解释器，而是先建立稳定的输入样例、编译产物和观察手段。

在这条链路里，`dis-study` 负责解决两个关键问题：

1. 如何把 `.py` 文件稳定地编译成 `.pyc`
2. 如何把 `.pyc` 里的 code object 反汇编成可读文本 `.txt`

这样做的价值是：

- 为 `pyc-parser` 提供真实 `.pyc` 样本
- 为 `pyc-vm` 提供可对照的字节码文本
- 为后续回归测试保留稳定产物

## 2. 目标

本目录需要提供一套简单、直接、可重复使用的工具链：

- 输入：单个 `.py` 文件或一个包含多个 `.py` 的目录
- 输出 1：保存在固定目录中的 `.pyc`
- 输出 2：保存在固定目录中的反汇编 `.txt`

要求：

- 不依赖第三方库
- 仅使用 Python 标准库
- 输出目录固定，方便后续分析和版本管理
- 保留 `.pyc` 和 `.txt`，不做临时文件即删即用

## 3. 目录设计

建议约定如下：

- `dis-study/src/compile_to_pyc.py`
  负责编译 `.py` 到 `.pyc`
- `dis-study/src/pyc_to_dis_txt.py`
  负责读取 `.pyc` 并输出 `dis` 文本
- `dis-study/main_build_pyc_and_dis.py`
  负责一键执行 `.py -> .pyc -> .txt`
- `dis-study/src/`
  存放辅助实现代码
- `dis-study/generated/pyc/`
  存放编译后的 `.pyc`
- `dis-study/generated/txt/`
  存放反汇编后的 `.txt`

这样设计的原因是：

- `generated/pyc/` 可以直接作为 `pyc-parser` 的输入样本库
- `generated/txt/` 可以直接作为人工阅读和回归比较的文本库

## 4. `.pyc` 是什么

`.pyc` 是 Python 源码经过编译后的字节码文件。

它通常包含两部分：

1. 文件头
   包含 magic number、时间戳或 hash 等信息
2. marshal 序列化后的 code object
   里面保存了真正的字节码、常量表、变量名、行号表等

对这个项目来说，重点不是把 `.pyc` 当成黑盒缓存，而是把它当成：

- 可研究的编译产物
- 可解析的结构化输入
- 可映射回源码行为的中间表示

## 5. 如何生成 `.pyc`

推荐使用标准库 `py_compile`。

基本思路：

1. 找到目标 `.py`
2. 为每个源文件生成一个稳定输出路径
3. 调用 `py_compile.compile(...)`
4. 把结果写入 `dis-study/generated/pyc/`

这样做比直接依赖 `__pycache__` 更适合本项目，因为：

- 输出位置固定
- 文件名可控
- 方便批量管理
- 方便后续脚本继续读取

## 6. 如何把 `.pyc` 变成 `.txt`

推荐流程：

1. 打开 `.pyc` 二进制文件
2. 跳过 `.pyc` 文件头
3. 使用 `marshal.load(...)` 读取 code object
4. 用 `dis.dis(...)` 对 code object 反汇编
5. 将输出重定向到 `.txt`

对当前常见 Python 版本，`.pyc` 文件头通常是 16 字节，所以脚本里会先读取 16 字节，再交给 `marshal`。

输出 `.txt` 的价值：

- 便于人工查看 opcode
- 便于和未来自写 VM 的执行过程对照
- 便于把“样例源码”和“字节码文本”成对保存

## 7. 推荐工作流

建议按这个顺序使用：

1. 先准备 `tests/` 里的 `.py` 样例
2. 运行 `main_build_pyc_and_dis.py` 或 `src/compile_to_pyc.py`
3. 在 `generated/pyc/` 中得到一批 `.pyc`
4. 再运行 `src/pyc_to_dis_txt.py`
5. 在 `generated/txt/` 中得到对应 `.txt`
6. 用这些产物喂给 `pyc-parser/` 和 `pyc-vm/`

## 8. 命令示例

单个文件编译为 `.pyc`：

```bash
cd dis-study && python3 -m src.compile_to_pyc ../tests/test_fib_basic.py
```

批量编译整个 `tests/`：

```bash
cd dis-study && python3 -m src.compile_to_pyc ../tests
```

把一个 `.pyc` 转成反汇编文本：

```bash
cd dis-study && python3 -m src.pyc_to_dis_txt generated/pyc/test_fib_basic.pyc
```

批量把整个 `.pyc` 目录转成 `.txt`：

```bash
cd dis-study && python3 -m src.pyc_to_dis_txt generated/pyc
```

一键完成 `.py -> .pyc -> .txt`：

```bash
python3 dis-study/main_build_pyc_and_dis.py tests
```

## 9. 产物命名原则

建议保持“源文件基名一致”的规则：

- `tests/test_fib_basic.py`
- `dis-study/generated/pyc/test_fib_basic.pyc`
- `dis-study/generated/txt/test_fib_basic.txt`

这样好处是：

- 一眼能看出三者对应关系
- 后面写自动化比对脚本简单
- 便于从源码跳到字节码产物

## 10. 边界与注意事项

- `.pyc` 文件头格式会随 Python 版本变化，但本项目当前先按常见 16 字节头处理
- 不同 Python 版本生成的 opcode 可能不同，分析时要固定解释器版本
- `dis` 输出是观察工具，不等于完整执行语义；真正的执行还要依赖你后续的 `pyc-vm`
- 如果样例里出现嵌套函数、闭包、类定义，`dis` 输出会更复杂，但这正是后续研究的重点

## 11. 第一阶段交付物

本目录第一阶段需要具备：

- 一份说明文档
- 一个 `.py -> .pyc` 脚本
- 一个 `.pyc -> .txt` 脚本
- 一个一键串联全流程的脚本
- 两个固定产物目录：`generated/pyc/` 与 `generated/txt/`

做到这一步后，`dis-study` 就可以作为整个 Homemade-CPython 项目的“编译产物观察层”来使用。
