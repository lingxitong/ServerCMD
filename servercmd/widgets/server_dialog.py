"""新建/编辑服务器对话框。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from servercmd.crypto import encrypt_text
from servercmd.models import AuthType, ServerProfile


class ServerDialog(QDialog):
    def __init__(self, profile: ServerProfile | None = None, groups: list[str] | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("编辑服务器" if profile else "新建服务器")
        self.setMinimumWidth(460)
        self._profile = profile or ServerProfile()
        self._is_new = profile is None

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_edit = QLineEdit(self._profile.name)
        self.host_edit = QLineEdit(self._profile.host)
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(int(self._profile.port or 22))
        self.user_edit = QLineEdit(self._profile.username)

        self.group_combo = QComboBox()
        self.group_combo.setEditable(True)
        known = sorted(set((groups or []) + ["默认", "生产", "测试", "内网", self._profile.group]))
        self.group_combo.addItems([g for g in known if g and g != "本机"])
        self.group_combo.setCurrentText(self._profile.group or "默认")

        self.auth_combo = QComboBox()
        self.auth_combo.addItem("密码", AuthType.PASSWORD.value)
        self.auth_combo.addItem("私钥", AuthType.PRIVATE_KEY.value)
        idx = 0 if self._profile.auth_type == AuthType.PASSWORD.value else 1
        self.auth_combo.setCurrentIndex(idx)
        self.auth_combo.currentIndexChanged.connect(self._sync_auth_fields)

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        if self._profile.password_encrypted:
            self.password_edit.setPlaceholderText("（已保存，留空则不修改）")

        key_row = QHBoxLayout()
        self.key_edit = QLineEdit(self._profile.private_key_path)
        browse = QPushButton("浏览…")
        browse.clicked.connect(self._browse_key)
        key_row.addWidget(self.key_edit)
        key_row.addWidget(browse)

        self.passphrase_edit = QLineEdit()
        self.passphrase_edit.setEchoMode(QLineEdit.EchoMode.Password)
        if self._profile.passphrase_encrypted:
            self.passphrase_edit.setPlaceholderText("（已保存，留空则不修改）")

        self.remark_edit = QLineEdit(self._profile.remark)

        form.addRow("名称", self.name_edit)
        form.addRow("主机/IP", self.host_edit)
        form.addRow("端口", self.port_spin)
        form.addRow("用户名", self.user_edit)
        form.addRow("分组", self.group_combo)
        form.addRow("认证方式", self.auth_combo)
        form.addRow("密码", self.password_edit)
        form.addRow("私钥路径", key_row)
        form.addRow("私钥口令", self.passphrase_edit)
        form.addRow("备注", self.remark_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._sync_auth_fields()

    def _sync_auth_fields(self) -> None:
        is_key = self.auth_combo.currentData() == AuthType.PRIVATE_KEY.value
        self.password_edit.setEnabled(not is_key)
        self.key_edit.setEnabled(is_key)
        self.passphrase_edit.setEnabled(is_key)

    def _browse_key(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "选择私钥文件")
        if path:
            self.key_edit.setText(path)

    def _accept(self) -> None:
        name = self.name_edit.text().strip()
        host = self.host_edit.text().strip()
        user = self.user_edit.text().strip()
        if not host or not user:
            QMessageBox.warning(self, "校验失败", "主机和用户名不能为空。")
            return
        if not name:
            name = f"{user}@{host}"

        auth = self.auth_combo.currentData()
        if auth == AuthType.PASSWORD.value:
            pwd = self.password_edit.text()
            if self._is_new and not pwd and not self._profile.password_encrypted:
                QMessageBox.warning(self, "校验失败", "请填写密码。")
                return
        else:
            if not self.key_edit.text().strip():
                QMessageBox.warning(self, "校验失败", "请填写私钥路径。")
                return

        self.accept()

    def result_profile(self) -> ServerProfile:
        p = self._profile
        p.name = self.name_edit.text().strip() or f"{self.user_edit.text().strip()}@{self.host_edit.text().strip()}"
        p.host = self.host_edit.text().strip()
        p.port = int(self.port_spin.value())
        p.username = self.user_edit.text().strip()
        p.group = self.group_combo.currentText().strip() or "默认"
        p.auth_type = str(self.auth_combo.currentData())
        p.remark = self.remark_edit.text().strip()
        p.private_key_path = self.key_edit.text().strip()

        pwd = self.password_edit.text()
        if pwd:
            p.password_encrypted = encrypt_text(pwd)
        elif self._is_new:
            p.password_encrypted = ""

        phrase = self.passphrase_edit.text()
        if phrase:
            p.passphrase_encrypted = encrypt_text(phrase)
        elif self._is_new:
            p.passphrase_encrypted = ""

        import time

        p.updated_at = time.time()
        return p
