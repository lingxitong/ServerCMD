"""选择传输两端（本地默认在左）。"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
)

from servercmd.models import ServerProfile


class TransferSelectDialog(QDialog):
    def __init__(self, servers: list[ServerProfile], parent=None):
        super().__init__(parent)
        self.setWindowTitle("选择传输两端")
        self.setMinimumWidth(420)
        self._servers = list(servers)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("请选择左侧与右侧端点（本地默认在左）："))

        form = QFormLayout()
        self.left_combo = QComboBox()
        self.right_combo = QComboBox()
        for s in self._servers:
            icon = s.ensure_fruit()
            text = f"{icon} {s.display_title()}"
            self.left_combo.addItem(text, s.id)
            self.right_combo.addItem(text, s.id)

        # 本地默认左侧；右侧优先第一个非本地
        local_idx = next((i for i, s in enumerate(self._servers) if s.is_local), 0)
        self.left_combo.setCurrentIndex(local_idx)
        right_idx = next((i for i, s in enumerate(self._servers) if not s.is_local), 0)
        if right_idx == local_idx and len(self._servers) > 1:
            right_idx = 1 if local_idx == 0 else 0
        self.right_combo.setCurrentIndex(right_idx)

        form.addRow("左侧 (源/浏览)", self.left_combo)
        form.addRow("右侧 (目标/浏览)", self.right_combo)
        layout.addLayout(form)
        layout.addWidget(QLabel("提示：两端都可浏览；选中文件后点「传到对侧」。\n支持 cd 命令切换目录，可续传 / 跳过已存在文件。"))

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept(self) -> None:
        lid = self.left_combo.currentData()
        rid = self.right_combo.currentData()
        if lid == rid:
            QMessageBox.warning(self, "选择无效", "左右两端不能是同一个。")
            return
        self.accept()

    def selected_pair(self) -> tuple[ServerProfile, ServerProfile]:
        lid = self.left_combo.currentData()
        rid = self.right_combo.currentData()
        left = next(s for s in self._servers if s.id == lid)
        right = next(s for s in self._servers if s.id == rid)
        return left, right
