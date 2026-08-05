"""
主窗口。
整合翻译面板、术语库对话框、设置对话框，管理全局状态。
新增：单词悬停多义项查询（WordMeaningWorker）。
"""

import os
import shutil
import sys

from PySide6.QtCore import QPoint, Qt, QThread, Signal
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (
    QMainWindow,
    QMenuBar,
    QMenu,
    QMessageBox,
    QStatusBar,
    QWidget,
    QVBoxLayout,
)

from src.core.deepseek_client import DeepSeekClient
from src.core.global_selection import (
    GlobalMouseSelectionMonitor,
    SelectionTextCapture,
    is_current_process_foreground,
)
from src.core.translator import TranslationResult, Translator
from src.models.config_manager import ConfigManager
from src.models.glossary_manager import GlossaryManager
from src.ui.glossary_dialog import GlossaryDialog, AddEditEntryDialog
from src.ui.settings_dialog import SettingsDialog
from src.ui.styles import APP_STYLESHEET
from src.ui.translation_popup import TranslationPopup
from src.ui.translate_widget import TranslateWidget
from src.utils.credential_store import get_api_key, has_api_key


def _get_data_dir() -> str:
    """获取 data 目录路径（兼容开发模式和 PyInstaller 打包模式）。"""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    data_dir = os.path.join(base, "data")
    os.makedirs(data_dir, exist_ok=True)

    # 单文件程序首次启动时，将 PyInstaller 内嵌的默认术语库复制到
    # EXE 旁的可写 data 目录；已有用户术语库绝不会被覆盖。
    if getattr(sys, "frozen", False):
        glossary_path = os.path.join(data_dir, "glossary.json")
        bundle_dir = getattr(sys, "_MEIPASS", "")
        bundled_glossary = os.path.join(bundle_dir, "data", "glossary.json")
        if not os.path.exists(glossary_path) and os.path.exists(bundled_glossary):
            shutil.copy2(bundled_glossary, glossary_path)

    return data_dir


# ---- 查多义项提示词 ----

_WORD_MEANING_SYSTEM = """You are a professional translator specializing in Control Theory and Robotics.
The user will give you a single word or short phrase.
List ALL possible translations/meanings of this word in the target language, especially those relevant to Control Theory, Robotics, Automation, and general technical contexts.

Output format (plain text, one per line):
- Meaning1 (context/domain hint)
- Meaning2 (context/domain hint)
- Meaning3 (context/domain hint)

Keep it concise. Output ONLY the list, no introduction or explanation."""


class TranslateWorker(QThread):
    """后台翻译工作线程。"""

    finished = Signal(object)
    error = Signal(str)

    def __init__(self, translator: Translator, text: str, direction: str):
        super().__init__()
        self._translator = translator
        self._text = text
        self._direction = direction

    def run(self):
        try:
            result = self._translator.translate(self._text, self._direction)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class WordMeaningWorker(QThread):
    """后台查多义项工作线程。"""

    finished = Signal(str, str)  # (word, meanings_text)
    error = Signal(str, str)     # (word, error_message)

    def __init__(
        self,
        word: str,
        direction: str,
        api_key: str,
        base_url: str,
        model: str,
    ):
        super().__init__()
        self._word = word
        self._direction = direction
        self._api_key = api_key
        self._base_url = base_url
        self._model = model

    def run(self):
        try:
            # 确定源语言和目标语言
            if self._direction == "zh2en":
                source_lang = "Chinese"
                target_lang = "English"
            else:
                source_lang = "English"
                target_lang = "Chinese"

            client = DeepSeekClient(
                api_key=self._api_key,
                base_url=self._base_url,
                model=self._model,
                temperature=0.2,
                max_tokens=512,
            )

            user_msg = f"Word: {self._word}\nSource language: {source_lang}\nTarget language: {target_lang}"

            response_text, _ = client.chat(
                system_prompt=_WORD_MEANING_SYSTEM,
                user_message=user_msg,
            )
            self.finished.emit(self._word, response_text)
        except Exception as e:
            self.error.emit(self._word, str(e))


