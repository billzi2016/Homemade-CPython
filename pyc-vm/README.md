# pyc-vm

`pyc-vm` 是 `Homemade-CPython` 里的执行层模块，职责非常明确：

- `py2pyc-parser` 负责 `py -> pyc`
- `pyc-vm` 负责 `pyc -> run`

也就是，这个目录研究和实现的是：

- 怎么读取 `.pyc`
- 怎么拿到里面的 `code object`
- 怎么把 `.pyc` 放到 VM 上执行
- 怎么逐步从兼容运行层走到真正手写的字节码执行内核

## 当前完成状态

这个模块目前已经算完工。

当前结果：

- `phase1` 已完成
- `phase2` 已完成
- `phase2` 手写执行内核已经跑通 `dis-study/generated/pyc/` 下全部 `88` 个 `.pyc`

验证结果：

- `total: 88`
- `passed: 88`
- `failed: 0`

## 目录结构

- `main_run_generated_pyc.py`
  这是本目录最大的主入口，直接批量运行 `dis-study/generated/pyc/` 下已经生成好的 `.pyc`
- `pyc-vm-prd-phase1.md`
  `phase1` 设计文档
- `pyc-vm-prd-phase2.md`
  `phase2` 设计文档
- `src/loader.py`
  负责读取 `.pyc`、跳过 header、取出 `code object`
- `src/runtime.py`
  对外暴露 `phase1` 和 `phase2` 两种运行时入口
- `src/run_pyc.py`
  通用 CLI 入口，可以运行单个 `.pyc` 或整个目录
- `src/frame.py`
  执行帧定义，维护指令列表、栈、返回值、异常表、闭包 cell
- `src/stack.py`
  value stack 的最小实现
- `src/function.py`
  用户函数、绑定方法、生成器对象等运行时对象
- `src/vm.py`
  `phase2` 真正的手写执行内核

## phase1 和 phase2

### phase1

`phase1` 的目标是先把链路跑通：

- 自己读取 `.pyc`
- 自己取出 `code object`
- 最后用 Python 自己的 `exec(...)` 去执行

所以它是兼容运行层，不是最终目标。

### phase2

`phase2` 的目标是真正进入手写 VM：

- 自己维护 `Frame`
- 自己维护 value stack
- 自己解释 opcode
- 自己处理跳转、调用、返回
- 自己处理闭包、生成器、类调用、推导式、最小异常处理

这也是当前这个目录最核心的部分。

## 主入口

项目级快捷入口：

```bash
python3 pyc-vm/main_run_generated_pyc.py
```

它会直接批量运行：

```text
dis-study/generated/pyc/
```

## 常用运行方式

运行整个生成目录：

```bash
cd pyc-vm
python3.13 -B -m src.run_pyc ../dis-study/generated/pyc --mode phase2
```

运行单个 `.pyc`：

```bash
cd pyc-vm
python3.13 -B -m src.run_pyc ../dis-study/generated/pyc/test_fib_dp.pyc --mode phase2
```

查看失败时的完整 traceback：

```bash
cd pyc-vm
python3.13 -B -m src.run_pyc ../dis-study/generated/pyc --mode phase2 --show-traceback
```

如果想对照兼容运行层，可以切到 `phase1`：

```bash
cd pyc-vm
python3.13 -B -m src.run_pyc ../dis-study/generated/pyc --mode phase1
```

## 为什么这里强调 python3.13

当前项目里的 `.pyc` 是用 Python `3.13` 生成的。

所以在 `pyc-vm` 里做测试时，优先使用：

```bash
python3.13
```

这样更稳定，尤其是在 `dis` 解码和字节码行为上更一致。

## 模块价值

这个模块在整个 `Homemade-CPython` 里的价值是：

- 它把 `.pyc` 从“文件产物”推进到“可执行对象”
- 它把“研究 `.pyc`”推进到“手写解释执行”
- 它是后面继续扩 opcode、补语义、做教学展示的核心模块

如果只看项目主线，可以把它理解成一句话：

`dis-study` 负责把样例准备好，`pyc-vm` 负责真的把这些 `.pyc` 跑起来。
