from __future__ import annotations

from pathlib import Path
import subprocess
import sys


SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DEFAULT_INPUT_DIR = PROJECT_ROOT / "dis-study" / "generated" / "pyc"


def main() -> int:
    # 这个脚本是项目级快捷入口。
    # 用途非常单一：直接跑 dis-study 已经生成好的整批 .pyc，
    # 省得每次手动输入长路径。
    command = [
        sys.executable,
        "-m",
        "src.run_pyc",
        str(DEFAULT_INPUT_DIR),
    ]
    completed = subprocess.run(command, check=False, cwd=SCRIPT_DIR)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
