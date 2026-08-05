"""
翻译面板 Widget。
输入文本自动翻译 + 选中原文词语自动显示多义项。
"""

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QRadioButton,
    QSplitter,
    QTextEdit,
    QToolTip,
    QVBoxLayout,
    QWidget,
)


class TranslateWidget(QWidget):
    """翻译面板主组件。"""

    # 信号
    translate_requested = Signal(str, str)          # (text, direction)
    add_to_glossary_requested = Signal(str, str)    # (source_term, target_term)
    status_message = Signal(str)
    word_lookup_requested = Signal(str, str)         # (word, direction)
    screen_translation_toggled = Signal(bool)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._direction = "en2zh"                    # 默认英→中
        self._last_looked_up = ""
        self._suppress_auto = False                  # 程序设文本时不触发自动翻译

        # 自动翻译防抖：输入停止 600ms 后自动翻译
        self._auto_translate_timer = QTimer(self)
        self._auto_translate_timer.setSingleShot(True)
        self._auto_translate_timer.setInterval(600)
        self._auto_translate_timer.timeout.connect(self._on_auto_translate)

        # 选中防抖：选中停止 400ms 后触发查词
        self._lookup_timer = QTimer(self)
        self._lookup_timer.setSingleShot(True)
        self._lookup_timer.setInterval(400)
        self._lookup_timer.timeout.connect(self._on_selection_stable)

        self._setup_ui()
        self._setup_shortcuts()
        self._setup_context_menu()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # ---- 标题行 ----
        title_layout = QHBoxLayout()
        title_label = QLabel("AI-Translation")
        title_label.setObjectName("titleLabel")
        title_layout.addWidget(title_label)
        title_layout.addStretch()

        direction_group = QHBoxLayout()
        direction_group.setSpacing(6)

        self.radio_zh2en = QRadioButton("中 -> 英")
        self.radio_en2zh = QRadioButton("英 -> 中")
        self.radio_en2zh.setChecked(True)

        self._dir_button_group = QButtonGroup(self)
        self._dir_button_group.addButton(self.radio_zh2en, 0)
        self._dir_button_group.addButton(self.radio_en2zh, 1)
        self._dir_button_group.buttonClicked.connect(self._on_direction_changed)

        direction_group.addWidget(self.radio_zh2en)
        direction_group.addWidget(self.radio_en2zh)

        self.screen_translation_checkbox = QCheckBox("屏幕实时翻译")
        self.screen_translation_checkbox.setToolTip(
            "开启后，在其他软件中用鼠标选中文字即可自动翻译。\n"
            "选中文字会发送到当前配置的 DeepSeek API。"
        )
        self.screen_translation_checkbox.toggled.connect(
            self.screen_translation_toggled.emit
        )

        self.settings_btn = QPushButton("设置")
        self.glossary_btn = QPushButton("术语库")

        direction_group.addSpacing(16)
        direction_group.addWidget(self.screen_translation_checkbox)
        direction_group.addSpacing(8)
        direction_group.addWidget(self.settings_btn)
        direction_group.addWidget(self.glossary_btn)

        title_layout.addLayout(direction_group)
        layout.addLayout(title_layout)

        sep = QFrame()
        sep.setObjectName("separator")
        sep.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep)

        # ---- 翻译区域 ----
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(2)
        splitter.setChildrenCollapsible(False)

        # 原文区
        input_panel = QWidget()
        input_layout = QVBoxLayout(input_panel)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(6)

        input_header = QHBoxLayout()
        input_label = QLabel("原文")
        input_label.setStyleSheet("font-weight: 600; font-size: 13px;")
        input_header.addWidget(input_label)
        input_header.addStretch()

        hint_label = QLabel("选中词语可查看多义项")
        hint_label.setStyleSheet("color: #716b62; font-size: 11px;")
        input_header.addWidget(hint_label)
        input_layout.addLayout(input_header)

        self.input_text = QTextEdit()
        self.input_text.setPlaceholderText("在此输入或粘贴英文文本，自动翻译...")
        self.input_text.setAcceptRichText(False)
        self.input_text.textChanged.connect(self._on_text_changed)
        self.input_text.selectionChanged.connect(self._on_selection_changed)
        input_layout.addWidget(self.input_text)

        input_btn_layout = QHBoxLayout()
        self.translate_btn = QPushButton("翻译 (Ctrl+Enter)")
        self.translate_btn.setObjectName("translateBtn")
        self.translate_btn.clicked.connect(self._on_translate)
        self.translate_btn.setMinimumHeight(38)
        input_btn_layout.addWidget(self.translate_btn)

        self.add_to_glossary_btn = QPushButton("选中术语 -> 存入术语库")
        self.add_to_glossary_btn.setObjectName("addToGlossaryBtn")
        self.add_to_glossary_btn.clicked.connect(self._on_add_to_glossary)
        self.add_to_glossary_btn.setEnabled(False)
        input_btn_layout.addWidget(self.add_to_glossary_btn)
        input_btn_layout.addStretch()
        input_layout.addLayout(input_btn_layout)

        splitter.addWidget(input_panel)

        # 译文区
        output_panel = QWidget()
        output_layout = QVBoxLayout(output_panel)
        output_layout.setContentsMargins(0, 0, 0, 0)
        output_layout.setSpacing(6)

        output_header = QHBoxLayout()
        output_label = QLabel("译文")
        output_label.setStyleSheet("font-weight: 600; font-size: 13px;")
        output_header.addWidget(output_label)
        output_header.addStretch()
        output_layout.addLayout(output_header)

        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setPlaceholderText("翻译结果将在此显示...")
        output_layout.addWidget(self.output_text)

        output_btn_layout = QHBoxLayout()
        self.copy_btn = QPushButton("复制译文")
        self.copy_btn.clicked.connect(self._on_copy)
        self.clear_btn = QPushButton("清空")
        self.clear_btn.clicked.connect(self._on_clear)
        output_btn_layout.addWidget(self.copy_btn)
        output_btn_layout.addWidget(self.clear_btn)
        output_btn_layout.addStretch()
        output_layout.addLayout(output_btn_layout)

        splitter.addWidget(output_panel)
        splitter.setSizes([500, 500])
        layout.addWidget(splitter, stretch=1)

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+Return"), self).activated.connect(self._on_translate)
        QShortcut(QKeySequence("Ctrl+Shift+C"), self).activated.connect(self._on_copy)

    def _setup_context_menu(self):
        self.input_text.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.input_text.customContextMenuRequested.connect(self._show_context_menu)

        self.output_text.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.output_text.customContextMenuRequested.connect(self._show_output_context_menu)

    def _show_context_menu(self, pos):
        menu = self.input_text.createStandardContextMenu()
        selected = self.input_text.textCursor().selectedText().strip()
        if selected:
            menu.addSeparator()
            menu.addAction(f"查看 \"{selected[:30]}\" 的多义项",
                           lambda: self.word_lookup_requested.emit(selected, self._direction))
            menu.addAction("将选中文本存入术语库",
                           lambda: self._on_add_selected_term(selected))
        menu.exec(self.input_text.mapToGlobal(pos))

    def _show_output_context_menu(self, pos):
        menu = self.output_text.createStandardContextMenu()
        selected = self.output_text.textCursor().selectedText().strip()
        if selected:
            menu.addSeparator()
            menu.addAction("将选中译文存入术语库",
                           lambda: self.add_to_glossary_requested.emit("", selected))
        menu.exec(self.output_text.mapToGlobal(pos))

    # ---- 事件 ----

    def _on_direction_changed(self, button: QRadioButton):
        if button == self.radio_zh2en:
            self._direction = "zh2en"
            self.input_text.setPlaceholderText("在此输入或粘贴中文文本，自动翻译...")
        else:
            self._direction = "en2zh"
            self.input_text.setPlaceholderText("在此输入或粘贴英文文本，自动翻译...")

    def _on_text_changed(self):
        """输入文本变化：启动自动翻译防抖。"""
        if self._suppress_auto:
            return
        text = self.input_text.toPlainText().strip()
        if not text:
            self._auto_translate_timer.stop()
            self.output_text.clear()
            return
        self._auto_translate_timer.start()

    def _on_auto_translate(self):
        """防抖结束，自动触发翻译。"""
        text = self.input_text.toPlainText().strip()
        if not text:
            return
        self._auto_translate_timer.stop()
        self._do_translate(text)

    def _do_translate(self, text: str):
        """执行翻译（自动或手动共用）。"""
        self.translate_btn.setEnabled(False)
        self.translate_btn.setText("翻译中...")
        self.translate_requested.emit(text, self._direction)

    def _on_translate(self):
        """手动触发翻译（按钮或 Ctrl+Enter）。"""
        text = self.input_text.toPlainText().strip()
        if not text:
            self.status_message.emit("请输入待翻译文本")
            return
        self._auto_translate_timer.stop()
        self._do_translate(text)

    def _on_copy(self):
        text = self.output_text.toPlainText().strip()
        if text:
            QApplication.clipboard().setText(text)
            self.status_message.emit("已复制")

    def _on_clear(self):
        self._suppress_auto = True
        self.input_text.clear()
        self.output_text.clear()
        self._suppress_auto = False
        self.input_text.setFocus()
        self.add_to_glossary_btn.setEnabled(False)

    def _on_add_to_glossary(self):
        self._on_add_selected_term(
            self.input_text.textCursor().selectedText().strip()
        )

    def _on_add_selected_term(self, selected_text: str):
        if not selected_text:
            self.status_message.emit("请先选中文本")
            return
        if self._direction == "zh2en":
            self.add_to_glossary_requested.emit(selected_text, "")
        else:
            self.add_to_glossary_requested.emit("", selected_text)

    def _on_selection_changed(self):
        """选中文本变化：更新按钮 + 启动查词防抖；取消选中则隐藏 Tooltip。"""
        selected = self.input_text.textCursor().selectedText().strip()
        self.add_to_glossary_btn.setEnabled(len(selected) > 0)

        has_content = selected and len(selected) >= 2 and selected != self._last_looked_up
        if has_content:
            self._lookup_timer.start()
        else:
            self._lookup_timer.stop()
            # 取消选中后立即隐藏 Tooltip
            if not selected:
                self._hide_tooltip()

    def _on_selection_stable(self):
        """选中稳定 400ms 后触发查词。"""
        selected = self.input_text.textCursor().selectedText().strip()
        if selected and len(selected) >= 2 and selected != self._last_looked_up:
            self._last_looked_up = selected
            self.word_lookup_requested.emit(selected, self._direction)

    def _hide_tooltip(self):
        """隐藏 Tooltip 并重置查词状态。"""
        QToolTip.hideText()
        self._last_looked_up = ""

    # ---- 外部接口 ----

    def set_translation_result(self, text: str):
        self._suppress_auto = True
        self.output_text.setPlainText(text)
        self._suppress_auto = False
        self.translate_btn.setEnabled(True)
        self.translate_btn.setText("翻译 (Ctrl+Enter)")

    def set_translation_error(self, error_message: str):
        self._suppress_auto = True
        self.output_text.setPlainText(f"[Error] {error_message}")
        self._suppress_auto = False
        self.translate_btn.setEnabled(True)
        self.translate_btn.setText("翻译 (Ctrl+Enter)")

    def show_word_tooltip(self, word: str, meanings: str):
        """在选中文本位置显示多义项 Tooltip（仅在用户仍选中该词时）。"""
        current = self.input_text.textCursor().selectedText().strip()
        if current != word:
            return  # 用户已取消选中或选了别的词
        cursor = self.input_text.textCursor()
        rect = self.input_text.cursorRect(cursor)
        global_pos = self.input_text.mapToGlobal(rect.bottomRight())
        QToolTip.showText(global_pos, meanings, self.input_text)

    def get_selected_input_text(self) -> str:
        return self.input_text.textCursor().selectedText().strip()

    @property
    def direction(self) -> str:
        return self._direction

    @direction.setter
    def direction(self, value: str):
        self._direction = value
        if value == "zh2en":
            self.radio_zh2en.setChecked(True)
        else:
            self.radio_en2zh.setChecked(True)
