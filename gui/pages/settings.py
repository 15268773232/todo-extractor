"""
设置页面 — API Key、模型选择、ZJU 账号配置
设置保存到本地 settings.json，重启自动加载
"""

import os
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFrame, QLineEdit, QComboBox, QMessageBox, QGroupBox,
    QCheckBox, QFormLayout, QSizePolicy, QSpacerItem
)
from PySide6.QtCore import Qt

from config import get_config, save_api_config, save_zju_account


PROVIDER_MAP = {
    0: "anthropic",
    1: "openai",
    2: "deepseek",
    3: "gemini",
    4: "openai-compat",
}
PROVIDER_NAMES = {v: k for k, v in PROVIDER_MAP.items()}


class SettingsPage(QWidget):
    """设置页面 — 所有配置持久化到本地文件"""

    def __init__(self, main_window):
        super().__init__()
        self.main = main_window
        self._setup_ui()
        self._load_config()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)

        title = QLabel("⚙ 设置")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        layout.addWidget(title)

        subtitle = QLabel("配置保存后重启软件仍在，无需重复填写")
        subtitle.setStyleSheet("color: #888888; font-size: 13px; margin-bottom: 16px;")
        layout.addWidget(subtitle)

        layout.addSpacing(12)

        # ===== API 配置 =====
        api_group = QGroupBox("LLM 配置（AI 分析聊天记录用）")
        api_group.setStyleSheet("""
            QGroupBox {
                font-size: 14px; font-weight: 600;
                border: 1px solid #e8e8e8; border-radius: 8px;
                margin-top: 12px; padding: 20px 16px 16px 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 16px; padding: 0 6px;
            }
        """)
        api_form = QFormLayout(api_group)
        api_form.setSpacing(12)
        api_form.setContentsMargins(8, 8, 8, 8)

        # 先创建所有控件，再连信号，避免 _on_provider_change 访问未创建控件
        self.base_url_input = QLineEdit()
        self.base_url_input.setPlaceholderText("https://api.xxx.com/v1")
        self.base_url_input.setMinimumHeight(36)

        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.setPlaceholderText("输入你的 API Key")
        self.api_key_input.setMinimumHeight(36)

        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        self.model_combo.setMinimumHeight(36)

        self.provider_combo = QComboBox()
        self.provider_combo.setMinimumHeight(36)
        self.provider_combo.addItems([
            "Anthropic Claude",
            "OpenAI",
            "DeepSeek",
            "Google Gemini",
            "其他 OpenAI 兼容",
        ])
        self.provider_combo.currentIndexChanged.connect(self._on_provider_change)
        api_form.addRow("提供商:", self.provider_combo)
        api_form.addRow("Base URL:", self.base_url_input)
        api_form.addRow("API Key:", self.api_key_input)
        api_form.addRow("模型:", self.model_combo)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #888888; font-size: 11px;")
        api_form.addRow("", self.status_label)

        layout.addWidget(api_group)
        layout.addSpacing(16)

        # ===== ZJU 账号 =====
        zju_group = QGroupBox("浙大账号（用于 zju-scholar 自动拉取考试/作业）")
        zju_group.setStyleSheet("""
            QGroupBox {
                font-size: 14px; font-weight: 600;
                border: 1px solid #e8e8e8; border-radius: 8px;
                margin-top: 12px; padding: 20px 16px 16px 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 16px; padding: 0 6px;
            }
        """)
        zju_form = QFormLayout(zju_group)
        zju_form.setSpacing(12)
        zju_form.setContentsMargins(8, 8, 8, 8)

        self.zju_id_input = QLineEdit()
        self.zju_id_input.setPlaceholderText("学号")
        self.zju_id_input.setMinimumHeight(36)
        zju_form.addRow("学号:", self.zju_id_input)

        self.zju_pwd_input = QLineEdit()
        self.zju_pwd_input.setEchoMode(QLineEdit.Password)
        self.zju_pwd_input.setPlaceholderText("统一认证密码")
        self.zju_pwd_input.setMinimumHeight(36)
        zju_form.addRow("密码:", self.zju_pwd_input)

        zju_btn_row = QHBoxLayout()
        self.zju_login_btn = QPushButton("登录浙大")
        self.zju_login_btn.setStyleSheet("""
            QPushButton { background: #e67e22; color: white; border: none;
                         border-radius: 6px; padding: 8px 20px; }
            QPushButton:hover { background: #d35400; }
        """)
        self.zju_login_btn.clicked.connect(self._zju_login)

        self.zju_status = QLabel("未登录")
        self.zju_status.setStyleSheet("color: #888888; font-size: 12px;")

        zju_btn_row.addWidget(self.zju_login_btn)
        zju_btn_row.addWidget(self.zju_status)
        zju_btn_row.addStretch()
        zju_form.addRow("", zju_btn_row)

        layout.addWidget(zju_group)

        layout.addSpacing(24)

        # ===== 保存按钮 =====
        save_row = QHBoxLayout()
        save_row.addStretch()
        self.save_btn = QPushButton("💾 保存配置（重启不丢失）")
        self.save_btn.setStyleSheet("""
            QPushButton { background: #4e9cf5; color: white; border: none;
                         border-radius: 8px; padding: 12px 36px; font-size: 14px; font-weight: 600; }
            QPushButton:hover { background: #3a8ae0; }
        """)
        self.save_btn.clicked.connect(self._save_config)
        save_row.addWidget(self.save_btn)
        layout.addLayout(save_row)

        # ===== 配置状态 =====
        self.config_status = QLabel("")
        self.config_status.setAlignment(Qt.AlignCenter)
        self.config_status.setStyleSheet("color: #27ae60; font-size: 12px; padding: 8px;")
        layout.addWidget(self.config_status)

        layout.addStretch()

    def _on_provider_change(self, idx: int):
        """切换提供商时更新模型列表和提示"""
        self.model_combo.clear()

        if idx == 0:  # Anthropic
            self.model_combo.addItems(["claude-sonnet-4-6", "claude-opus-4-8", "claude-haiku-4-5-20251001"])
            self.api_key_input.setPlaceholderText("sk-ant-...")
            self.base_url_input.setPlaceholderText("使用默认 API 地址，无需填写")
            self.base_url_input.setEnabled(False)
        elif idx == 1:  # OpenAI
            self.model_combo.addItems(["gpt-4o", "gpt-4o-mini", "gpt-4.1", "gpt-4.1-nano"])
            self.api_key_input.setPlaceholderText("sk-...")
            self.base_url_input.setPlaceholderText("使用默认 API 地址，无需填写")
            self.base_url_input.setEnabled(False)
        elif idx == 2:  # DeepSeek
            self.model_combo.addItems(["deepseek-chat", "deepseek-reasoner"])
            self.api_key_input.setPlaceholderText("sk-...")
            self.base_url_input.setPlaceholderText("https://api.deepseek.com/v1")
            self.base_url_input.setEnabled(False)
        elif idx == 3:  # Gemini
            self.model_combo.addItems([
                "gemini-2.5-flash", "gemini-2.5-pro",
                "gemini-2.0-flash", "gemini-2.0-flash-lite",
            ])
            self.api_key_input.setPlaceholderText("AIza...")
            self.base_url_input.setPlaceholderText("使用默认 API 地址，无需填写")
            self.base_url_input.setEnabled(False)
        elif idx == 4:  # OpenAI 兼容
            self.model_combo.addItems([
                "qwen-turbo", "qwen-plus", "qwen-max",
                "glm-4-plus", "glm-4-flash",
                "moonshot-v1-8k", "moonshot-v1-32k",
                "yi-lightning", "yi-large",
            ])
            self.api_key_input.setPlaceholderText("API Key")
            self.base_url_input.setPlaceholderText("https://api.xxx.com/v1")
            self.base_url_input.setEnabled(True)

    def _get_provider_key(self) -> str:
        return PROVIDER_MAP.get(self.provider_combo.currentIndex(), "anthropic")

    def _load_config(self):
        """从本地配置文件加载已有设置"""
        # 阻止信号，避免 _on_provider_change 被重复触发
        self.provider_combo.blockSignals(True)
        self.model_combo.blockSignals(True)

        cfg = get_config()
        llm = cfg["llm"]
        provider = llm.get("provider", "anthropic")

        # 定位提供商
        idx = PROVIDER_NAMES.get(provider, 0)
        self.model_combo.clear()
        # 手动填充（不用 signal）
        models_by_idx = [
            ["claude-sonnet-4-6", "claude-opus-4-8", "claude-haiku-4-5-20251001"],
            ["gpt-4o", "gpt-4o-mini", "gpt-4.1", "gpt-4.1-nano"],
            ["deepseek-chat", "deepseek-reasoner"],
            ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash", "gemini-2.0-flash-lite"],
            ["qwen-turbo", "qwen-plus", "qwen-max", "glm-4-plus", "glm-4-flash",
             "moonshot-v1-8k", "moonshot-v1-32k", "yi-lightning", "yi-large"],
        ]
        if idx < len(models_by_idx):
            self.model_combo.addItems(models_by_idx[idx])

        self.provider_combo.setCurrentIndex(idx)

        # 恢复信号
        self.provider_combo.blockSignals(False)
        self.model_combo.blockSignals(False)

        # 填 key
        if llm.get("api_key"):
            self.api_key_input.setText(llm["api_key"])

        # 填 base URL
        base_url = llm.get("base_url", "")
        if base_url:
            self.base_url_input.setText(base_url)
        # 设置 base_url 启用状态
        is_custom = idx == 4
        self.base_url_input.setEnabled(is_custom)
        if not is_custom:
            hints = ["使用默认 API 地址，无需填写", "使用默认 API 地址，无需填写",
                     "https://api.deepseek.com/v1", "使用默认 API 地址，无需填写", ""]
            self.base_url_input.setPlaceholderText(hints[idx] if idx < len(hints) else "")

        # 选模型
        model = llm.get("model", "")
        if model:
            m_idx = self.model_combo.findText(model)
            if m_idx >= 0:
                self.model_combo.setCurrentIndex(m_idx)
            else:
                # 自定义模型名，直接编辑
                self.model_combo.setEditText(model)

        # 浙大账号
        zju = cfg.get("zju", {})
        if zju.get("username"):
            self.zju_id_input.setText(zju["username"])
        if zju.get("password"):
            self.zju_pwd_input.setText(zju["password"])

        # 显示状态
        if llm.get("api_key"):
            self.config_status.setText(f"✅ API Key 已配置（{provider} · {model}）")
        else:
            self.config_status.setText("⚠️ 请填写 API Key 后保存")

    def _save_config(self):
        """保存配置到本地文件（永久）"""
        api_key = self.api_key_input.text().strip()
        model = self.model_combo.currentText()
        provider = self._get_provider_key()
        base_url = self.base_url_input.text().strip()

        if not api_key:
            QMessageBox.warning(self, "信息不完整", "请填写 API Key")
            return

        # 保存到本地文件
        save_api_config(provider, api_key, model, base_url)

        # 保存浙大账号
        zju_id = self.zju_id_input.text().strip()
        zju_pwd = self.zju_pwd_input.text().strip()
        if zju_id and zju_pwd:
            save_zju_account(zju_id, zju_pwd)

        self.config_status.setText(f"✅ 已保存 — {provider} / {model}")
        QMessageBox.information(self, "保存成功",
            f"✅ 配置已保存到本地文件\n"
            f"提供商: {self.provider_combo.currentText()}\n"
            f"模型: {model}\n\n"
            "重启软件后自动加载，无需重复填写")

    def _zju_login(self):
        """登录浙大"""
        uid = self.zju_id_input.text().strip()
        pwd = self.zju_pwd_input.text().strip()
        if not uid or not pwd:
            QMessageBox.warning(self, "信息不完整", "请输入学号和密码")
            return

        try:
            from adapters.zju_scholar import ZJUScholarAdapter
            zju = ZJUScholarAdapter(uid, pwd)
            ok = zju.login(uid, pwd)
            if ok:
                self.zju_status.setText("✅ 已登录")
                self.zju_status.setStyleSheet("color: #27ae60; font-size: 12px;")
                # 自动保存账号
                save_zju_account(uid, pwd)
                QMessageBox.information(self, "登录成功", "浙大统一认证登录成功")
            else:
                self.zju_status.setText("❌ 登录失败")
                self.zju_status.setStyleSheet("color: #e74c3c; font-size: 12px;")
                QMessageBox.warning(self, "登录失败", "请检查学号和密码")
        except Exception as e:
            self.zju_status.setText(f"❌ {str(e)[:30]}")
            self.zju_status.setStyleSheet("color: #e74c3c; font-size: 12px;")
