"""
分析页面 — 时间范围选择 + 执行分析
"""
import time
from datetime import datetime
from collections import defaultdict
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QProgressBar, QTextEdit, QComboBox
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer


class AnalysisWorker(QThread):
    progress = Signal(str)
    finished = Signal(object)
    error = Signal(str)

    def __init__(self, config: dict):
        super().__init__()
        self.config = config

    def run(self):
        try:
            all_texts = {}
            cfg = self.config
            time_range = cfg.get("time_range_days", 7)

            self.progress.emit("正在收集数据源…")

            # 1. 钉钉
            if cfg.get("use_dingtalk"):
                self.progress.emit("📱 读取钉钉聊天记录…")
                try:
                    from adapters.dingtalk import DingTalkAdapter
                    dd = DingTalkAdapter()
                    ok, msg = dd.is_available
                    if ok:
                        msgs = dd.extract_messages(max_per_chat=100)
                        dd_selected = cfg.get("dd_selected", [])
                        if dd_selected:
                            msgs = [m for m in msgs if m.source in dd_selected]
                        if time_range > 0:
                            now_dt = datetime.now()
                            from datetime import timedelta
                            cutoff = now_dt - timedelta(days=time_range)
                            def _dd_parse(t):
                                try:
                                    parts = t.split(" ")[0].split("-")
                                    return datetime(now_dt.year, int(parts[0]), int(parts[1]))
                                except: return now_dt
                            msgs = [m for m in msgs if m.time and _dd_parse(m.time) >= cutoff]
                        if msgs:
                            lines = [f"# 钉钉聊天记录（{datetime.now().strftime('%Y-%m-%d')}）", ""]
                            by_src = defaultdict(list)
                            for m in msgs: by_src[m.source].append(m)
                            for s, g in by_src.items():
                                lines.append(f"## {s} ({len(g)} 条)")
                                for m in g[:60]: lines.append(f"[{m.time}] {m.sender}: {m.content}")
                                lines.append("")
                            all_texts["钉钉"] = "\n".join(lines)
                            self.progress.emit(f"✅ 钉钉: 已获取")
                        else:
                            self.progress.emit("⚠️ 钉钉: 未读取到聊天记录")
                    else:
                        self.progress.emit(f"⚠️ 钉钉: {msg}")
                except Exception as e:
                    self.progress.emit(f"❌ 钉钉: {str(e)[:60]}")

            # 2. 浙大学术
            if cfg.get("use_zju"):
                self.progress.emit("🔍 查询浙大学术数据…")
                try:
                    from adapters.zju_scholar import ZJUScholarAdapter
                    zju = ZJUScholarAdapter()
                    text = zju.chat_text_for_analysis()
                    if text:
                        all_texts["浙大学术"] = text
                        self.progress.emit(f"✅ 浙大学术: {len(text)} 字符")
                    else:
                        self.progress.emit("⚠️ 浙大学术: 未获取到数据")
                except Exception as e:
                    self.progress.emit(f"❌ 浙大学术: {str(e)[:50]}")

            if not all_texts:
                self.error.emit("没有可分析的数据，请先在数据源页导入聊天记录")
                return

            total_chars = sum(len(t) for t in all_texts.values())
            self.progress.emit(f"📦 共 {len(all_texts)} 个数据源，{total_chars} 字符")

            self.progress.emit("🤖 正在调用 AI 分析待办事项…")
            from engine.analyzer import Analyzer
            from config import get_config
            cfg2 = get_config()
            analyzer = Analyzer(
                api_key=cfg2["llm"]["api_key"],
                model=cfg2["llm"]["model"],
                provider=cfg2["llm"]["provider"],
            )

            all_items = []
            for src_name, text in all_texts.items():
                self.progress.emit(f"📝 分析 {src_name} ({len(text)} 字符)…")
                chunk_size = 30000
                if len(text) > chunk_size:
                    for j, chunk in enumerate([text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]):
                        self.progress.emit(f"  → 第 {j+1} 段…")
                        all_items.extend(analyzer.analyze(chunk, src_name))
                else:
                    all_items.extend(analyzer.analyze(text, src_name))

            self.progress.emit(f"✅ 完成！共 {len(all_items)} 条待办事项")
            time.sleep(0.5)
            self.finished.emit((all_items, all_texts))

        except Exception as e:
            self.error.emit(f"分析失败: {str(e)}")

class AnalysisPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main = main_window
        self.worker = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setAlignment(Qt.AlignCenter)

        # 标题
        self.title = QLabel("🔄 分析")
        self.title.setStyleSheet("font-size: 22px; font-weight: 700;")
        self.title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title)
        layout.addSpacing(8)

        subtitle = QLabel("在「数据源」页选择来源，在这里设定时间范围并开始分析")
        subtitle.setStyleSheet("color: #888888; font-size: 12px;")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)
        layout.addSpacing(20)

        # 时间范围选择
        time_row = QHBoxLayout()
        time_row.addStretch()
        time_row.addWidget(QLabel("⏱ 分析时间范围:"))
        self.time_combo = QComboBox()
        self.time_combo.addItems(["最近 3 天", "最近 1 周", "最近 2 周", "最近 1 个月", "全部"])
        self.time_combo.setCurrentIndex(1)
        self.time_combo.setStyleSheet("QComboBox { border: 1px solid #ccc; border-radius: 4px; padding: 6px 12px; font-size: 12px; min-width: 120px; } QComboBox:hover { border-color: #4e9cf5; }")
        time_row.addWidget(self.time_combo)
        time_row.addStretch()
        layout.addLayout(time_row)
        layout.addSpacing(20)

        # 开始按钮
        self.start_btn = QPushButton("🚀  开始分析")
        self.start_btn.setMinimumSize(280, 56)
        self.start_btn.setStyleSheet("""
            QPushButton { background: #4e9cf5; color: white; border: none; border-radius: 10px;
                         font-size: 18px; font-weight: 600; }
            QPushButton:hover { background: #3a8ae0; }
            QPushButton:disabled { background: #c0c0c0; }
        """)
        self.start_btn.clicked.connect(self._on_start)
        btn_wrap = QHBoxLayout()
        btn_wrap.addStretch()
        btn_wrap.addWidget(self.start_btn)
        btn_wrap.addStretch()
        layout.addWidget(QLabel(""))  # spacer via empty label
        layout.addLayout(btn_wrap)

        # 进度条（初始隐藏）
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setFixedWidth(400)
        self.progress_bar.setTextVisible(False)
        pw = QHBoxLayout(); pw.addStretch(); pw.addWidget(self.progress_bar); pw.addStretch()
        self.progress_widget = pw  # keep reference
        self.progress_container = QWidget()
        pc_layout = QVBoxLayout(self.progress_container)
        pc_layout.addLayout(pw)
        self.progress_container.setVisible(False)
        layout.addWidget(self.progress_container)

        # 日志区域（初始隐藏）
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setMaximumWidth(600)
        self.log_area.setMaximumHeight(300)
        self.log_area.setStyleSheet("""
            QTextEdit { border: 1px solid #e8e8e8; border-radius: 8px; padding: 16px;
                       background: #fafbfc; font-size: 12px; color: #555555; }
        """)
        lw = QHBoxLayout(); lw.addStretch(); lw.addWidget(self.log_area); lw.addStretch()
        self.log_container = QWidget()
        lc_layout = QVBoxLayout(self.log_container)
        lc_layout.addLayout(lw)
        self.log_container.setVisible(False)
        layout.addWidget(self.log_container)

        # 取消按钮（初始隐藏）
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setFixedWidth(120)
        self.cancel_btn.setStyleSheet("QPushButton { background: #f0f0f0; color: #333; border: 1px solid #d0d0d0; border-radius: 6px; padding: 8px 24px; } QPushButton:hover { background: #e5e5e5; }")
        self.cancel_btn.clicked.connect(self._cancel)
        cw = QHBoxLayout(); cw.addStretch(); cw.addWidget(self.cancel_btn); cw.addStretch()
        self.cancel_container = QWidget()
        cc_layout = QVBoxLayout(self.cancel_container)
        cc_layout.addLayout(cw)
        self.cancel_container.setVisible(False)
        layout.addWidget(self.cancel_container)

        layout.addStretch()

    def set_time_range(self, days: int):
        """首页设置的时间范围"""
        map_rev = {3: 0, 7: 1, 14: 2, 30: 3, 0: 4}
        idx = map_rev.get(days, 1)
        self.time_combo.setCurrentIndex(idx)

    def run_analysis(self):
        self._on_start()

    def _on_start(self):
        """从 sources 页读取配置 + 时间范围，启动分析"""
        sources = self.main.pages.get(self.main.PAGE_SOURCES)
        has_dd = False; has_zju = False
        dd_selected = []

        if sources:
            has_dd = sources.dd_checkbox.isChecked()
            has_zju = sources.zju_checkbox.isChecked()

        time_idx = self.time_combo.currentIndex()
        time_days = [3, 7, 14, 30, 0][time_idx]

        config = {
            "use_dingtalk": has_dd,
            "use_zju": has_zju,
            "dd_selected": dd_selected if has_dd else [],
            "time_range_days": time_days,
        }

        if not has_dd and not has_zju:
            self._log("❌ 请先在数据源页启用至少一个数据源")
            return

        self._start_worker(config)

    def _start_worker(self, config):
        self.start_btn.setVisible(False)
        self.progress_container.setVisible(True)
        self.log_container.setVisible(True)
        self.cancel_container.setVisible(True)
        self.progress_bar.setRange(0, 0)
        self.log_area.clear()
        self.title.setText("🔄 分析中")
        self._log("准备开始分析…")

        self.worker = AnalysisWorker(config)
        self.worker.progress.connect(self._log)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _log(self, msg: str):
        self.log_area.append(f"  {msg}")

    def _on_finished(self, result):
        items, texts = result
        self._log(f"\n✅ 完成！提取到 {len(items)} 条待办事项")
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(1)
        self.title.setText("✅ 分析完成")
        QTimer.singleShot(800, lambda: self.main.show_results(items, texts))

    def _on_error(self, msg: str):
        self._log(f"\n❌ {msg}")
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)
        self.title.setText("❌ 分析失败")

    def _cancel(self):
        if self.worker and self.worker.isRunning():
            self.worker.terminate()
            self._log("⏹ 已取消")
            self._reset_ui()

    def _reset_ui(self):
        self.start_btn.setVisible(True)
        self.progress_container.setVisible(False)
        self.log_container.setVisible(False)
        self.cancel_container.setVisible(False)
        self.title.setText("🔄 分析")
