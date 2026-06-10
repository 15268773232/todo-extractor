"""
结果页面 — 展示提取的待办事项，支持筛选和导出
"""

from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFrame, QScrollArea, QCheckBox, QFileDialog, QMessageBox,
    QSizePolicy, QSpacerItem, QGridLayout, QTextEdit
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from engine.models import TodoItem
from engine.analyzer import format_todos_for_display


class TodoCard(QFrame):
    """单个待办事项卡片"""
    def __init__(self, item: TodoItem, index: int):
        super().__init__()
        self.item = item
        self.setObjectName("todo-card")
        self.setStyleSheet("""
            #todo-card {
                background: #ffffff;
                border: 1px solid #e8e8e8;
                border-radius: 8px;
                padding: 16px;
                margin: 4px 0;
            }
            #todo-card:hover {
                border-color: #b0b0b0;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)

        # 标题行
        title_row = QHBoxLayout()

        priority_colors = {"高": "#e74c3c", "中": "#e67e22", "低": "#27ae60"}
        p_color = priority_colors.get(item.priority, "#888888")

        badge = QLabel(f"  {item.priority}  ")
        badge.setStyleSheet(f"""
            background: {p_color}22;
            color: {p_color};
            font-size: 11px;
            font-weight: 600;
            border-radius: 4px;
            padding: 2px 4px;
        """)

        cat_badge = QLabel(f"  {item.category}  ")
        cat_badge.setStyleSheet("""
            background: #f0f0f0;
            color: #666666;
            font-size: 11px;
            border-radius: 4px;
            padding: 2px 4px;
        """)

        title_lbl = QLabel(f"#{index}  {item.title}")
        title_lbl.setStyleSheet("font-size: 15px; font-weight: 600; color: #1e1e1e;")

        title_row.addWidget(badge)
        title_row.addWidget(cat_badge)
        title_row.addWidget(title_lbl)
        title_row.addStretch()

        if item.deadline:
            deadline_lbl = QLabel(f"⏰ {item.deadline}")
            deadline_lbl.setStyleSheet("color: #888888; font-size: 12px;")
            title_row.addWidget(deadline_lbl)

        layout.addLayout(title_row)

        # 描述
        if item.description:
            desc = QLabel(item.description)
            desc.setStyleSheet("color: #555555; font-size: 12px;")
            desc.setWordWrap(True)
            layout.addWidget(desc)

        # 来源
        source = QLabel(f"📍 {item.source}  ·  {item.source_detail}")
        source.setStyleSheet("color: #aaaaaa; font-size: 11px;")
        layout.addWidget(source)


class ResultsPage(QWidget):
    """分析结果页面"""

    def __init__(self, main_window):
        super().__init__()
        self.main = main_window
        self.all_items: list[TodoItem] = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)

        # 标题行
        header = QHBoxLayout()
        title = QLabel("✅ 待办事项")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        header.addWidget(title)

        self.count_label = QLabel("")
        self.count_label.setStyleSheet("color: #888888; font-size: 14px;")
        header.addWidget(self.count_label)
        header.addStretch()

        # 操作按钮
        self.export_btn = QPushButton("📤 导出为文本")
        self.export_btn.setObjectName("btn_secondary")
        self.export_btn.setStyleSheet("""
            QPushButton { background: #f0f0f0; color: #333; border: 1px solid #d0d0d0;
                         border-radius: 6px; padding: 8px 20px; font-size: 13px; }
            QPushButton:hover { background: #e5e5e5; }
        """)
        self.export_btn.clicked.connect(self._export_text)

        self.redo_btn = QPushButton("🔄 重新分析")
        self.redo_btn.setStyleSheet("""
            QPushButton { background: #4e9cf5; color: white; border: none;
                         border-radius: 6px; padding: 8px 20px; font-size: 13px; }
            QPushButton:hover { background: #3a8ae0; }
        """)
        self.redo_btn.clicked.connect(self._redo)

        header.addWidget(self.export_btn)
        header.addSpacing(8)
        header.addWidget(self.redo_btn)

        layout.addLayout(header)
        layout.addSpacing(16)

        # 筛选行
        filter_row = QHBoxLayout()
        filter_row.setSpacing(12)

        self.filter_high = QCheckBox("仅看高优先级")
        self.filter_high.setStyleSheet("font-size: 12px;")
        self.filter_high.stateChanged.connect(self._apply_filter)

        self.filter_deadline = QCheckBox("仅看有截止日期")
        self.filter_deadline.setStyleSheet("font-size: 12px;")
        self.filter_deadline.stateChanged.connect(self._apply_filter)

        filter_row.addWidget(self.filter_high)
        filter_row.addWidget(self.filter_deadline)
        filter_row.addStretch()

        # 摘要
        self.summary_label = QLabel("")
        self.summary_label.setStyleSheet("color: #888888; font-size: 12px;")
        filter_row.addWidget(self.summary_label)

        layout.addLayout(filter_row)
        layout.addSpacing(12)

        # 列表区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.list_widget = QWidget()
        self.list_widget.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(4)
        self.list_layout.addStretch()

        scroll.setWidget(self.list_widget)
        layout.addWidget(scroll)

        # 空状态
        self.empty_label = QLabel("还没有分析结果\n请先到「数据源」页导入聊天记录，然后点击「开始分析」")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setStyleSheet("color: #aaaaaa; font-size: 14px; padding: 60px;")
        self.empty_label.hide()
        layout.addWidget(self.empty_label)

    def load_results(self, items: list, texts: dict):
        """加载分析结果"""
        self.all_items = items
        self._apply_filter()

    def _apply_filter(self):
        """应用筛选"""
        # 清除旧的卡片
        self._clear_list()

        filtered = list(self.all_items)

        if self.filter_high.isChecked():
            filtered = [it for it in filtered if it.priority == "高"]
        if self.filter_deadline.isChecked():
            filtered = [it for it in filtered if it.deadline]

        if filtered:
            self.empty_label.hide()
            for i, item in enumerate(filtered, 1):
                card = TodoCard(item, i)
                self.list_layout.insertWidget(self.list_layout.count() - 1, card)
        else:
            self.empty_label.show()

        # 更新统计
        total = len(self.all_items)
        shown = len(filtered)
        priorities = {"高": 0, "中": 0, "低": 0}
        for it in self.all_items:
            priorities[it.priority] = priorities.get(it.priority, 0) + 1

        stats = f"共 {total} 项"
        if total > 0:
            stats += f"  ·  🔴高 {priorities['高']}  🟡中 {priorities['中']}  🟢低 {priorities['低']}"
        if shown != total:
            stats += f"  ·  显示 {shown} 项"
        self.count_label.setText(stats)

    def _clear_list(self):
        """清除列表卡片"""
        while self.list_layout.count() > 0:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _export_text(self):
        """导出为文本文件"""
        if not self.all_items:
            QMessageBox.information(self, "无数据", "没有可导出的待办事项")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "导出待办事项", f"待办事项_{datetime.now().strftime('%Y%m%d')}.txt",
            "文本文件 (*.txt)"
        )
        if not path:
            return

        text = format_todos_for_display(self.all_items)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

        QMessageBox.information(self, "导出成功", f"已保存到:\n{path}")

    def _redo(self):
        """重新分析"""
        self.main.start_analysis()
