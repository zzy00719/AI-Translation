"""
PyInstaller 打包脚本。
生成版本化的独立 .exe 文件。
使用方法: python build.py
"""

import os
import shutil
import sys

# 读取版本号
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from version import __version__

APP_NAME = "AI-Translation"
MAIN_SCRIPT = "main.py"
ICON_PATH = os.path.join("resources", "icon.ico")
DATA_DIR = "data"

# 带版本号的产物名
EXE_NAME = f"{APP_NAME}-v{__version__}"
EXE_FILENAME = f"{EXE_NAME}.exe"


def build():
    """执行 PyInstaller 打包。"""
    cmd_parts = [
        "pyinstaller",
        f'--name="{EXE_NAME}"',
        "--windowed",
        "--onefile",
        "--clean",
        "--noconfirm",
    ]

    if os.path.exists(ICON_PATH):
        cmd_parts.append(f'--icon="{ICON_PATH}"')

    if os.path.exists(DATA_DIR):
        sep = ";" if sys.platform == "win32" else ":"
        cmd_parts.append(f'--add-data="{DATA_DIR}{sep}{DATA_DIR}"')

    cmd_parts.append("--hidden-import=PySide6.QtCore")
    cmd_parts.append("--hidden-import=PySide6.QtGui")
    cmd_parts.append("--hidden-import=PySide6.QtWidgets")
    cmd_parts.append(MAIN_SCRIPT)

    cmd = " ".join(cmd_parts)

    print(f"Building {EXE_FILENAME}...")
    print(f"Version: {__version__}")
    print(f"Command: {cmd}")
    print("-" * 60)

    ret = os.system(cmd)

    if ret == 0:
        exe_path = os.path.join("dist", EXE_FILENAME)
        if os.path.exists(exe_path):
            size_mb = os.path.getsize(exe_path) / (1024 * 1024)
            print("-" * 60)
            print(f"Build successful!")
            print(f"Output: {os.path.abspath(exe_path)}")
            print(f"Size: {size_mb:.1f} MB")
            print()

            # 同时复制一份不包含版本号的，方便 Release
            simple_exe = os.path.join("dist", f"{APP_NAME}.exe")
            shutil.copy2(exe_path, simple_exe)
            print(f"Copied: {os.path.abspath(simple_exe)}")
            print()
            print("To create a Release, upload the versioned .exe to GitHub Releases.")
        else:
            print("Build failed: .exe not found in dist/")
    else:
        print(f"PyInstaller exited with code {ret}")


if __name__ == "__main__":
    build()
