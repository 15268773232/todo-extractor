"""
首页 — 概览 + 一键开始
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFrame, QSizePolicy
)
from PySide6.QtCore import Qt


class StatusCard(QFrame):
    """数据源状态卡片"""
    def __init__(self, title: str, icon: str, desc: str):
        super().__init__()
        self.setObjectName("status-card")
        self.setMinimumHeight(130)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)

        top = QHBoxLayout()
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 28px;")
        title_label = QLabel(title)
        title_label.setStyleSheet("font-size: 16px; font-weight: 600;")
        top.addWidget(icon_label)
        top.addWidget(title_label)
        top.addStretch()

        self.status_label = QLabel(desc)
        self.status_label.setStyleSheet("color: #888888; font-size: 13px;")
        self.status_label.setWordWrap(True)

        layout.addLayout(top)
        layout.addWidget(self.status_label)

    def set_status(self, text: str, ok: bool):
        self.status_label.setText(text)
        border = "#4e9cf5" if ok else "#d0d0d0"
        bg = "#f0f6ff" if ok else "#fafafa"
        self.setStyleSheet(f"""
            #status-card {{
                background: {bg};
                border: 1px solid {border};
                border-radius: 8px;
            }}
        """)


class DashboardPage(QWidget):
    """首页 — 概览 + 一键开始"""

    def __init__(self, main_window):
        super().__init__()
        self.main = main_window
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 32, 40, 32)

        # 顶部欢迎区
        title = QLabel("📋 待办提取器")
        title.setStyleSheet("font-size: 26px; font-weight: 700; color: #1e1e1e;")
        subtitle = QLabel("从钉钉聊天记录、浙大学术数据中，用 AI 自动提取待办事项")
        subtitle.setStyleSheet("font-size: 13px; color: #888888; margin-bottom: 8px;")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(24)

        # 数据源状态行（居中，拉伸填满）
        cards_row = QHBoxLayout()
        cards_row.setSpacing(20)
        self.dingtalk_card = StatusCard("钉钉", "📱", "检测中…")
        self.zju_card = StatusCard("浙大学术", "🎓", "检测中…")
        self.dingtalk_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.zju_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        cards_row.addWidget(self.dingtalk_card, 1)
        cards_row.addWidget(self.zju_card, 1)
        layout.addLayout(cards_row)

        layout.addSpacing(32)

        # 使用引导
        guide = QFrame()
        guide.setObjectName("guide-card")
        guide.setStyleSheet("""
            #guide-card {
                background: #f8f9fb; border: 1px solid #e8e8e8;
                border-radius: 10px; padding: 20px;
            }
        """)
        guide_layout = QVBoxLayout(guide)
        guide_layout.setContentsMargins(24, 20, 24, 20)

        guide_title = QLabel("💡 使用流程")
        guide_title.setStyleSheet("font-size: 15px; font-weight: 600; color: #2c3e50; margin-bottom: 8px;")

        steps = QLabel(
            "① 在「数据源」页面检查数据源状态，确认可用\n"
            "② 在「设置」页面填入 LLM API Key（支持 Claude / GPT / Gemini / DeepSeek 等）\n"
            "③ 回到「分析」页面，选择时间范围，点击开始分析\n"
            "④ 在「结果」页面查看和管理提取的待办事项"
        )
        steps.setStyleSheet("font-size: 12px; color: #666666; line-height: 1.8;")

        guide_layout.addWidget(guide_title)
        guide_layout.addWidget(steps)
        layout.addWidget(guide)

        layout.addSpacing(24)

        # 大号开始按钮
        btn_wrap = QWidget()
        btn_wrap.setObjectName("cta-wrap")
        btn_layout = QVBoxLayout(btn_wrap)
        btn_layout.setAlignment(Qt.AlignCenter)

        self.start_btn = QPushButton("🚀  开始分析")
        self.start_btn.setObjectName("start-btn")
        self.start_btn.setMinimumSize(280, 56)
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background: #4e9cf5;
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 18px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: #3a8ae0;
            }
            QPushButton:pressed {
                background: #2e78cc;
            }
            QPushButton:disabled {
                background: #c0c0c0;
            }
        """)
        self.start_btn.clicked.connect(self._on_start)

        self.status_hint = QLabel("")
        self.status_hint.setStyleSheet("color: #888888; font-size: 12px;")
        self.status_hint.setAlignment(Qt.AlignCenter)

        btn_layout.addWidget(self.start_btn)
        btn_layout.addSpacing(8)
        btn_layout.addWidget(self.status_hint)
        layout.addWidget(btn_wrap, 1)

        layout.addStretch()

    def on_activate(self):
        """页面激活时刷新状态"""
        self._refresh_status()

    def _refresh_status(self):
        """检查各数据源状态"""
        from adapters.dingtalk import DingTalkAdapter
        from adapters.zju_scholar import ZJUScholarAdapter

        # 钉钉
        try:
            dd = DingTalkAdapter()
            ok, msg = dd.is_available
            self.dingtalk_card.set_status(msg, ok)
        except Exception as e:
            self.dingtalk_card.set_status(f"未就绪: {str(e)[:40]}", False)

        # ZJU
        try:
            zju = ZJUScholarAdapter()
            ok, msg = zju.is_available
            self.zju_card.set_status(msg, ok)
        except Exception as e:
            self.zju_card.set_status(f"未就绪: {str(e)[:40]}", False)

    def _on_start(self):
        """点击开始分析"""
        # 先去数据源页看看有没有配好的数据
        sources_page = self.main.pages[self.main.PAGE_SOURCES]
        if sources_page.has_data():
            self.main.start_analysis()
        else:
            self.status_hint.setText("请先在「数据源」页面添加聊天记录")
            self.status_hint.setStyleSheet("color: #e74c3c; font-size: 12px;")
