#!/usr/bin/env python3
"""
打包脚本 — 用 PyInstaller 编译为单文件 .exe

用法:
    python build_exe.py

生成: dist/TodoExtractor.exe (约 80-120MB)
"""

import sys
import os
from pathlib import Path

ROOT = Path(__file__).parent

try:
    import PyInstaller
except ImportError:
    print("需要安装 PyInstaller: pip install pyinstaller")
    sys.exit(1)


def build():
    """执行打包"""
    # 清理旧构建
    import shutil
    for d in ["build", "dist"]:
        p = ROOT / d
        if p.exists():
            shutil.rmtree(p)

    # PyInstaller 命令
    args = [
        "pyinstaller",
        "--name=TodoExtractor",
        "--windowed",          # 无控制台窗口
        "--onefile",           # 单文件 exe
        "--clean",
        "--noconfirm",
        "--add-data", f"{ROOT / 'engine'}{os.pathsep}engine",
        "--add-data", f"{ROOT / 'adapters'}{os.pathsep}adapters",
        "--add-data", f"{ROOT / 'gui'}{os.pathsep}gui",
        "--hidden-import", "PySide6.QtCore",
        "--hidden-import", "PySide6.QtWidgets",
        "--hidden-import", "PySide6.QtGui",
        "--icon", str(ROOT / "resources" / "icon.ico") if (ROOT / "resources" / "icon.ico").exists() else "",
        str(ROOT / "main.py"),
    ]

    # 过滤空参数
    args = [a for a in args if a]

    os.chdir(str(ROOT))
    print("正在打包… 这可能需要几分钟")
    import subprocess
    result = subprocess.run(args)
    if result.returncode == 0:
        print(f"\n✅ 打包成功！")
        print(f"   输出: {ROOT / 'dist' / 'TodoExtractor.exe'}")
        print(f"   大小: {(ROOT / 'dist' / 'TodoExtractor.exe').stat().st_size / 1024 / 1024:.1f} MB")
    else:
        print(f"\n❌ 打包失败，请检查错误信息")


if __name__ == "__main__":
    build()