class ScreenTranslateWorker(QThread):
    """独立执行屏幕选区翻译，并携带请求编号防止结果串台。"""

    result_ready = Signal(int, object)
    failed = Signal(int, str)

    def __init__(
        self,
        request_id: int,
        translator: Translator,
        text: str,
        direction: str,
    ):
        super().__init__()
        self._request_id = request_id
        self._translator = translator
        self._text = text
        self._direction = direction

    def run(self):
        try:
            result = self._translator.translate(self._text, self._direction)
            self.result_ready.emit(self._request_id, result)
        except Exception as exc:
            self.failed.emit(self._request_id, str(exc))


def _detect_translation_direction(text: str) -> str:
    """根据中英文字符占比自动选择屏幕翻译方向。"""
    chinese_count = sum("\u4e00" <= char <= "\u9fff" for char in text)
    latin_count = sum(
        ("a" <= char.lower() <= "z") for char in text if char.isascii()
    )
    language_chars = chinese_count + latin_count
    if chinese_count and (
        language_chars == 0 or chinese_count / language_chars >= 0.2
    ):
        return "zh2en"
    return "en2zh"


class MainWindow(QMainWindow):
    """应用主窗口。"""

    def __init__(self):
        super().__init__()

        data_dir = _get_data_dir()
        glossary_path = os.path.join(data_dir, "glossary.json")

        self._config = ConfigManager()
        self._glossary = GlossaryManager(glossary_path)

        if not has_api_key():
            self._prompt_first_time_setup()

        self._word_meaning_worker: WordMeaningWorker | None = None
        self._screen_monitor: GlobalMouseSelectionMonitor | None = None
        self._selection_capture = SelectionTextCapture(self)
        self._translation_popup = TranslationPopup()
        self._screen_request_id = 0
        self._screen_workers: dict[int, ScreenTranslateWorker] = {}
        self._screen_request_keys: dict[int, tuple[str, str]] = {}
        self._screen_cache: dict[tuple[str, str], TranslationResult] = {}
        self._screen_selection_start: QPoint | None = None
        self._screen_selection_bounds: tuple[int, int] | None = None

        self._setup_ui()
        self._connect_signals()

    def _prompt_first_time_setup(self):
        self._first_run = True
        self._needs_setup = True

    def _setup_ui(self):
        """构建主窗口 UI。"""
        self.setWindowTitle("AI-Translation")
        self.setMinimumSize(500, 350)
        self.resize(1100, 700)

        self.setStyleSheet(APP_STYLESHEET)
        self._setup_menu_bar()

        central = QWidget()
        central_layout = QVBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)

        self.translate_widget = TranslateWidget()
        central_layout.addWidget(self.translate_widget)

        self.setCentralWidget(central)
        self._setup_status_bar()

        geometry = self._config.window_geometry
        if geometry:
            self.restoreGeometry(geometry)
        state = self._config.window_state
        if state:
            self.restoreState(state)

    def _setup_menu_bar(self):
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("File")
        file_menu.addAction("Settings...", self._open_settings)
        file_menu.addAction("Glossary...", self._open_glossary)
        file_menu.addSeparator()
        file_menu.addAction("Exit", self.close, Qt.Modifier.CTRL | Qt.Key.Key_Q)

        help_menu = menu_bar.addMenu("Help")
        help_menu.addAction("About...", self._show_about)

    def _setup_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_model = "deepseek-chat"
        self._update_status("Ready")

    def _update_status(self, message: str):
        self.status_bar.showMessage(
            f"{message} | Model: {self.status_model} | Glossary: {self._glossary.count} terms"
        )

    def _connect_signals(self):
        self.translate_widget.translate_requested.connect(self._handle_translate)
        self.translate_widget.add_to_glossary_requested.connect(self._handle_add_to_glossary)
        self.translate_widget.status_message.connect(self._update_status)
        self.translate_widget.word_lookup_requested.connect(self._handle_word_lookup)
        self.translate_widget.screen_translation_toggled.connect(
            self._set_screen_translation_enabled
        )

        self.translate_widget.settings_btn.clicked.connect(self._open_settings)
        self.translate_widget.glossary_btn.clicked.connect(self._open_glossary)

        self._selection_capture.text_captured.connect(
            self._on_screen_text_captured
        )
        self._selection_capture.capture_error.connect(
            lambda message: self._update_status(message)
        )

    def _get_translator(self) -> Translator:
        api_key = get_api_key()
        client = DeepSeekClient(
            api_key=api_key,
            base_url=self._config.api_base_url,
            model=self._config.model,
            temperature=self._config.temperature,
        )
        return Translator(client, self._glossary)

    # ---- 翻译 ----

    def _handle_translate(self, text: str, direction: str):
        try:
            translator = self._get_translator()
        except Exception as e:
            self.translate_widget.set_translation_error(f"Init error: {e}")
            return

        self._worker = TranslateWorker(translator, text, direction)
        self._worker.finished.connect(self._on_translation_done)
        self._worker.error.connect(self._on_translation_error)
        self._worker.start()

    def _on_translation_done(self, result: TranslationResult):
        self.translate_widget.set_translation_result(result.translated_text)
        self.status_model = result.usage.get("model", self._config.model)
        msg = (
            f"Done - Matched terms: {result.matched_terms_count} - "
            f"Tokens: {result.usage.get('total_tokens', 0)}"
        )
        self._update_status(msg)

    def _on_translation_error(self, error_msg: str):
        self.translate_widget.set_translation_error(error_msg)
        self._update_status(f"Translation failed: {error_msg}")

    # ---- 单词悬停多义项 ----

    def _handle_word_lookup(self, word: str, direction: str):
        """处理选中查词请求：启动后台 Worker 查询 API。"""
        api_key = get_api_key()
        if not api_key:
            self.translate_widget.show_word_tooltip(
                word, "[No API Key configured]"
            )
            return

        # 取消上一次未完成的查询
        if self._word_meaning_worker and self._word_meaning_worker.isRunning():
            self._word_meaning_worker.terminate()
            self._word_meaning_worker = None

        self.translate_widget.show_word_tooltip(word, "Loading...")

        self._word_meaning_worker = WordMeaningWorker(
            word=word,
            direction=direction,
            api_key=api_key,
            base_url=self._config.api_base_url,
            model=self._config.model,
        )
        self._word_meaning_worker.finished.connect(self._on_word_meaning_done)
        self._word_meaning_worker.error.connect(self._on_word_meaning_error)
        self._word_meaning_worker.start()

    def _on_word_meaning_done(self, word: str, meanings: str):
        """查词完成，在原文区显示 Tooltip。"""
        self.translate_widget.show_word_tooltip(word, meanings)

    def _on_word_meaning_error(self, word: str, error_msg: str):
        """查词失败。"""
        self.translate_widget.show_word_tooltip(word, f"[Error: {error_msg}]")

    # ---- 屏幕实时翻译 ----

    def _set_screen_translation_enabled(self, enabled: bool):
        """启动或停止全局拖选监听。"""
        if enabled:
            if not has_api_key():
                self.translate_widget.screen_translation_checkbox.setChecked(False)
                QMessageBox.warning(
                    self,
                    "缺少 API Key",
                    "请先在设置中配置 DeepSeek API Key，再开启屏幕实时翻译。",
                )
                return

            if self._screen_monitor and self._screen_monitor.isRunning():
                return

            monitor = GlobalMouseSelectionMonitor(self)
            monitor.selection_started.connect(self._on_global_selection_started)
            monitor.selection_gesture.connect(self._on_global_selection_gesture)
            monitor.pointer_clicked.connect(self._on_global_pointer_click)
            monitor.monitor_error.connect(self._on_screen_monitor_error)
            monitor.finished.connect(monitor.deleteLater)
            self._screen_monitor = monitor
            monitor.start()
            self._update_status("屏幕实时翻译已开启 - 拖选任意文字即可翻译")
            return

        self._screen_request_id += 1
        self._selection_capture.abort()
        self._translation_popup.hide()
        self._translation_popup.clear_selection_vertical_bounds()
        self._screen_selection_start = None
        self._screen_selection_bounds = None
        monitor = self._screen_monitor
        self._screen_monitor = None
        if monitor:
            monitor.stop_monitoring()
            monitor.wait(1000)
        self._update_status("屏幕实时翻译已关闭")

    def _on_screen_monitor_error(self, message: str):
        self._screen_monitor = None
        self.translate_widget.screen_translation_checkbox.setChecked(False)
        QMessageBox.warning(self, "屏幕实时翻译", message)
        self._update_status(message)

    def _on_global_selection_started(self, x: int, y: int):
        """记录 Qt 逻辑坐标中的拖选起点，用于让弹窗避开完整选区。"""
        del x, y
        if (
            self.translate_widget.screen_translation_checkbox.isChecked()
            and not is_current_process_foreground()
        ):
            self._screen_selection_start = QCursor.pos()
        else:
            self._screen_selection_start = None

    def _on_global_selection_gesture(self, x: int, y: int):
        del x, y  # Win32 钩子坐标可能是物理像素；统一改用 Qt 逻辑坐标。
        # 在本软件内部选词时沿用原有查词行为，不重复触发屏幕翻译。
        if is_current_process_foreground():
            return
        if self.translate_widget.screen_translation_checkbox.isChecked():
            cursor_position = QCursor.pos()
            start_position = self._screen_selection_start or cursor_position
            # 鼠标坐标通常位于文字行中部；上下各扩展 16px 近似覆盖字形高度。
            self._screen_selection_bounds = (
                min(start_position.y(), cursor_position.y()) - 16,
                max(start_position.y(), cursor_position.y()) + 16,
            )
            self._selection_capture.begin_capture(
                cursor_position.x(), cursor_position.y()
            )

    def _on_global_pointer_click(self, x: int, y: int):
        """单击弹窗外部意味着原选区被取消，立即关闭悬浮译文。"""
        del x, y  # 与弹窗 geometry 使用同一套 Qt 逻辑坐标。
        if not self.translate_widget.screen_translation_checkbox.isChecked():
            return
        cursor_position = QCursor.pos()
        if (
            self._translation_popup.isVisible()
            and self._translation_popup.geometry().contains(cursor_position)
        ):
            return

        self._screen_request_id += 1
        self._selection_capture.abort()
        self._translation_popup.hide()
        self._translation_popup.clear_selection_vertical_bounds()
        self._screen_selection_start = None
        self._screen_selection_bounds = None

    def _on_screen_text_captured(self, text: str, anchor: QPoint):
        text = text.strip()
        if len(text) < 2:
            return
        if self._screen_selection_bounds is not None:
            self._translation_popup.set_selection_vertical_bounds(
                *self._screen_selection_bounds
            )
        else:
            self._translation_popup.clear_selection_vertical_bounds()
        if len(text) > 20000:
            self._translation_popup.show_loading(anchor, "en2zh")
            self._translation_popup.show_error(
                "选中文字超过 20,000 个字符，请缩小选区后重试。"
            )
            return

        direction = _detect_translation_direction(text)
        request_key = (text, direction)
        self._screen_request_id += 1
        request_id = self._screen_request_id
        self._translation_popup.show_loading(anchor, direction)

        cached = self._screen_cache.get(request_key)
        if cached is not None:
            self._translation_popup.show_translation(
                cached.translated_text, cached.matched_terms_count
            )
            self._update_status("屏幕翻译完成（缓存）")
            return

        try:
            translator = self._get_translator()
        except Exception as exc:
            self._translation_popup.show_error(f"初始化翻译失败：{exc}")
            return

        worker = ScreenTranslateWorker(
            request_id=request_id,
            translator=translator,
            text=text,
            direction=direction,
        )
        self._screen_workers[request_id] = worker
        self._screen_request_keys[request_id] = request_key
        worker.result_ready.connect(self._on_screen_translation_done)
        worker.failed.connect(self._on_screen_translation_error)
        worker.finished.connect(
            lambda request_id=request_id: self._cleanup_screen_worker(request_id)
        )
        worker.start()

    def _on_screen_translation_done(
        self, request_id: int, result: TranslationResult
    ):
        request_key = self._screen_request_keys.get(request_id)
        if request_key is not None:
            self._screen_cache[request_key] = result
            if len(self._screen_cache) > 50:
                oldest_key = next(iter(self._screen_cache))
                self._screen_cache.pop(oldest_key, None)

        if (
            request_id != self._screen_request_id
            or not self.translate_widget.screen_translation_checkbox.isChecked()
        ):
            return

        self._translation_popup.show_translation(
            result.translated_text, result.matched_terms_count
        )
        self.status_model = result.usage.get("model", self._config.model)
        self._update_status(
            f"屏幕翻译完成 - Tokens: {result.usage.get('total_tokens', 0)}"
        )

    def _on_screen_translation_error(self, request_id: int, message: str):
        if (
            request_id != self._screen_request_id
            or not self.translate_widget.screen_translation_checkbox.isChecked()
        ):
            return
        self._translation_popup.show_error(message)
        self._update_status(f"屏幕翻译失败: {message}")

    def _cleanup_screen_worker(self, request_id: int):
        worker = self._screen_workers.pop(request_id, None)
        self._screen_request_keys.pop(request_id, None)
        if worker:
            worker.deleteLater()

    # ---- 术语库 ----

    def _open_glossary(self):
        dialog = GlossaryDialog(self._glossary, self)
        dialog.exec()
        self._screen_cache.clear()
        self._update_status("Glossary updated")

    def _handle_add_to_glossary(self, source_term: str, target_term: str):
        direction = self.translate_widget.direction
        if direction == "zh2en":
            self._open_add_term_dialog(
                source_term=source_term,
                target_term=target_term if target_term else "",
            )
        else:
            self._open_add_term_dialog(
                source_term=source_term if source_term else "",
                target_term=target_term,
            )

    def _open_add_term_dialog(self, source_term: str = "", target_term: str = ""):
        dialog = AddEditEntryDialog(self)
        if source_term:
            dialog.source_input.setText(source_term)
        if target_term:
            dialog.target_input.setText(target_term)

        if dialog.exec() == AddEditEntryDialog.DialogCode.Accepted and dialog.result_entry:
            r = dialog.result_entry
            self._glossary.add_entry(
                source_term=r["source_term"],
                target_term=r["target_term"],
                domain=r["domain"],
                notes=r["notes"],
            )
            self._update_status(f"Term added: {r['source_term']} -> {r['target_term']}")

    # ---- 设置 ----

    def _open_settings(self):
        dialog = SettingsDialog(self._config, self)
        dialog.exec()
        self._screen_cache.clear()
        self.status_model = self._config.model
        self._update_status("Settings updated")

    # ---- 关于 ----

    def _show_about(self):
        QMessageBox.about(
            self,
            "About AI-Translation",
            "<h3>AI-Translation</h3>"
            "<p>Professional AI translation tool powered by DeepSeek.</p>"
            "<p><b>Domain:</b> Control Theory, Robotics, Automation</p>"
            "<p><b>Features:</b> CN-EN bidirectional · Custom Glossary · CSV Import/Export "
            "· Screen Selection Translation · Word Hover Meanings</p>"
            "<hr>"
            "<p style='color: #716b62;'>PySide6 + DeepSeek API</p>",
        )

    # ---- 窗口事件 ----

    def showEvent(self, event):
        super().showEvent(event)
        if getattr(self, "_needs_setup", False):
            self._needs_setup = False
            reply = QMessageBox.question(
                self,
                "Welcome to AI-Translation",
                "First time setup: configure your DeepSeek API Key.\n\n"
                "Get your API Key at https://platform.deepseek.com/\n\n"
                "Proceed to settings?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._open_settings()

    def closeEvent(self, event):
        self._selection_capture.abort()
        if self._screen_monitor:
            self._screen_monitor.stop_monitoring()
            self._screen_monitor.wait(1000)
            self._screen_monitor = None
        self._translation_popup.close()

        # 网络请求不能被 OpenAI SDK 立即取消；退出时短暂等待后结束残留线程。
        for worker in list(self._screen_workers.values()):
            if worker.isRunning() and not worker.wait(500):
                worker.terminate()
                worker.wait(500)

        self._config.window_geometry = self.saveGeometry()
        self._config.window_state = self.saveState()
        super().closeEvent(event)
