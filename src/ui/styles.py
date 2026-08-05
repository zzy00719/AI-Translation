"""全局 QSS：温和、清晰的暖色高对比主题。"""

APP_STYLESHEET = """
/* ===== 全局 ===== */
QMainWindow, QDialog {
    background-color: #f3efe7;
    color: #292823;
}

QWidget {
    color: #292823;
    font-family: "Microsoft YaHei UI", "Segoe UI", "Helvetica Neue", sans-serif;
    font-size: 13px;
}

QToolTip {
    background-color: #34352f;
    color: #fffdf7;
    border: 1px solid #62675e;
    border-radius: 6px;
    padding: 7px 9px;
}

/* ===== 菜单 ===== */
QMenuBar {
    background-color: #e8e2d7;
    color: #292823;
    border-bottom: 1px solid #c8c0b4;
    padding: 3px 5px;
}

QMenuBar::item {
    background: transparent;
    padding: 5px 9px;
    border-radius: 5px;
}

QMenuBar::item:selected { background-color: #d9e4df; }

QMenu {
    background-color: #fffdf8;
    color: #292823;
    border: 1px solid #bdb5a9;
    border-radius: 8px;
    padding: 5px;
}

QMenu::item {
    padding: 7px 30px 7px 12px;
    border-radius: 5px;
}

QMenu::item:selected {
    background-color: #dbe8e3;
    color: #234c47;
}

QMenu::separator {
    height: 1px;
    background-color: #d8d1c7;
    margin: 5px 8px;
}

/* ===== 按钮 ===== */
QPushButton {
    background-color: #fffdf8;
    color: #2e302c;
    border: 1px solid #aaa397;
    border-radius: 7px;
    padding: 7px 17px;
    font-weight: 600;
    min-height: 20px;
}

QPushButton:hover {
    background-color: #e7eee9;
    border-color: #5f817a;
    color: #244c47;
}

QPushButton:pressed { background-color: #d4e0db; }

QPushButton:disabled {
    background-color: #e8e3da;
    color: #958f85;
    border-color: #d0c9be;
}

QPushButton#translateBtn {
    background-color: #426f68;
    color: #fffef9;
    border: 1px solid #365f59;
    font-size: 14px;
    font-weight: 700;
    padding: 10px 30px;
}

QPushButton#translateBtn:hover { background-color: #345e58; }
QPushButton#translateBtn:pressed { background-color: #294e49; }

QPushButton#translateBtn:disabled {
    background-color: #9eaaa5;
    color: #f1eee7;
    border-color: #9eaaa5;
}

QPushButton#addToGlossaryBtn {
    background-color: #e4eadb;
    color: #365336;
    border: 1px solid #91a386;
    font-weight: 700;
    padding: 8px 18px;
}

QPushButton#addToGlossaryBtn:hover {
    background-color: #d5e0ca;
    border-color: #6f8d64;
}

QPushButton#addToGlossaryBtn:disabled {
    background-color: #e8e3da;
    color: #958f85;
    border-color: #d0c9be;
}

/* ===== 文本与输入 ===== */
QTextEdit, QPlainTextEdit, QLineEdit {
    background-color: #fffdf8;
    color: #262722;
    border: 1px solid #b9b1a5;
    border-radius: 9px;
    padding: 10px;
    selection-background-color: #4d7972;
    selection-color: #ffffff;
}

QTextEdit, QPlainTextEdit { font-size: 14px; }
QLineEdit { padding: 7px 11px; }

QTextEdit:focus, QPlainTextEdit:focus, QLineEdit:focus {
    border: 2px solid #4d7972;
    padding: 9px;
}

QLineEdit:focus { padding: 6px 10px; }

/* ===== 单选与开关 ===== */
QRadioButton, QCheckBox {
    color: #34352f;
    spacing: 7px;
    padding: 4px 8px;
}

QRadioButton::indicator {
    width: 15px;
    height: 15px;
    border-radius: 8px;
    border: 2px solid #89857c;
    background-color: #fffdf8;
}

QRadioButton::indicator:checked {
    border: 5px solid #426f68;
    background-color: #fffdf8;
}

QRadioButton::indicator:hover { border-color: #426f68; }

QCheckBox::indicator {
    width: 30px;
    height: 16px;
    border-radius: 8px;
    border: 1px solid #9d978d;
    background-color: #d7d1c7;
}

QCheckBox::indicator:hover { border-color: #426f68; }

QCheckBox::indicator:checked {
    border-color: #426f68;
    background-color: #4d7972;
}

/* ===== 分组与分隔 ===== */
QGroupBox {
    color: #32332e;
    background-color: rgba(255, 253, 248, 150);
    border: 1px solid #c7bfb3;
    border-radius: 10px;
    margin-top: 15px;
    padding: 15px 12px 12px;
    font-weight: 700;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 7px;
}

QFrame#separator {
    background-color: #c9c1b5;
    max-height: 1px;
}

QSplitter::handle { background-color: #d2cbc0; }
QSplitter::handle:hover { background-color: #78928c; }

/* ===== 表格 ===== */
QTableView {
    background-color: #fffdf8;
    alternate-background-color: #f4f0e8;
    color: #292823;
    border: 1px solid #b9b1a5;
    border-radius: 9px;
    gridline-color: #ddd6cc;
    selection-background-color: #d4e3de;
    selection-color: #203f3b;
}

QTableView::item { padding: 6px 10px; }
QTableView::item:hover { background-color: #e9f0ec; }

QHeaderView::section {
    background-color: #e5dfd4;
    color: #3f403a;
    border: none;
    border-right: 1px solid #cbc4b9;
    border-bottom: 1px solid #b9b1a5;
    padding: 8px 10px;
    font-weight: 700;
}

/* ===== 标签与状态栏 ===== */
QLabel { color: #292823; }

QLabel#titleLabel {
    color: #315f59;
    font-size: 17px;
    font-weight: 800;
}

QLabel#subtitleLabel {
    color: #716b62;
    font-size: 12px;
}

QStatusBar {
    background-color: #e7e1d6;
    color: #5d5a53;
    border-top: 1px solid #c7bfb3;
    padding: 4px;
    font-size: 12px;
}

/* ===== 滚动条 ===== */
QScrollBar:vertical {
    background-color: #eee9e0;
    width: 10px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background-color: #9d9a90;
    border-radius: 5px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover { background-color: #687d77; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

QScrollBar:horizontal {
    background-color: #eee9e0;
    height: 10px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:horizontal {
    background-color: #9d9a90;
    border-radius: 5px;
    min-width: 30px;
}

QScrollBar::handle:horizontal:hover { background-color: #687d77; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

/* ===== 滑块 ===== */
QSlider::groove:horizontal {
    background-color: #d8d1c7;
    height: 6px;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background-color: #4d7972;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background-color: #315f59;
    border: 2px solid #fffdf8;
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 9px;
}

QSlider::handle:horizontal:hover { background-color: #244c47; }

/* ===== 下拉框 ===== */
QComboBox {
    background-color: #fffdf8;
    color: #292823;
    border: 1px solid #b9b1a5;
    border-radius: 7px;
    padding: 7px 11px;
    min-width: 110px;
}

QComboBox:hover { border-color: #4d7972; }

QComboBox QAbstractItemView {
    background-color: #fffdf8;
    color: #292823;
    border: 1px solid #b9b1a5;
    selection-background-color: #d4e3de;
    selection-color: #203f3b;
    outline: none;
}

QComboBox::drop-down { border: none; width: 24px; }
"""
