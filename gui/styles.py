"""
全局 QSS 样式 — taste-skill 指导设计
- Slate 中性色系，单色蓝 #4e9cf5 为强调
- 一致的圆角系统：大卡片 10px / 小卡片 8px / 按钮 6px / 输入框 6px
- 不滥用纯黑纯白，off-black / off-white
- 无 AI 紫 / 霓虹 / 渐变滥用
"""

STYLESHEET = """
/* ===== 全局基础 ===== */
QWidget {
    font-family: "Microsoft YaHei UI", "Segoe UI", "PingFang SC", sans-serif;
    font-size: 13px;
    color: #1e1e1e;
}

QMainWindow {
    background: #f5f5f5;
}

/* ===== 侧边栏 — 深色 slate ===== */
#sidebar {
    background: #1e1e2e;
    min-width: 220px;
    max-width: 220px;
}

#sidebar QPushButton {
    background: transparent;
    color: #a0a0b0;
    border: none;
    border-radius: 6px;
    padding: 12px 16px;
    text-align: left;
    font-size: 14px;
}

#sidebar QPushButton:hover {
    background: #2a2a3e;
    color: #ffffff;
}

#sidebar QPushButton:checked {
    background: #2a2a3e;
    color: #ffffff;
    font-weight: 600;
}

/* ===== 内容区域 ===== */
#content-wrap {
    background: #f5f5f5;
}

#content-stack {
    background: transparent;
}

/* ===== 卡片容器 ===== */
.card {
    background: #ffffff;
    border: 1px solid #e8e8e8;
    border-radius: 8px;
    padding: 16px;
}

/* ===== 按钮 — 主强调蓝 ===== */
QPushButton {
    background: #4e9cf5;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 8px 24px;
    font-size: 13px;
    min-height: 20px;
}

QPushButton:hover {
    background: #3a8ae0;
}

QPushButton:pressed {
    background: #2e78cc;
}

QPushButton:disabled {
    background: #c0c0c0;
    color: #888888;
}

QPushButton#btn_secondary {
    background: #f0f0f0;
    color: #333333;
    border: 1px solid #d0d0d0;
}

QPushButton#btn_secondary:hover {
    background: #e5e5e5;
}

QPushButton#btn_secondary:pressed {
    background: #d8d8d8;
}

QPushButton#btn_danger {
    background: #e74c3c;
}

QPushButton#btn_danger:hover {
    background: #c0392b;
}

/* ===== 输入框 ===== */
QLineEdit, QTextEdit, QPlainTextEdit {
    border: 1px solid #d0d0d0;
    border-radius: 6px;
    padding: 8px 12px;
    background: #fafafa;
    selection-background-color: #4e9cf5;
    color: #1e1e1e;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border-color: #4e9cf5;
    background: #ffffff;
}

/* ===== 复选框 ===== */
QCheckBox {
    spacing: 8px;
    font-size: 13px;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 2px solid #c0c0c0;
    background: #ffffff;
}

QCheckBox::indicator:checked {
    background: #4e9cf5;
    border-color: #4e9cf5;
}

/* ===== 表格 ===== */
QTableWidget {
    border: 1px solid #e8e8e8;
    border-radius: 6px;
    gridline-color: #f0f0f0;
    selection-background-color: #e8f0fe;
    selection-color: #1e1e1e;
}

QTableWidget::item {
    padding: 8px 12px;
    border-bottom: 1px solid #f5f5f5;
}

QHeaderView::section {
    background: #fafafa;
    border: none;
    border-bottom: 2px solid #e8e8e8;
    padding: 10px 12px;
    font-weight: 600;
    color: #555555;
}

/* ===== 进度条 ===== */
QProgressBar {
    border: none;
    border-radius: 4px;
    background: #e8e8e8;
    height: 8px;
    text-align: center;
    font-size: 11px;
}

QProgressBar::chunk {
    background: #4e9cf5;
    border-radius: 4px;
}

/* ===== 滚动条（薄，自适应） ===== */
QScrollBar:vertical {
    background: transparent;
    width: 6px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #c0c0c0;
    border-radius: 3px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background: #a0a0a0;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    background: transparent;
    height: 6px;
}

QScrollBar::handle:horizontal {
    background: #c0c0c0;
    border-radius: 3px;
    min-width: 30px;
}

/* ===== 分组框 — 克制边框 ===== */
QGroupBox {
    font-weight: 600;
    border: 1px solid #e8e8e8;
    border-radius: 8px;
    margin-top: 12px;
    padding: 20px 16px 12px 16px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 16px;
    padding: 0 6px;
}

/* ===== 下拉框 ===== */
QComboBox {
    border: 1px solid #d0d0d0;
    border-radius: 6px;
    padding: 6px 12px;
    background: #fafafa;
    min-height: 24px;
}

QComboBox:focus {
    border-color: #4e9cf5;
}

QComboBox::drop-down {
    border: none;
    padding-right: 8px;
}

QComboBox QAbstractItemView {
    border: 1px solid #d0d0d0;
    border-radius: 6px;
    selection-background-color: #e8f0fe;
    padding: 4px;
}

/* ===== 标签页 ===== */
QTabWidget::pane {
    border: none;
    background: transparent;
}

QTabBar::tab {
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 8px 16px;
    margin-right: 4px;
    color: #888888;
    font-size: 13px;
}

QTabBar::tab:selected {
    color: #4e9cf5;
    border-bottom-color: #4e9cf5;
    font-weight: 600;
}

QTabBar::tab:hover {
    color: #333333;
}

/* ===== 消息弹窗 ===== */
QMessageBox {
    background: #ffffff;
}

QMessageBox QLabel {
    font-size: 13px;
    color: #1e1e1e;
}
"""

SIDEBAR_STYLE = """
#sidebar {
    background: #1e1e2e;
}
"""
