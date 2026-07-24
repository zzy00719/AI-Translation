"""
全局 QSS 样式表。
深色专业主题，适合长时间使用的翻译工作场景。
"""

APP_STYLESHEET = """
/* ===== 全局 ===== */
QMainWindow {
    background-color: #1e1e2e;
    color: #cdd6f4;
}

QWidget {
    font-family: "Microsoft YaHei UI", "Segoe UI", "Helvetica Neue", sans-serif;
    font-size: 13px;
}

/* ===== 菜单栏 ===== */
QMenuBar {
    background-color: #181825;
    color: #cdd6f4;
    border-bottom: 1px solid #313244;
    padding: 2px;
}

QMenuBar::item:selected {
    background-color: #45475a;
    border-radius: 4px;
}

QMenu {
    background-color: #1e1e2e;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 6px;
    padding: 4px;
}

QMenu::item {
    padding: 6px 28px 6px 12px;
    border-radius: 4px;
}

QMenu::item:selected {
    background-color: #45475a;
}

QMenu::separator {
    height: 1px;
    background: #313244;
    margin: 4px 8px;
}

/* ===== 按钮 ===== */
QPushButton {
    background-color: #45475a;
    color: #cdd6f4;
    border: 1px solid #585b70;
    border-radius: 6px;
    padding: 7px 18px;
    font-weight: 500;
    min-height: 20px;
}

QPushButton:hover {
    background-color: #585b70;
    border-color: #6c7086;
}

QPushButton:pressed {
    background-color: #313244;
}

QPushButton#translateBtn {
    background-color: #89b4fa;
    color: #1e1e2e;
    border: none;
    font-size: 14px;
    font-weight: 600;
    padding: 10px 32px;
}

QPushButton#translateBtn:hover {
    background-color: #b4d0fb;
}

QPushButton#translateBtn:pressed {
    background-color: #74a8f7;
}

QPushButton#translateBtn:disabled {
    background-color: #45475a;
    color: #6c7086;
}

QPushButton#addToGlossaryBtn {
    background-color: #a6e3a1;
    color: #1e1e2e;
    border: none;
    font-weight: 600;
    padding: 8px 20px;
}

QPushButton#addToGlossaryBtn:hover {
    background-color: #c0f0bc;
}

QPushButton#addToGlossaryBtn:disabled {
    background-color: #45475a;
    color: #6c7086;
}

/* ===== 输入框 ===== */
QTextEdit, QPlainTextEdit {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 8px;
    padding: 10px;
    font-size: 14px;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
}

QTextEdit:focus, QPlainTextEdit:focus {
    border-color: #89b4fa;
}

/* ===== 单选按钮 ===== */
QRadioButton {
    color: #cdd6f4;
    spacing: 6px;
    padding: 4px 12px;
}

QRadioButton::indicator {
    width: 14px;
    height: 14px;
    border-radius: 8px;
    border: 2px solid #585b70;
    background-color: transparent;
}

QRadioButton::indicator:checked {
    border-color: #89b4fa;
    background-color: #89b4fa;
}

QRadioButton::indicator:hover {
    border-color: #89b4fa;
}

/* ===== 组框 ===== */
QGroupBox {
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 8px;
    margin-top: 14px;
    padding: 14px 12px 12px;
    font-weight: 600;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
}

/* ===== 表格 ===== */
QTableView {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 8px;
    gridline-color: #313244;
    selection-background-color: #45475a;
    selection-color: #cdd6f4;
}

QTableView::item {
    padding: 6px 10px;
}

QTableView::item:hover {
    background-color: #313244;
}

QHeaderView::section {
    background-color: #1e1e2e;
    color: #a6adc8;
    border: none;
    border-bottom: 2px solid #313244;
    padding: 8px 10px;
    font-weight: 600;
}

/* ===== 搜索框 ===== */
QLineEdit {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 6px;
    padding: 7px 12px;
    font-size: 13px;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
}

QLineEdit:focus {
    border-color: #89b4fa;
}

/* ===== 标签 ===== */
QLabel {
    color: #cdd6f4;
}

QLabel#titleLabel {
    font-size: 16px;
    font-weight: 700;
    color: #89b4fa;
}

QLabel#subtitleLabel {
    font-size: 12px;
    color: #a6adc8;
}

/* ===== 状态栏 ===== */
QStatusBar {
    background-color: #181825;
    color: #a6adc8;
    border-top: 1px solid #313244;
    padding: 4px;
    font-size: 12px;
}

/* ===== 滚动条 ===== */
QScrollBar:vertical {
    background-color: #1e1e2e;
    width: 10px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background-color: #585b70;
    border-radius: 5px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background-color: #6c7086;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background-color: #1e1e2e;
    height: 10px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:horizontal {
    background-color: #585b70;
    border-radius: 5px;
    min-width: 30px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #6c7086;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* ===== 对话框 ===== */
QDialog {
    background-color: #1e1e2e;
    color: #cdd6f4;
}

/* ===== 提示框(分隔线) ===== */
QFrame#separator {
    background-color: #313244;
    max-height: 1px;
}

/* ===== 滑块 ===== */
QSlider::groove:horizontal {
    background: #313244;
    height: 6px;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #89b4fa;
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
}

QSlider::handle:horizontal:hover {
    background: #b4d0fb;
}

QSlider::sub-page:horizontal {
    background: #89b4fa;
    border-radius: 3px;
}

/* ===== 组合框 ===== */
QComboBox {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 6px;
    padding: 7px 12px;
    min-width: 100px;
}

QComboBox:hover {
    border-color: #585b70;
}

QComboBox QAbstractItemView {
    background-color: #1e1e2e;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 4px;
    selection-background-color: #45475a;
    outline: none;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}
"""
