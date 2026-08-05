"""屏幕实时翻译的无网络测试。"""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QByteArray, QEventLoop, QMimeData, QPoint, QTimer
from PySide6.QtWidgets import QApplication

import src.core.global_selection as selection_module
from src.core.global_selection import SelectionTextCapture
from src.ui import main_window as main_window_module
from src.ui.main_window import MainWindow, _detect_translation_direction
from src.ui.translation_popup import TranslationPopup


class _FakeClipboard:
    def __init__(self):
        self._mime_data = QMimeData()

    def mimeData(self):
        return self._mime_data

    def setMimeData(self, mime_data):
        self._mime_data = mime_data

    def text(self):
        return self._mime_data.text()

    def clear(self):
        self._mime_data = QMimeData()


class LanguageDirectionTests(unittest.TestCase):
    def test_english_text_translates_to_chinese(self):
        self.assertEqual(
            _detect_translation_direction("The closed-loop system is stable."),
            "en2zh",
        )

    def test_chinese_text_translates_to_english(self):
        self.assertEqual(
            _detect_translation_direction("该闭环系统保持稳定。"),
            "zh2en",
        )

    def test_chinese_with_technical_english_stays_chinese_source(self):
        self.assertEqual(
            _detect_translation_direction("该系统使用 PID controller 保持稳定。"),
            "zh2en",
        )


class ClipboardCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_capture_restores_all_clipboard_formats(self):
        clipboard = _FakeClipboard()
        original = QMimeData()
        original.setText("original clipboard")
        original.setData("application/x-test", QByteArray(b"raw-data"))
        clipboard.setMimeData(original)

        capture = SelectionTextCapture()
        capture._clipboard = clipboard
        captured = []
        capture.text_captured.connect(lambda text, _point: captured.append(text))

        original_send_copy = selection_module.send_copy_shortcut

        def fake_send_copy():
            copied = QMimeData()
            copied.setText("selected sentence")
            clipboard.setMimeData(copied)
            return True

        selection_module.send_copy_shortcut = fake_send_copy
        try:
            event_loop = QEventLoop()
            capture.text_captured.connect(lambda *_args: event_loop.quit())
            QTimer.singleShot(1500, event_loop.quit)
            capture.begin_capture(50, 60)
            event_loop.exec()
        finally:
            selection_module.send_copy_shortcut = original_send_copy
            capture.abort()

        self.assertEqual(captured, ["selected sentence"])
        self.assertEqual(clipboard.text(), "original clipboard")
        self.assertEqual(
            bytes(clipboard.mimeData().data("application/x-test")), b"raw-data"
        )


class PopupLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_popup_stays_visible_without_timeout(self):
        popup = TranslationPopup()
        popup.show_loading(QPoint(100, 100), "en2zh")
        popup.show_translation("测试译文")

        event_loop = QEventLoop()
        QTimer.singleShot(250, event_loop.quit)
        event_loop.exec()

        self.assertTrue(popup.isVisible())
        popup.close()

    def test_popup_is_positioned_outside_selected_text(self):
        popup = TranslationPopup()
        anchor = QPoint(240, 180)
        selection_top = 160
        selection_bottom = 200
        popup.set_selection_vertical_bounds(selection_top, selection_bottom)
        popup.show_loading(anchor, "en2zh")
        self.app.processEvents()

        popup_geometry = popup.geometry()
        is_below = popup_geometry.top() > selection_bottom
        is_above = popup_geometry.bottom() < selection_top
        self.assertTrue(is_below or is_above)
        self.assertLessEqual(abs(popup_geometry.left() - anchor.x()), 2)
        popup.close()

    def test_only_click_outside_popup_cancels_selection(self):
        original_has_api_key = main_window_module.has_api_key
        original_cursor = main_window_module.QCursor
        main_window_module.has_api_key = lambda: True

        class FakeCursor:
            position = QPoint()

            @classmethod
            def pos(cls):
                return QPoint(cls.position)

        main_window_module.QCursor = FakeCursor
        try:
            window = MainWindow()
            checkbox = window.translate_widget.screen_translation_checkbox
            checkbox.blockSignals(True)
            checkbox.setChecked(True)
            checkbox.blockSignals(False)

            popup = window._translation_popup
            popup.show_loading(QPoint(200, 200), "en2zh")
            popup.show_translation("测试译文")
            self.app.processEvents()

            inside = popup.geometry().center()
            FakeCursor.position = inside
            window._on_global_pointer_click(inside.x(), inside.y())
            self.assertTrue(popup.isVisible())

            outside = QPoint(popup.geometry().right() + 100, popup.geometry().bottom())
            FakeCursor.position = outside
            window._on_global_pointer_click(outside.x(), outside.y())
            self.assertFalse(popup.isVisible())

            checkbox.blockSignals(True)
            checkbox.setChecked(False)
            checkbox.blockSignals(False)
            window.close()
        finally:
            main_window_module.has_api_key = original_has_api_key
            main_window_module.QCursor = original_cursor


if __name__ == "__main__":
    unittest.main()
