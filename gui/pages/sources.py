"""
数据源页面 — 配置和导入各平台聊天记录
"""
from pathlib import Path
import json

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFrame, QCheckBox, QMessageBox,
    QScrollArea, QGroupBox, QDialog, QComboBox
)
from PySide6.QtCore import Qt, QTimer


class SourceSection(QFrame):
    def __init__(self, title: str, icon: str, color: str = "#4e9cf5"):
        super().__init__()
        self.setObjectName("source-section")
        self.setStyleSheet(f"""
            #source-section {{
                background: #ffffff; border: 1px solid #e8e8e8;
                border-left: 3px solid {color}; border-radius: 8px;
            }}
        """)
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 16, 20, 16)
        header = QHBoxLayout()
        icon_lbl = QLabel(icon)
        icon_lbl.setStyleSheet("font-size: 20px;")
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size: 15px; font-weight: 600;")
        header.addWidget(icon_lbl)
        header.addWidget(title_lbl)
        header.addStretch()
        self.main_layout.addLayout(header)


class SourcesPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main = main_window
        self.collected_texts: dict[str, str] = {}
        self._setup_ui()

    def _setup_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(scroll_content)
        layout.setContentsMargins(32, 28, 32, 28)

        title = QLabel("📡 数据源配置")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        subtitle = QLabel("选择要分析的聊天记录来源，至少选择一个")
        subtitle.setStyleSheet("color: #888888; font-size: 13px; margin-bottom: 8px;")
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(20)

        # ==================== 钉钉 ====================
        dd_section = SourceSection("钉钉聊天记录", "📱", "#27ae60")
        dd_layout = dd_section.main_layout

        dd_status_row = QHBoxLayout()
        self.dd_status = QLabel("检测中…")
        self.dd_status.setStyleSheet("font-size: 12px; color: #888888;")
        self.dd_checkbox = QCheckBox("启用")
        self.dd_checkbox.setChecked(True)
        self.dd_checkbox.setStyleSheet("font-size: 13px;")
        self.dd_btn = QPushButton("检测钉钉状态")
        self.dd_btn.setStyleSheet("QPushButton { background: #f0f0f0; color: #333; border: 1px solid #d0d0d0; border-radius: 6px; padding: 6px 16px; font-size: 12px; } QPushButton:hover { background: #e5e5e5; }")
        self.dd_btn.clicked.connect(self._check_dingtalk)

        dd_status_row.addWidget(self.dd_status, 1)
        dd_status_row.addWidget(self.dd_checkbox)
        dd_status_row.addWidget(self.dd_btn)
        dd_hint = QLabel("自动解密本地钉钉数据库，无需任何操作")
        dd_hint.setStyleSheet("color: #aaaaaa; font-size: 11px;")

        dd_layout.addLayout(dd_status_row)
        dd_layout.addWidget(dd_hint)

        # 钉钉群选择
        self.dd_group_box = QGroupBox("选择要监控的群聊（勾选 = 纳入分析）")
        self.dd_group_box.setStyleSheet("""
            QGroupBox { font-size: 13px; font-weight: 700; color: #2c3e50;
                        border: 1px solid #c8d6e5; border-radius: 8px;
                        margin-top: 8px; padding-top: 20px; background: #fafbfc; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 8px; }
        """)
        self.dd_group_layout = QVBoxLayout(self.dd_group_box)
        self.dd_group_layout.setContentsMargins(12, 8, 12, 8)

        self.dd_group_tip = QLabel("点击「检测钉钉状态」加载群聊列表")
        self.dd_group_tip.setStyleSheet("color: #666666; font-size: 11px;")
        self.dd_group_layout.addWidget(self.dd_group_tip)

        dd_sa_row = QHBoxLayout()
        self.dd_select_all_btn = QPushButton("全选")
        self.dd_select_all_btn.setFixedWidth(60)
        self.dd_select_all_btn.setStyleSheet("QPushButton { background: #4e9cf5; color: white; font-weight: 600; border: none; border-radius: 4px; padding: 4px 10px; font-size: 11px; } QPushButton:hover { background: #3a8ae0; }")
        self.dd_select_all_btn.clicked.connect(self._dd_select_all)
        self.dd_deselect_all_btn = QPushButton("取消全选")
        self.dd_deselect_all_btn.setFixedWidth(80)
        self.dd_deselect_all_btn.setStyleSheet("QPushButton { background: #e8e8e8; color: #2c3e50; font-weight: 600; border: 1px solid #ccc; border-radius: 4px; padding: 4px 10px; font-size: 11px; } QPushButton:hover { background: #d5d5d5; }")
        self.dd_deselect_all_btn.clicked.connect(self._dd_deselect_all)
        dd_sa_row.addWidget(self.dd_select_all_btn)
        dd_sa_row.addWidget(self.dd_deselect_all_btn)
        dd_sa_row.addStretch()
        self.dd_group_layout.addLayout(dd_sa_row)

        self.dd_checkbox_container = QWidget()
        self.dd_checkbox_layout = QVBoxLayout(self.dd_checkbox_container)
        self.dd_checkbox_layout.setContentsMargins(0, 0, 0, 0)
        self.dd_checkbox_layout.setSpacing(2)
        self.dd_group_checkboxes: dict[str, QCheckBox] = {}
        self.dd_group_scroll = QScrollArea()
        self.dd_group_scroll.setWidgetResizable(True)
        self.dd_group_scroll.setMinimumHeight(300)
        self.dd_group_scroll.setMaximumHeight(500)
        self.dd_group_scroll.setFrameShape(QFrame.NoFrame)
        self.dd_group_scroll.setStyleSheet("QScrollArea { background: transparent; border: 1px solid #eee; border-radius: 4px; } QScrollBar:vertical { width: 8px; background: #f5f5f5; } QScrollBar::handle:vertical { background: #ddd; border-radius: 4px; min-height: 30px; } QScrollBar::handle:vertical:hover { background: #bbb; } QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }")
        self.dd_group_scroll.setWidget(self.dd_checkbox_container)
        self.dd_group_layout.addWidget(self.dd_group_scroll)

        dd_bl_row = QHBoxLayout()
        self.dd_blacklist_label = QLabel("屏蔽某些群的消息")
        self.dd_blacklist_label.setStyleSheet("color: #888888; font-size: 10px;")
        self.dd_blacklist_btn = QPushButton("🛑 管理黑名单")
        self.dd_blacklist_btn.setFixedWidth(130)
        self.dd_blacklist_btn.setStyleSheet("QPushButton { background: #e74c3c; color: white; font-weight: 600; border: none; border-radius: 4px; padding: 6px 14px; font-size: 12px; } QPushButton:hover { background: #c0392b; }")
        self.dd_blacklist_btn.clicked.connect(self._manage_dd_blacklist)
        dd_bl_row.addWidget(self.dd_blacklist_label, 1)
        dd_bl_row.addWidget(self.dd_blacklist_btn)
        self.dd_group_layout.addLayout(dd_bl_row)

        dd_layout.addWidget(self.dd_group_box)
        layout.addWidget(dd_section)
        layout.addSpacing(12)

        # ==================== ZJU ====================
        zju_section = SourceSection("浙大学术数据", "🎓", "#e67e22")
        zju_layout = zju_section.main_layout
        self.zju_status = QLabel("检测中…")
        self.zju_status.setStyleSheet("font-size: 12px; color: #888888;")
        self.zju_checkbox = QCheckBox("启用")
        self.zju_checkbox.setChecked(True)
        self.zju_btn = QPushButton("检测登录状态")
        self.zju_btn.setStyleSheet("QPushButton { background: #f0f0f0; color: #333; border: 1px solid #d0d0d0; border-radius: 6px; padding: 6px 16px; font-size: 12px; } QPushButton:hover { background: #e5e5e5; }")
        self.zju_btn.clicked.connect(self._check_zju)

        zju_row = QHBoxLayout()
        zju_row.addWidget(self.zju_status, 1)
        zju_row.addWidget(self.zju_checkbox)
        zju_row.addWidget(self.zju_btn)
        zju_layout.addLayout(zju_row)
        zju_info = QLabel("自动拉取：考试安排、作业DDL、课程活动")
        zju_info.setStyleSheet("color: #aaaaaa; font-size: 11px;")
        zju_layout.addWidget(zju_info)
        layout.addWidget(zju_section)
        layout.addSpacing(24)



        # ==================== 底部 ====================
        action_row = QHBoxLayout()
        action_row.addStretch()
        self.clear_btn = QPushButton("清空已导入数据")
        self.clear_btn.setStyleSheet("QPushButton { background: #f0f0f0; color: #333; border: 1px solid #d0d0d0; border-radius: 6px; padding: 10px 24px; font-size: 13px; } QPushButton:hover { background: #e5e5e5; }")
        self.clear_btn.clicked.connect(self._clear_all)
        self.go_btn = QPushButton("▶  切换到分析页")
        self.go_btn.setStyleSheet("QPushButton { background: #4e9cf5; color: white; border: none; border-radius: 8px; padding: 12px 36px; font-size: 15px; font-weight: 600; } QPushButton:hover { background: #3a8ae0; } QPushButton:disabled { background: #c0c0c0; }")
        self.go_btn.clicked.connect(self._go_analysis)
        action_row.addWidget(self.clear_btn)
        action_row.addSpacing(12)
        action_row.addWidget(self.go_btn)
        layout.addLayout(action_row)
        layout.addStretch()

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)
        scroll.setWidget(scroll_content)

    def on_activate(self):
        """首次激活时检测一次，之后用缓存"""
        if not hasattr(self, '_checked') or not self._checked:
            self._checked = True
            QTimer.singleShot(100, self._check_zju)
            QTimer.singleShot(200, self._check_dingtalk)

    def has_data(self) -> bool:
        return True

    # ====== 钉钉 ======

    def _check_dingtalk(self):
        try:
            from adapters.dingtalk import DingTalkAdapter
            dd = DingTalkAdapter()
            ok, msg = dd.is_available
            self.dd_status.setText(f"{'✅' if ok else '❌'} {msg}")
            self.dd_status.setStyleSheet(f"font-size: 12px; color: {'#27ae60' if ok else '#e74c3c'};")
            if ok:
                self._load_dingtalk_groups(dd)
        except Exception as e:
            self.dd_status.setText(f"❌ {str(e)[:50]}")
            self.dd_status.setStyleSheet("font-size: 12px; color: #e74c3c;")

    def _load_dingtalk_groups(self, dd):
        convs = dd.get_conversations()

        for cb in self.dd_group_checkboxes.values():
            self.dd_checkbox_layout.removeWidget(cb)
            cb.deleteLater()
        self.dd_group_checkboxes.clear()

        if not convs:
            self.dd_group_tip.setText("⚠️ 未找到群聊")
            return

        self.dd_group_tip.setText(f"共 {len(convs)} 个群聊")
        for c in convs:
            title = c.get("title", "?")
            cb = QCheckBox(f"  {title}")
            cb.setChecked(True)
            cb.setStyleSheet("font-size: 11px; font-weight: 600; padding: 3px 0; color: #2c3e50;")
            self.dd_group_checkboxes[title] = cb
            self.dd_checkbox_layout.addWidget(cb)

    def _dd_select_all(self):
        for cb in self.dd_group_checkboxes.values():
            cb.setChecked(True)

    def _dd_deselect_all(self):
        for cb in self.dd_group_checkboxes.values():
            cb.setChecked(False)

    # ====== 钉钉黑名单 ======

    def _manage_dd_blacklist(self):
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QCheckBox, QPushButton, QLabel, QScrollArea, QWidget
        import json
        from pathlib import Path

        dialog = QDialog(self)
        dialog.setWindowTitle("🛑 钉钉黑名单管理")
        dialog.setMinimumWidth(550)
        dialog.setMinimumHeight(450)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("勾选的群聊将被屏蔽，不会出现在分析中："))

        from adapters.dingtalk import DingTalkAdapter
        dd = DingTalkAdapter()
        dd.is_available
        convs_sorted = sorted(dd.get_conversations(), key=lambda c: int(c.get("lastMid", 0) or 0), reverse=True)

        settings_path = Path(__file__).parent.parent / "settings.json"
        blacklist = []
        if settings_path.exists():
            try:
                with open(settings_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                blacklist = cfg.get("dingtalk", {}).get("session_list", [])
            except:
                pass

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(4, 4, 4, 4)
        scroll_layout.setSpacing(2)
        bl_checkboxes = {}

        if not convs_sorted:
            msg = QLabel("⚠️ 未读取到钉钉会话")
            msg.setStyleSheet("color: #e74c3c; font-size: 12px; padding: 12px;")
            scroll_layout.addWidget(msg)
        else:
            tip = QLabel(f"💡 消息最多的前 {min(30, len(convs_sorted))} 个群已自动勾选推荐屏蔽")
            tip.setStyleSheet("color: #888; font-size: 11px; padding: 4px 0 8px 0;")
            scroll_layout.addWidget(tip)
            top_n = min(30, len(convs_sorted))
            for i, c in enumerate(convs_sorted):
                title = c.get("title", "未知")
                cid = c.get("cid", "")
                is_blocked = any(k in title for k in blacklist)
                is_recommended = i < top_n and not is_blocked
                label = f"  {'💬 ' if is_recommended else '  '}{title}"
                cb = QCheckBox(label)
                cb.setChecked(is_blocked or is_recommended)
                if is_recommended:
                    cb.setStyleSheet("font-size: 11px; padding: 3px 0; color: #e67e22; font-weight: 600;")
                else:
                    cb.setStyleSheet("font-size: 11px; padding: 3px 0;")
                bl_checkboxes[cid] = (title, cb)
                scroll_layout.addWidget(cb)
        scroll_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(250)
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)

        btn_row = QHBoxLayout()
        sa = QPushButton("全选")
        sa.setStyleSheet("QPushButton { background: #4e9cf5; color: white; border: none; border-radius: 4px; padding: 4px 14px; font-size: 12px; } QPushButton:hover { background: #3a8ae0; }")
        def select_all(): [c.setChecked(True) for _, c in bl_checkboxes.values()]
        sa.clicked.connect(select_all)
        da = QPushButton("取消全选")
        da.setStyleSheet("QPushButton { background: #e8e8e8; color: #2c3e50; border: 1px solid #ccc; border-radius: 4px; padding: 4px 14px; font-size: 12px; } QPushButton:hover { background: #d5d5d5; }")
        def deselect_all(): [c.setChecked(False) for _, c in bl_checkboxes.values()]
        da.clicked.connect(deselect_all)
        btn_row.addWidget(sa)
        btn_row.addWidget(da)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        action_row = QHBoxLayout()
        action_row.addStretch()
        save_btn = QPushButton("💾 保存")
        save_btn.setStyleSheet("QPushButton { background: #4e9cf5; color: white; border: none; border-radius: 4px; padding: 8px 24px; font-weight: 600; font-size: 13px; } QPushButton:hover { background: #3a8ae0; }")
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet("QPushButton { background: #e8e8e8; color: #2c3e50; font-weight: 600; border: 1px solid #ccc; border-radius: 4px; padding: 8px 24px; font-size: 13px; } QPushButton:hover { background: #d5d5d5; }")
        action_row.addWidget(cancel_btn)
        action_row.addWidget(save_btn)
        layout.addLayout(action_row)

        def do_save():
            new_bl = [title for title, cb in bl_checkboxes.values() if cb.isChecked()]
            cfg = {}
            if settings_path.exists():
                with open(settings_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
            if "dingtalk" not in cfg:
                cfg["dingtalk"] = {}
            cfg["dingtalk"]["session_list"] = new_bl
            with open(settings_path, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2, ensure_ascii=False)
            dialog.accept()

        save_btn.clicked.connect(do_save)
        cancel_btn.clicked.connect(dialog.reject)
        dialog.exec()

    # ====== 浙大学术 ======

    def _check_zju(self):
        try:
            from adapters.zju_scholar import ZJUScholarAdapter
            zju = ZJUScholarAdapter()
            ok, msg = zju.is_available
            self.zju_status.setText(f"{'✅' if ok else '❌'} {msg}")
            self.zju_status.setStyleSheet(f"font-size: 12px; color: {'#27ae60' if ok else '#e74c3c'};")
        except Exception as e:
            self.zju_status.setText(f"❌ {str(e)[:50]}")
            self.zju_status.setStyleSheet("font-size: 12px; color: #e74c3c;")

    def _clear_all(self):
        self.collected_texts.clear()
        self.main.collected_texts.clear()

    def _go_analysis(self):
        """切换到分析页"""
        self.main._switch_page(self.main.PAGE_ANALYSIS)

    def _on_analyze(self):
        has_dd = self.dd_checkbox.isChecked()
        has_zju = self.zju_checkbox.isChecked()

        if not has_dd and not has_zju:
            QMessageBox.warning(self, "无数据", "请至少启用一个数据源")
            return

        dd_selected = []
        if has_dd and self.dd_group_checkboxes:
            dd_selected = [n for n, cb in self.dd_group_checkboxes.items() if cb.isChecked()]

        config = {
            "use_dingtalk": has_dd,
            "use_zju": has_zju,
            "dd_text": "",
            "dd_selected": dd_selected if has_dd else [],
        }
        self.main._analysis_config = config
        self.main.start_analysis()
