"""
术语库管理对话框。
支持术语的增删改查、CSV 导入/导出。
"""

from PySide6.QtCore import Qt, QSortFilterProxyModel
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from src.models.glossary_manager import GlossaryEntry, GlossaryManager


class AddEditEntryDialog(QDialog):
    """添加/编辑术语条目的子对话框。"""

    def __init__(
        self,
        parent: QWidget | None = None,
        entry: GlossaryEntry | None = None,
    ):
        super().__init__(parent)
        self._entry = entry
        self.result_entry: dict | None = None
        self._setup_ui()

        if entry:
            self.setWindowTitle("编辑术语")
            self.source_input.setText(entry.source_term)
            self.target_input.setText(entry.target_term)
            self.domain_input.setText(entry.domain)
            self.notes_input.setText(entry.notes)
        else:
            self.setWindowTitle("添加术语")

    def _setup_ui(self):
        self.setMinimumSize(420, 280)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        self.source_input = QLineEdit()
        self.source_input.setPlaceholderText("如: PID控制器")
        form.addRow("源术语:", self.source_input)

        self.target_input = QLineEdit()
        self.target_input.setPlaceholderText("如: PID controller")
        form.addRow("目标术语:", self.target_input)

        self.domain_input = QLineEdit()
        self.domain_input.setPlaceholderText("如: 控制理论, 机器人学")
        form.addRow("领域:", self.domain_input)

        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText("备注说明（可选）")
        form.addRow("备注:", self.notes_input)

        layout.addLayout(form)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self._on_save)
        save_btn.setDefault(True)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def _on_save(self):
        source = self.source_input.text().strip()
        target = self.target_input.text().strip()

        if not source or not target:
            QMessageBox.warning(self, "填写不完整", "源术语和目标术语不能为空。")
            return

        self.result_entry = {
            "source_term": source,
            "target_term": target,
            "domain": self.domain_input.text().strip(),
            "notes": self.notes_input.text().strip(),
        }
        if self._entry:
            self.result_entry["id"] = self._entry.id

        self.accept()


