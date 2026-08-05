"""
设置对话框。
管理 DeepSeek API Key、模型选择、参数配置。
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from src.core.deepseek_client import DeepSeekClient
from src.models.config_manager import ConfigManager
from src.utils.credential_store import get_api_key, has_api_key, store_api_key


class SettingsDialog(QDialog):
    """应用设置对话框。"""

    def __init__(
        self,
        config: ConfigManager,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._config = config
        self._setup_ui()
        self._load_values()

    def _setup_ui(self):
        self.setWindowTitle("设置")
        self.setMinimumSize(480, 420)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        # ---- API Key ----
        key_group = QGroupBox("API Key")
        key_layout = QFormLayout(key_group)
        key_layout.setSpacing(8)

        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setPlaceholderText("输入 DeepSeek API Key (sk-...)")
        key_layout.addRow("DeepSeek API Key:", self.api_key_input)

        self.test_btn = QPushButton("🔍 测试连接")
        self.test_btn.clicked.connect(self._on_test_connection)
        key_layout.addRow("", self.test_btn)

        self.test_result_label = QLabel("")
        self.test_result_label.setStyleSheet("font-size: 12px;")
        self.test_result_label.setWordWrap(True)
        key_layout.addRow("", self.test_result_label)

        layout.addWidget(key_group)

        # ---- 模型参数 ----
        model_group = QGroupBox("模型参数")
        model_layout = QFormLayout(model_group)
        model_layout.setSpacing(10)

        self.model_combo = QComboBox()
        self.model_combo.addItems(DeepSeekClient.MODELS)
        self.model_combo.setItemData(0, "通用翻译，性价比高", Qt.ItemDataRole.ToolTipRole)
        self.model_combo.setItemData(1, "推理增强，适合复杂长句", Qt.ItemDataRole.ToolTipRole)
        model_layout.addRow("模型:", self.model_combo)

        # Temperature
        temp_layout = QHBoxLayout()
        self.temp_slider = QSlider(Qt.Orientation.Horizontal)
        self.temp_slider.setRange(0, 100)
        self.temp_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.temp_slider.setTickInterval(10)
        self.temp_slider.valueChanged.connect(self._on_temp_changed)
        temp_layout.addWidget(self.temp_slider)

        self.temp_label = QLabel("0.3")
        self.temp_label.setMinimumWidth(36)
        self.temp_label.setStyleSheet("font-weight: 600;")
        temp_layout.addWidget(self.temp_label)
        model_layout.addRow("Temperature:", temp_layout)

        # 说明
        hint_label = QLabel(
            "Temperature 越低翻译越稳定一致，越高越有创造性。\n翻译建议范围: 0.1 - 0.5"
        )
        hint_label.setStyleSheet("color: #716b62; font-size: 11px;")
        model_layout.addRow("", hint_label)

        layout.addWidget(model_group)

        # ---- 按钮 ----
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        reset_btn = QPushButton("恢复默认")
        reset_btn.clicked.connect(self._on_reset)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self._on_save)
        save_btn.setDefault(True)

        btn_layout.addWidget(reset_btn)
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def _load_values(self):
        """从配置加载当前值到 UI。"""
        # API Key
        current_key = get_api_key()
        if current_key:
            self.api_key_input.setText(current_key[:8] + "****" + current_key[-4:])
            self.api_key_input.setPlaceholderText("(已存储，留空则保持不变)")

        # 模型
        model = self._config.model
        idx = self.model_combo.findText(model)
        if idx >= 0:
            self.model_combo.setCurrentIndex(idx)

        # Temperature
        temp_val = int(self._config.temperature * 100)
        self.temp_slider.setValue(temp_val)
        self.temp_label.setText(f"{self._config.temperature:.2f}")

    def _on_temp_changed(self, value: int):
        self.temp_label.setText(f"{value / 100:.2f}")

    def _on_test_connection(self):
        """测试 API 连接。"""
        api_key = self.api_key_input.text().strip()

        # 如果输入框包含掩码（未修改），使用已存储的 Key
        if "****" in api_key or not api_key:
            api_key = get_api_key()
            if not api_key:
                self.test_result_label.setText("❌ 请先输入 API Key")
                self.test_result_label.setStyleSheet(
                    "color: #a33f45; font-size: 12px;"
                )
                return

        # 如果输入的是新 Key，用新的测试
        if "****" not in self.api_key_input.text().strip() and api_key:
            pass  # 使用输入的新 Key

        self.test_btn.setEnabled(False)
        self.test_btn.setText("⏳ 测试中...")
        self.test_result_label.setText("")
        # 强制刷新
        from PySide6.QtCore import QCoreApplication
        QCoreApplication.processEvents()

        try:
            client = DeepSeekClient(
                api_key=api_key,
                base_url=self._config.api_base_url,
                model=self.model_combo.currentText(),
            )
            success, message = client.test_connection()
        except Exception as e:
            success, message = False, str(e)

        self.test_btn.setEnabled(True)
        self.test_btn.setText("🔍 测试连接")

        if success:
            self.test_result_label.setText(f"✅ {message}")
            self.test_result_label.setStyleSheet("color: #477a55; font-size: 12px;")
        else:
            self.test_result_label.setText(f"❌ {message}")
            self.test_result_label.setStyleSheet("color: #a33f45; font-size: 12px;")

    def _on_save(self):
        """保存设置。"""
        # API Key
        api_key_text = self.api_key_input.text().strip()
        if api_key_text and "****" not in api_key_text:
            if not store_api_key(api_key_text):
                QMessageBox.warning(self, "保存失败", "无法存储 API Key。")
                return
        elif not api_key_text and not has_api_key():
            QMessageBox.warning(
                self,
                "缺少 API Key",
                "请先设置 DeepSeek API Key。\n\n"
                "前往 https://platform.deepseek.com/ 获取 API Key。",
            )
            return

        # 模型参数
        self._config.model = self.model_combo.currentText()
        self._config.temperature = self.temp_slider.value() / 100

        self.accept()

    def _on_reset(self):
        reply = QMessageBox.question(
            self,
            "确认恢复默认",
            "将恢复所有设置为默认值，是否继续？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._config.reset_to_defaults()
            self._load_values()
