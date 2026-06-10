"""
首页 — 概览 + 一键开始
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFrame, QSizePolicy, QComboBox
)
from PySide6.QtCore import Qt, QTimer
from time import time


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
        self._last_status_time = 0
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

        layout.addSpacing(20)

        # 时间范围 + 开始按钮行
        action_row = QHBoxLayout()
        action_row.addStretch()

        time_label = QLabel("⏱ 时间范围:")
        time_label.setStyleSheet("font-size: 13px; color: #555;")
        self.time_combo = QComboBox()
        self.time_combo.addItems(["最近 3 天", "最近 1 周", "最近 2 周", "最近 1 个月", "全部"])
        self.time_combo.setCurrentIndex(1)
        self.time_combo.setStyleSheet("QComboBox { border: 1px solid #ccc; border-radius: 4px; padding: 6px 12px; font-size: 12px; min-width: 120px; } QComboBox:hover { border-color: #4e9cf5; }")

        action_row.addWidget(time_label)
        action_row.addWidget(self.time_combo)
        action_row.addSpacing(16)

        self.start_btn = QPushButton("🚀  开始分析")
        self.start_btn.setMinimumSize(200, 48)
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background: #4e9cf5;
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 16px;
                font-weight: 600;
                padding: 0 32px;
            }
            QPushButton:hover {
                background: #3a8ae0;
            }
            QPushButton:pressed {
                background: #2e78cc;
            }
        """)
        self.start_btn.clicked.connect(self._on_start)
        action_row.addWidget(self.start_btn)
        action_row.addStretch()
        layout.addLayout(action_row)

        self.status_hint = QLabel("")
        self.status_hint.setAlignment(Qt.AlignCenter)
        self.status_hint.setStyleSheet("color: #888888; font-size: 12px;")
        layout.addWidget(self.status_hint)

        layout.addSpacing(12)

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
            "③ 选择上方时间范围，点击「开始分析」\n"
            "④ 在「结果」页面查看和管理提取的待办事项"
        )
        steps.setStyleSheet("font-size: 12px; color: #666666; line-height: 1.8;")

        guide_layout.addWidget(guide_title)
        guide_layout.addWidget(steps)
        layout.addWidget(guide)

        layout.addStretch()

    def on_activate(self):
        """页面激活时，缓存状态每 10 秒刷新一次，避免反复检测卡顿"""
        now = time()
        if now - self._last_status_time > 10:
            self._last_status_time = now
            QTimer.singleShot(50, self._refresh_status)

    def _refresh_status(self):
        """检查各数据源状态（延迟导入，减少卡顿）"""
        try:
            from adapters.dingtalk import DingTalkAdapter
            dd = DingTalkAdapter()
            ok, msg = dd.is_available
            self.dingtalk_card.set_status(msg, ok)
        except Exception as e:
            self.dingtalk_card.set_status(f"未就绪: {str(e)[:40]}", False)

        try:
            from adapters.zju_scholar import ZJUScholarAdapter
            zju = ZJUScholarAdapter()
            ok, msg = zju.is_available
            self.zju_card.set_status(msg, ok)
        except Exception as e:
            self.zju_card.set_status(f"未就绪: {str(e)[:40]}", False)

    def _on_start(self):
        """点击开始分析：带上时间范围跳转到分析页"""
        # 时间范围映射
        time_days = [3, 7, 14, 30, 0]
        idx = self.time_combo.currentIndex()
        days = time_days[idx] if idx < len(time_days) else 7

        # 写入分析页配置
        analysis_page = self.main.pages[self.main.PAGE_ANALYSIS]
        if hasattr(analysis_page, 'set_time_range'):
            analysis_page.set_time_range(days)

        # 切换到分析页并开始
        self.main.start_analysis()
