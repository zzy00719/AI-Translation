"""
主窗口。
整合翻译面板、术语库对话框、设置对话框，管理全局状态。
新增：单词悬停多义项查询（WordMeaningWorker）。
"""

import os
import sys

from PySide6.QtCore import Qt, QThread, Signal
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
from src.core.translator import TranslationResult, Translator
from src.models.config_manager import ConfigManager
from src.models.glossary_manager import GlossaryManager
from src.ui.glossary_dialog import GlossaryDialog, AddEditEntryDialog
from src.ui.settings_dialog import SettingsDialog
from src.ui.styles import APP_STYLESHEET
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

        self.translate_widget.settings_btn.clicked.connect(self._open_settings)
        self.translate_widget.glossary_btn.clicked.connect(self._open_glossary)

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

    # ---- 术语库 ----

    def _open_glossary(self):
        dialog = GlossaryDialog(self._glossary, self)
        dialog.exec()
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
            "· Word Hover Meanings</p>"
            "<hr>"
            "<p style='color: #a6adc8;'>PySide6 + DeepSeek API</p>",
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
        self._config.window_geometry = self.saveGeometry()
        self._config.window_state = self.saveState()
        super().closeEvent(event)
