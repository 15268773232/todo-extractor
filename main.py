#!/usr/bin/env python3
"""
待办提取器 — Todo Extractor
从钉钉、浙大学术数据中提取待办事项的 Windows 桌面工具

用法:
    python main.py          # 启动 GUI
    python main.py --cli    # 命令行模式（快速分析）
"""

import sys
import os
import argparse
from pathlib import Path

# 确保项目根目录在 path 中
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))


def run_gui():
    """启动图形界面"""
    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt
    except ImportError:
        print("需要安装 PySide6: pip install PySide6")
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setApplicationName("Todo Extractor")
    app.setOrganizationName("TodoExtractor")

    # HiDPI 支持
    app.setStyle("Fusion")

    # 窗口图标
    try:
        from PySide6.QtGui import QIcon
        icon_path = ROOT / "resources" / "icon.png"
        if icon_path.exists():
            app.setWindowIcon(QIcon(str(icon_path)))
    except Exception:
        pass

    from gui.main_window import MainWindow
    window = MainWindow()
    window.show()

    sys.exit(app.exec())


def run_cli():
    """命令行快速分析模式"""
    print("=" * 50)
    print("  待办提取器 — CLI 模式")
    print("=" * 50)

    from datetime import datetime

    # 检查配置
    from config import get_config
    cfg = get_config()
    api_key = (os.getenv("ANTHROPIC_API_KEY", "") or
               os.getenv("OPENAI_API_KEY", "") or
               os.getenv("DEEPSEEK_API_KEY", "") or
               os.getenv("GEMINI_API_KEY", "") or
               cfg["llm"]["api_key"])
    if not api_key:
        print("\n⚠️  未设置 API Key")
        print("   请设置环境变量: ANTHROPIC_API_KEY / OPENAI_API_KEY / DEEPSEEK_API_KEY / GEMINI_API_KEY")
        print("   或运行 python main.py 启动 GUI 配置\n")
        return

    print(f"  模型: {cfg['llm']['model']}")
    print()

    all_texts = {}

    # 1. 钉钉
    if cfg.get("dingtalk", {}).get("enabled", True):
        print("[1/2] 读取钉钉聊天记录…")
        try:
            from adapters.dingtalk import DingTalkAdapter
            dd = DingTalkAdapter()
            ok, msg = dd.is_available
            if ok:
                text = dd.chat_text_for_analysis()
                if text:
                    all_texts["钉钉"] = text
                    print(f"  ✅ 已读取 {len(text)} 字符")
                else:
                    print("  ⚠️  未读取到消息")
            else:
                print(f"  ⚠️  {msg}")
        except Exception as e:
            print(f"  ❌ {e}")

    # 2. ZJU
    if cfg["zju_scholar"]["enabled"]:
        print("[2/2] 获取浙大学术数据…")
        try:
            from adapters.zju_scholar import ZJUScholarAdapter
            zju = ZJUScholarAdapter()
            text = zju.chat_text_for_analysis()
            if text:
                all_texts["浙大学术"] = text
                print(f"  ✅ 已获取 {len(text)} 字符")
            else:
                print("  ⚠️  未获取到数据（登录过期？）")
        except Exception as e:
            print(f"  ❌ {e}")

    if not all_texts:
        print("\n⚠️  没有可分析的数据")
        return

    # 4. LLM 分析
    total_chars = sum(len(t) for t in all_texts.values())
    print(f"\n📦 共 {len(all_texts)} 个数据源，{total_chars} 字符")
    print("🤖 正在分析待办事项…")

    from engine.analyzer import Analyzer, format_todos_for_display
    analyzer = Analyzer(
        api_key=cfg["llm"]["api_key"],
        model=cfg["llm"]["model"],
        provider=cfg["llm"]["provider"],
    )

    all_items = []
    for source, text in all_texts.items():
        print(f"  → 分析 {source}…")
        items = analyzer.analyze(text, source)
        all_items.extend(items)

    print(f"\n✅ 完成！提取到 {len(all_items)} 条待办事项\n")
    print(format_todos_for_display(all_items))

    # 保存到文件
    output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    out_path = output_dir / f"todos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(format_todos_for_display(all_items))
    print(f"\n📁 已保存到: {out_path}")


def main():
    parser = argparse.ArgumentParser(description="待办提取器")
    parser.add_argument("--cli", action="store_true", help="命令行模式（快速分析）")
    args = parser.parse_args()

    if args.cli:
        run_cli()
    else:
        run_gui()


if __name__ == "__main__":
    main()
