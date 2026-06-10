"""
主窗口 — 侧边栏导航 + 内容区
taste-skill 风格：Slate 中性色，单色蓝强调，干净工具型
"""

import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QStackedWidget, QLabel, QApplication, QSizePolicy, QSpacerItem
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QIcon

from gui.styles import STYLESHEET, SIDEBAR_STYLE
from gui.pages.dashboard import DashboardPage
from gui.pages.sources import SourcesPage
from gui.pages.analysis import AnalysisPage
from gui.pages.results import ResultsPage
from gui.pages.settings import SettingsPage


class SidebarButton(QPushButton):
    """侧边栏导航按钮 — 带选中状态"""
    def __init__(self, text: str, icon_text: str = ""):
        super().__init__(text)
        self.setCheckable(True)
        self.setObjectName("sidebar-btn")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(48)


class MainWindow(QMainWindow):
    """主窗口 — 左侧导航 + 右侧内容页"""

    # 页面索引
    PAGE_DASHBOARD = 0
    PAGE_SOURCES = 1
    PAGE_ANALYSIS = 2
    PAGE_RESULTS = 3
    PAGE_SETTINGS = 4

    def __init__(self):
        super().__init__()
        self.setWindowTitle("待办提取器 — Todo Extractor")
        self.setMinimumSize(1100, 720)
        self.resize(1200, 800)
        self.setStyleSheet(STYLESHEET)

        # 数据
        self.collected_texts: dict[str, str] = {}
        self.todo_items = []

        self._setup_ui()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # === 侧边栏 ===
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # Logo 区域
        logo_area = QWidget()
        logo_area.setObjectName("logo-area")
        logo_layout = QVBoxLayout(logo_area)
        logo_layout.setContentsMargins(20, 24, 20, 20)

        logo_label = QLabel("📋 待办提取")
        logo_label.setObjectName("logo")
        logo_label.setStyleSheet("""
            QLabel { font-size: 18px; font-weight: 700; color: #ffffff; padding: 0; }
        """)
        logo_sub = QLabel("Todo Extractor")
        logo_sub.setObjectName("logo-sub")
        logo_sub.setStyleSheet("""
            QLabel { font-size: 11px; color: #888888; padding: 0; margin: 0; }
        """)
        logo_layout.addWidget(logo_label)
        logo_layout.addWidget(logo_sub)
        sidebar_layout.addWidget(logo_area)

        # 导航按钮
        nav_group = QWidget()
        nav_layout = QVBoxLayout(nav_group)
        nav_layout.setContentsMargins(8, 8, 8, 8)
        nav_layout.setSpacing(2)

        self.nav_buttons = []

        nav_items = [
            (self.PAGE_DASHBOARD, "  🏠  首页"),
            (self.PAGE_SOURCES,   "  📡  数据源"),
            (self.PAGE_ANALYSIS,  "  🔄  分析"),
            (self.PAGE_RESULTS,   "  ✅  结果"),
        ]

        self.nav_btn_map = {}
        for idx, text in nav_items:
            btn = SidebarButton(text)
            btn.clicked.connect(lambda checked, i=idx: self._switch_page(i))
            nav_layout.addWidget(btn)
            self.nav_buttons.append(btn)
            self.nav_btn_map[idx] = btn

        nav_layout.addStretch()
        sidebar_layout.addWidget(nav_group)

        # 底部设置按钮
        settings_btn = SidebarButton("  ⚙  设置")
        settings_btn.clicked.connect(lambda: self._switch_page(self.PAGE_SETTINGS))
        sidebar_layout.addWidget(settings_btn)
        self.nav_buttons.append(settings_btn)
        self.nav_btn_map[self.PAGE_SETTINGS] = settings_btn

        layout.addWidget(sidebar)

        # === 内容区域 ===
        content_wrap = QWidget()
        content_wrap.setObjectName("content-wrap")
        content_layout = QVBoxLayout(content_wrap)
        content_layout.setContentsMargins(0, 0, 0, 0)

        self.stack = QStackedWidget()
        self.stack.setObjectName("content-stack")

        self.pages = {}
        self.pages[self.PAGE_DASHBOARD] = DashboardPage(self)
        self.pages[self.PAGE_SOURCES] = SourcesPage(self)
        self.pages[self.PAGE_ANALYSIS] = AnalysisPage(self)
        self.pages[self.PAGE_RESULTS] = ResultsPage(self)
        self.pages[self.PAGE_SETTINGS] = SettingsPage(self)

        for i in range(len(self.pages)):
            self.stack.addWidget(self.pages[i])

        content_layout.addWidget(self.stack)
        layout.addWidget(content_wrap, 1)

        # 默认选中首页
        self._switch_page(self.PAGE_DASHBOARD)

    def _switch_page(self, index: int):
        """切换页面"""
        self.stack.setCurrentIndex(index)
        for btn in self.nav_buttons:
            btn.setChecked(False)
        if index in self.nav_btn_map:
            self.nav_btn_map[index].setChecked(True)

        # 通知页面激活
        page = self.pages.get(index)
        if page and hasattr(page, "on_activate"):
            page.on_activate()

    def start_analysis(self):
        """切换到分析页并开始"""
        self._switch_page(self.PAGE_ANALYSIS)
        self.pages[self.PAGE_ANALYSIS].run_analysis()

    def show_results(self, items: list, texts: dict):
        """显示分析结果"""
        self.todo_items = items
        self.collected_texts = texts
        self.pages[self.PAGE_RESULTS].load_results(items, texts)
        self._switch_page(self.PAGE_RESULTS)
