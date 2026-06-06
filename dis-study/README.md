# dis-study

这个目录已经完工，职责很单一：

- 把 `tests/` 里的 Python 样例编译成 `.pyc`
- 再把这些 `.pyc` 反汇编成可阅读的 `.txt`

它是整个 `Homemade-CPython` 项目里的“编译产物观察层”。

## 目录说明

- `main_build_pyc_and_dis.py`
  这个目录的主入口，一次性完成 `.py -> .pyc -> .txt`
- `src/`
  辅助实现代码
- `generated/pyc/`
  保留生成出来的 `.pyc`
- `generated/txt/`
  保留生成出来的 `dis` 文本
- `dis-study-prd.md`
  设计说明文档

## 最常用命令

在项目根目录执行：

```bash
python3 -B dis-study/main_build_pyc_and_dis.py tests
```

这条命令会：

1. 扫描 `tests/` 下全部 `.py`
2. 生成对应 `.pyc` 到 `dis-study/generated/pyc/`
3. 再生成对应 `.txt` 到 `dis-study/generated/txt/`

## 为什么这个目录要保留产物

这里的 `.pyc` 和 `.txt` 不是临时垃圾文件，而是项目测试资产的一部分。

原因是：

- `.pyc` 是后续 `pyc-parser` 和 `pyc-vm` 的真实输入
- `.txt` 是人工阅读字节码和做回归对照的参考输出
- 它们和 `tests/*.py` 一起构成完整样例链路

## 和其它目录的关系

- `tests/`
  提供源样例
- `dis-study/`
  负责生成 `.pyc` 和 `dis` 文本
- `pyc-parser/`
  后续负责解析 `.pyc`
- `pyc-vm/`
  后续负责执行 `.pyc`

这个目录现在已经是稳定可用状态，可以直接作为整个项目的样例产物生成层来使用。