class GlossaryDialog(QDialog):
    """术语库管理对话框。"""

    def __init__(
        self,
        glossary_manager: GlossaryManager,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._glossary = glossary_manager
        self._model = QStandardItemModel()
        self._proxy_model = QSortFilterProxyModel()
        self._setup_ui()
        self._refresh_table()

    def _setup_ui(self):
        self.setWindowTitle("术语库管理")
        self.setMinimumSize(720, 480)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # ---- 搜索栏 ----
        search_layout = QHBoxLayout()
        search_label = QLabel("🔍 搜索:")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入关键词筛选术语...")
        self.search_input.textChanged.connect(self._on_search)

        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)

        # ---- 术语表格 ----
        self._model.setHorizontalHeaderLabels(["源术语", "目标术语", "领域", "备注"])
        self._model.setColumnCount(4)

        self._proxy_model.setSourceModel(self._model)
        self._proxy_model.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._proxy_model.setFilterKeyColumn(-1)  # 搜索所有列

        self.table_view = QTableView()
        self.table_view.setModel(self._proxy_model)
        self.table_view.setSortingEnabled(True)
        self.table_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table_view.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table_view.setAlternatingRowColors(False)
        self.table_view.horizontalHeader().setStretchLastSection(True)
        self.table_view.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        self.table_view.setColumnWidth(0, 160)
        self.table_view.setColumnWidth(1, 160)
        self.table_view.setColumnWidth(2, 100)
        self.table_view.doubleClicked.connect(self._on_edit)

        layout.addWidget(self.table_view)

        # ---- 操作按钮 ----
        btn_layout = QHBoxLayout()

        self.add_btn = QPushButton("➕ 添加")
        self.add_btn.clicked.connect(self._on_add)

        self.edit_btn = QPushButton("✏ 编辑")
        self.edit_btn.clicked.connect(self._on_edit)

        self.delete_btn = QPushButton("🗑 删除")
        self.delete_btn.clicked.connect(self._on_delete)

        btn_layout.addWidget(self.add_btn)
        btn_layout.addWidget(self.edit_btn)
        btn_layout.addWidget(self.delete_btn)
        btn_layout.addStretch()

        # 导入导出
        self.import_btn = QPushButton("📥 导入 CSV")
        self.import_btn.clicked.connect(self._on_import_csv)

        self.export_btn = QPushButton("📤 导出 CSV")
        self.export_btn.clicked.connect(self._on_export_csv)

        btn_layout.addWidget(self.import_btn)
        btn_layout.addWidget(self.export_btn)

        layout.addLayout(btn_layout)

        # ---- 统计信息 ----
        info_layout = QHBoxLayout()
        self.count_label = QLabel()
        self.count_label.setStyleSheet("color: #716b62; font-size: 12px;")
        info_layout.addWidget(self.count_label)
        info_layout.addStretch()

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        info_layout.addWidget(close_btn)

        layout.addLayout(info_layout)

    def _refresh_table(self):
        """刷新表格数据。"""
        self._model.removeRows(0, self._model.rowCount())

        for entry in self._glossary.entries:
            row = [
                QStandardItem(entry.source_term),
                QStandardItem(entry.target_term),
                QStandardItem(entry.domain),
                QStandardItem(entry.notes),
            ]
            # 存储 entry id 在第一个 item 的 data 中
            row[0].setData(entry.id, Qt.ItemDataRole.UserRole)
            row[0].setEditable(False)
            row[1].setEditable(False)
            row[2].setEditable(False)
            row[3].setEditable(False)
            self._model.appendRow(row)

        self.count_label.setText(f"共 {self._glossary.count} 条术语")

    def _get_selected_entry_id(self) -> str | None:
        """获取当前选中行的条目 ID。"""
        selection = self.table_view.selectionModel()
        if not selection.hasSelection():
            return None

        proxy_index = selection.selectedRows()[0]
        source_index = self._proxy_model.mapToSource(proxy_index)
        item = self._model.item(source_index.row(), 0)
        return item.data(Qt.ItemDataRole.UserRole)

    def _on_search(self, text: str):
        self._proxy_model.setFilterFixedString(text)

    def _on_add(self):
        dialog = AddEditEntryDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.result_entry:
            r = dialog.result_entry
            self._glossary.add_entry(
                source_term=r["source_term"],
                target_term=r["target_term"],
                domain=r["domain"],
                notes=r["notes"],
            )
            self._refresh_table()

    def _on_edit(self):
        entry_id = self._get_selected_entry_id()
        if not entry_id:
            QMessageBox.information(self, "提示", "请先选择一个术语条目。")
            return

        entry = self._glossary.get_by_id(entry_id)
        if not entry:
            return

        dialog = AddEditEntryDialog(self, entry)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.result_entry:
            r = dialog.result_entry
            self._glossary.update_entry(
                entry_id=entry_id,
                source_term=r["source_term"],
                target_term=r["target_term"],
                domain=r["domain"],
                notes=r["notes"],
            )
            self._refresh_table()

    def _on_delete(self):
        entry_id = self._get_selected_entry_id()
        if not entry_id:
            QMessageBox.information(self, "提示", "请先选择一个术语条目。")
            return

        entry = self._glossary.get_by_id(entry_id)
        if not entry:
            return

        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除术语 \"{entry.source_term}\" → \"{entry.target_term}\" 吗？\n此操作不可撤销。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._glossary.delete_entry(entry_id)
            self._refresh_table()

    def _on_import_csv(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "导入 CSV",
            "",
            "CSV 文件 (*.csv);;所有文件 (*.*)",
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8-sig") as f:
                csv_text = f.read()

            imported, skipped = self._glossary.import_csv(csv_text, mode="update")
            self._refresh_table()

            QMessageBox.information(
                self,
                "导入完成",
                f"成功导入 {imported} 条术语，跳过 {skipped} 条（已存在）。",
            )
        except Exception as e:
            QMessageBox.critical(self, "导入失败", f"导入 CSV 时出错:\n{str(e)}")

    def _on_export_csv(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出 CSV",
            "glossary_export.csv",
            "CSV 文件 (*.csv);;所有文件 (*.*)",
        )
        if not file_path:
            return

        try:
            csv_text = self._glossary.export_csv()
            with open(file_path, "w", encoding="utf-8-sig") as f:
                f.write(csv_text)

            QMessageBox.information(
                self,
                "导出完成",
                f"成功导出 {self._glossary.count} 条术语到:\n{file_path}",
            )
        except Exception as e:
            QMessageBox.critical(self, "导出失败", f"导出 CSV 时出错:\n{str(e)}")
