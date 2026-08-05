"""屏幕实时翻译的紧凑半透明悬浮窗。"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class TranslationPopup(QWidget):
    """紧贴选区显示，只包含译文和复制按钮。"""

    def __init__(self):
        flags = (
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedWidth(360)
        self._anchor = QPoint()
        self._selection_top: int | None = None
        self._selection_bottom: int | None = None
        self._setup_ui()

    def set_selection_vertical_bounds(self, top: int, bottom: int):
        """记录选区的近似上下边界，定位时确保弹窗不覆盖该范围。"""
        self._selection_top = min(top, bottom)
        self._selection_bottom = max(top, bottom)

    def clear_selection_vertical_bounds(self):
        """清除上一段文字的选区边界，避免后续定位沿用旧状态。"""
        self._selection_top = None
        self._selection_bottom = None

    def _setup_ui(self):
        shell_layout = QVBoxLayout(self)
        shell_layout.setContentsMargins(3, 3, 3, 3)

        self.card = QFrame()
        self.card.setObjectName("translationCard")
        shell_layout.addWidget(self.card)

        shadow = QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(10)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(10, 12, 10, 125))
        self.card.setGraphicsEffect(shadow)

        self.setStyleSheet(
            """
            QFrame#translationCard {
                background-color: rgba(35, 38, 35, 218);
                border: 1px solid rgba(232, 237, 226, 105);
                border-radius: 11px;
            }
            QTextEdit#translationText {
                background-color: transparent;
                color: #fffef8;
                border: none;
                padding: 2px 3px;
                font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
                font-size: 13px;
                selection-background-color: #8eb9ae;
                selection-color: #20231f;
            }
            QPushButton#copyButton {
                background-color: rgba(226, 238, 230, 225);
                color: #25463f;
                border: 1px solid rgba(255, 255, 255, 120);
                border-radius: 7px;
                padding: 4px 11px;
                min-height: 18px;
                font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton#copyButton:hover {
                background-color: rgba(247, 250, 244, 245);
            }
            QPushButton#copyButton:pressed {
                background-color: rgba(190, 218, 207, 235);
            }
            QPushButton#copyButton:disabled {
                background-color: rgba(172, 179, 171, 120);
                color: rgba(255, 255, 255, 150);
                border-color: transparent;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                margin: 2px 0;
            }
            QScrollBar::handle:vertical {
                background: rgba(236, 240, 230, 125);
                border-radius: 3px;
                min-height: 20px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0; }
            """
        )

        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(9, 8, 9, 8)
        layout.setSpacing(5)

        self.text_box = QTextEdit()
        self.text_box.setObjectName("translationText")
        self.text_box.setReadOnly(True)
        self.text_box.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.text_box.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        layout.addWidget(self.text_box)

        button_row = QHBoxLayout()
        button_row.setContentsMargins(0, 0, 0, 0)
        button_row.addStretch()
        self.copy_btn = QPushButton("复制译文")
        self.copy_btn.setObjectName("copyButton")
        self.copy_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.copy_btn.clicked.connect(self._copy_translation)
        button_row.addWidget(self.copy_btn)
        layout.addLayout(button_row)

    def show_loading(self, anchor: QPoint, direction: str):
        del direction  # 翻译方向不再占用弹窗空间。
        self._anchor = QPoint(anchor)
        self.text_box.setPlainText("正在翻译…")
        self.copy_btn.setText("复制译文")
        self.copy_btn.setEnabled(False)
        self._resize_for_content()
        self._show_at_anchor()

    def show_translation(self, text: str, matched_terms: int = 0):
        del matched_terms  # 术语命中信息保留在主窗口状态栏。
        self.text_box.setPlainText(text)
        self.copy_btn.setText("复制译文")
        self.copy_btn.setEnabled(True)
        self._resize_for_content()
        self._show_at_anchor()

    def show_error(self, message: str):
        self.text_box.setPlainText(message)
        self.copy_btn.setText("复制译文")
        self.copy_btn.setEnabled(False)
        self._resize_for_content()
        self._show_at_anchor()

    def _resize_for_content(self):
        document = self.text_box.document()
        document.setTextWidth(324)
        content_height = int(document.size().height()) + 8
        self.text_box.setFixedHeight(max(38, min(content_height, 165)))
        self.adjustSize()

    def _show_at_anchor(self):
        screen = QGuiApplication.screenAt(self._anchor)
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        if screen is None:
            self.move(self._anchor)
            self.show()
            return

        area = screen.availableGeometry()
        horizontal_gap = 1
        vertical_gap = 6
        x = self._anchor.x() + horizontal_gap

        selection_top = (
            self._selection_top
            if self._selection_top is not None
            else self._anchor.y() - 16
        )
        selection_bottom = (
            self._selection_bottom
            if self._selection_bottom is not None
            else self._anchor.y() + 16
        )
        below_y = selection_bottom + vertical_gap
        above_y = selection_top - self.height() - vertical_gap

        if below_y + self.height() <= area.bottom():
            y = below_y
        elif above_y >= area.top():
            y = above_y
        else:
            # 极小屏幕或超大弹窗时，选择可用空间更多的一侧。
            space_below = area.bottom() - selection_bottom
            space_above = selection_top - area.top()
            y = below_y if space_below >= space_above else above_y

        if x + self.width() > area.right():
            x = self._anchor.x() - self.width() - horizontal_gap

        x = max(area.left(), min(x, area.right() - self.width()))
        y = max(area.top(), min(y, area.bottom() - self.height()))
        self.move(x, y)
        self.show()
        self.raise_()

    def _copy_translation(self):
        text = self.text_box.toPlainText().strip()
        if text and self.copy_btn.isEnabled():
            QApplication.clipboard().setText(text)
            self.copy_btn.setText("已复制")
            QTimer.singleShot(
                1400,
                lambda: self.copy_btn.setText("复制译文")
                if self.isVisible()
                else None,
            )
