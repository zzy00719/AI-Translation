"""Windows 全局拖选监听与选中文字捕获。

通过低级鼠标钩子检测任意应用中的拖选动作，再短暂使用剪贴板读取
选中文字。捕获前会备份全部 MIME 数据，完成后立即恢复，尽量不干扰
用户原有的剪贴板内容。
"""

from __future__ import annotations

import ctypes
import math
import os
import sys
import time
import uuid
from ctypes import wintypes

from PySide6.QtCore import QByteArray, QMimeData, QObject, QPoint, QThread, QTimer, Signal
from PySide6.QtWidgets import QApplication


IS_WINDOWS = sys.platform == "win32"

WH_MOUSE_LL = 14
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_QUIT = 0x0012

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
VK_CONTROL = 0x11
VK_C = 0x43


if IS_WINDOWS:
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _LRESULT = ctypes.c_ssize_t
    _ULONG_PTR = wintypes.WPARAM

    class _MSLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [
            ("pt", wintypes.POINT),
            ("mouseData", wintypes.DWORD),
            ("flags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", _ULONG_PTR),
        ]

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", _ULONG_PTR),
        ]

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", _ULONG_PTR),
        ]

    class _HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD),
            ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD),
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [
            ("mi", _MOUSEINPUT),
            ("ki", _KEYBDINPUT),
            ("hi", _HARDWAREINPUT),
        ]

    class _INPUT(ctypes.Structure):
        _anonymous_ = ("data",)
        _fields_ = [("type", wintypes.DWORD), ("data", _INPUT_UNION)]

    _HOOK_PROC = ctypes.WINFUNCTYPE(
        _LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
    )

    _user32.SetWindowsHookExW.argtypes = [
        ctypes.c_int,
        _HOOK_PROC,
        wintypes.HINSTANCE,
        wintypes.DWORD,
    ]
    _user32.SetWindowsHookExW.restype = ctypes.c_void_p
    _user32.CallNextHookEx.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        wintypes.WPARAM,
        wintypes.LPARAM,
    ]
    _user32.CallNextHookEx.restype = _LRESULT
    _user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
    _user32.UnhookWindowsHookEx.restype = wintypes.BOOL
    _user32.GetMessageW.argtypes = [
        ctypes.POINTER(wintypes.MSG),
        wintypes.HWND,
        wintypes.UINT,
        wintypes.UINT,
    ]
    _user32.GetMessageW.restype = wintypes.BOOL
    _user32.PostThreadMessageW.argtypes = [
        wintypes.DWORD,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
    ]
    _user32.PostThreadMessageW.restype = wintypes.BOOL
    _user32.SendInput.argtypes = [
        wintypes.UINT,
        ctypes.POINTER(_INPUT),
        ctypes.c_int,
    ]
    _user32.SendInput.restype = wintypes.UINT
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(wintypes.DWORD),
    ]
    _user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    _kernel32.GetCurrentThreadId.restype = wintypes.DWORD


class GlobalMouseSelectionMonitor(QThread):
    """在后台线程安装 Windows 全局鼠标钩子。"""

    selection_started = Signal(int, int)
    selection_gesture = Signal(int, int)
    pointer_clicked = Signal(int, int)
    monitor_error = Signal(str)

    def __init__(self, parent: QObject | None = None, drag_threshold: int = 5):
        super().__init__(parent)
        self._drag_threshold = drag_threshold
        self._thread_id = 0
        self._hook = None
        self._hook_proc = None
        self._down_position: tuple[int, int] | None = None
        self._down_time = 0.0

    def run(self):
        if not IS_WINDOWS:
            self.monitor_error.emit("屏幕实时翻译目前仅支持 Windows。")
            return

        self._thread_id = int(_kernel32.GetCurrentThreadId())
        self._hook_proc = _HOOK_PROC(self._mouse_callback)
        self._hook = _user32.SetWindowsHookExW(
            WH_MOUSE_LL, self._hook_proc, None, 0
        )
        if not self._hook:
            error_code = ctypes.get_last_error()
            self.monitor_error.emit(f"无法启动全局鼠标监听（错误 {error_code}）。")
            self._thread_id = 0
            return

        message = wintypes.MSG()
        try:
            while _user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                pass
        finally:
            if self._hook:
                _user32.UnhookWindowsHookEx(self._hook)
            self._hook = None
            self._hook_proc = None
            self._thread_id = 0

    def _mouse_callback(self, code: int, wparam: int, lparam: int) -> int:
        try:
            if code >= 0:
                info = ctypes.cast(
                    lparam, ctypes.POINTER(_MSLLHOOKSTRUCT)
                ).contents
                point = (int(info.pt.x), int(info.pt.y))

                if wparam == WM_LBUTTONDOWN:
                    self._down_position = point
                    self._down_time = time.monotonic()
                    self.selection_started.emit(point[0], point[1])
                elif wparam == WM_LBUTTONUP and self._down_position is not None:
                    start = self._down_position
                    elapsed = time.monotonic() - self._down_time
                    self._down_position = None
                    distance = math.hypot(point[0] - start[0], point[1] - start[1])
                    if distance >= self._drag_threshold and elapsed >= 0.03:
                        self.selection_gesture.emit(point[0], point[1])
                    else:
                        self.pointer_clicked.emit(point[0], point[1])
        except Exception:
            # 钩子回调中绝不能让 Python 异常越过 Win32 回调边界。
            pass

        return int(_user32.CallNextHookEx(self._hook, code, wparam, lparam))

    def stop_monitoring(self):
        """请求消息循环退出；可以从 Qt 主线程安全调用。"""
        if IS_WINDOWS and self._thread_id:
            _user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)


def send_copy_shortcut() -> bool:
    """通过 Win32 SendInput 向当前前台应用发送 Ctrl+C。"""
    if not IS_WINDOWS:
        return False

    def key_input(key: int, flags: int = 0) -> _INPUT:
        return _INPUT(
            type=INPUT_KEYBOARD,
            ki=_KEYBDINPUT(
                wVk=key,
                wScan=0,
                dwFlags=flags,
                time=0,
                dwExtraInfo=0,
            ),
        )

    inputs = (_INPUT * 4)(
        key_input(VK_CONTROL),
        key_input(VK_C),
        key_input(VK_C, KEYEVENTF_KEYUP),
        key_input(VK_CONTROL, KEYEVENTF_KEYUP),
    )
    sent = _user32.SendInput(len(inputs), inputs, ctypes.sizeof(_INPUT))
    return sent == len(inputs)


def is_current_process_foreground() -> bool:
    """当前前台窗口是否属于本进程。"""
    if not IS_WINDOWS:
        return QApplication.activeWindow() is not None
    window = _user32.GetForegroundWindow()
    if not window:
        return False
    process_id = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(window, ctypes.byref(process_id))
    return process_id.value == os.getpid()


class SelectionTextCapture(QObject):
    """使用剪贴板捕获选中文字，并恢复捕获前的全部 MIME 数据。"""

    text_captured = Signal(str, object)  # text, QPoint
    capture_error = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._clipboard = QApplication.clipboard()
        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(40)
        self._poll_timer.timeout.connect(self._poll_clipboard)
        self._generation = 0
        self._deadline = 0.0
        self._sentinel = ""
        self._backup: dict[str, bytes] | None = None
        self._anchor = QPoint()

    def begin_capture(self, x: int, y: int):
        """鼠标拖选结束后稍作等待，再请求目标应用复制选区。"""
        self.abort()
        generation = self._generation
        self._anchor = QPoint(x, y)
        QTimer.singleShot(150, lambda: self._start_copy(generation))

    def _start_copy(self, generation: int):
        if generation != self._generation:
            return

        try:
            self._backup = self._snapshot_clipboard()
            self._sentinel = f"__AI_TRANSLATION_{uuid.uuid4().hex}__"
            sentinel_mime = QMimeData()
            sentinel_mime.setText(self._sentinel)
            self._clipboard.setMimeData(sentinel_mime)

            if not send_copy_shortcut():
                self._restore_clipboard()
                self.capture_error.emit("无法向当前应用发送复制快捷键。")
                return

            self._deadline = time.monotonic() + 0.9
            self._poll_timer.start()
        except Exception as exc:
            self._restore_clipboard()
            self.capture_error.emit(f"读取选中文字失败：{exc}")

    def _poll_clipboard(self):
        text = self._clipboard.text()
        if text and text != self._sentinel:
            captured = text.strip()
            anchor = QPoint(self._anchor)
            self._poll_timer.stop()
            self._restore_clipboard()
            if captured:
                self.text_captured.emit(captured, anchor)
            return

        if time.monotonic() >= self._deadline:
            self._poll_timer.stop()
            self._restore_clipboard()

    def _snapshot_clipboard(self) -> dict[str, bytes]:
        mime_data = self._clipboard.mimeData()
        return {
            mime_type: bytes(mime_data.data(mime_type))
            for mime_type in mime_data.formats()
        }

    def _restore_clipboard(self):
        if self._backup is None:
            return

        backup = self._backup
        self._backup = None
        if not backup:
            self._clipboard.clear()
            return

        mime_data = QMimeData()
        for mime_type, data in backup.items():
            mime_data.setData(mime_type, QByteArray(data))
        self._clipboard.setMimeData(mime_data)

    def abort(self):
        """中止当前捕获并恢复剪贴板。"""
        self._generation += 1
        self._poll_timer.stop()
        self._restore_clipboard()
