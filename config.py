"""
配置管理 — 本地持久化 + 环境变量覆盖
设置保存在项目目录下的 settings.json，重启自动加载
"""

import json
import os
from pathlib import Path

# 设置文件路径（项目目录下）
SETTINGS_FILE = Path(__file__).parent / "settings.json"


def _load_settings() -> dict:
    """从本地文件加载设置"""
    if SETTINGS_FILE.exists():
        try:
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def _save_settings(data: dict):
    """保存设置到本地文件"""
    SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_api_config(provider: str, api_key: str, model: str, base_url: str = ""):
    """
    保存 API 配置到本地文件
    provider: "anthropic" / "openai" / "deepseek" / "gemini" / "openai-compat"
    """
    settings = _load_settings()
    settings["llm"] = {
        "provider": provider,
        "api_key": api_key,
        "model": model,
        "base_url": base_url,
    }
    _save_settings(settings)
    # 同时写入环境变量（当前会话生效）
    _set_env_from_config(provider, api_key, model, base_url)


def save_zju_account(username: str, password: str):
    """保存浙大账号"""
    settings = _load_settings()
    settings["zju"] = {"username": username, "password": password}
    _save_settings(settings)




def _set_env_from_config(provider: str, api_key: str, model: str, base_url: str = ""):
    """将配置写入环境变量（当前会话有效）"""
    # 清理所有 key
    os.environ.pop("ANTHROPIC_API_KEY", None)
    os.environ.pop("OPENAI_API_KEY", None)
    os.environ.pop("DEEPSEEK_API_KEY", None)
    os.environ.pop("GEMINI_API_KEY", None)
    os.environ.pop("DEEPSEEK_BASE_URL", None)
    os.environ.pop("OPENAI_BASE_URL", None)

    if provider == "anthropic" and api_key:
        os.environ["ANTHROPIC_API_KEY"] = api_key
    elif provider == "openai" and api_key:
        os.environ["OPENAI_API_KEY"] = api_key
    elif provider == "deepseek" and api_key:
        os.environ["DEEPSEEK_API_KEY"] = api_key
        os.environ["DEEPSEEK_BASE_URL"] = base_url or "https://api.deepseek.com/v1"
    elif provider == "gemini" and api_key:
        os.environ["GEMINI_API_KEY"] = api_key
    elif provider == "openai-compat" and api_key:
        os.environ["OPENAI_API_KEY"] = api_key
        if base_url:
            os.environ["OPENAI_BASE_URL"] = base_url

    if model:
        os.environ["TODO_MODEL"] = model


def get_config():
    """
    获取配置（本地文件 → 环境变量覆盖 → 默认值）
    优先级: 环境变量 > 本地文件 > 默认值
    """
    settings = _load_settings()
    llm_cfg = settings.get("llm", {})

    # 如果本地文件有但环境变量没有，自动注入环境变量
    if llm_cfg.get("api_key") and not any([
        os.getenv("ANTHROPIC_API_KEY"),
        os.getenv("OPENAI_API_KEY"),
        os.getenv("DEEPSEEK_API_KEY"),
        os.getenv("GEMINI_API_KEY"),
    ]):
        _set_env_from_config(
            llm_cfg.get("provider", ""),
            llm_cfg.get("api_key", ""),
            llm_cfg.get("model", ""),
            llm_cfg.get("base_url", ""),
        )
        # 重新读取注入后的值
        llm_cfg = _load_settings().get("llm", {})

    # 构建最终配置
    # 环境变量优先
    provider = "deepseek" if os.getenv("DEEPSEEK_API_KEY") else (
              "openai" if os.getenv("OPENAI_API_KEY") else (
              "anthropic" if os.getenv("ANTHROPIC_API_KEY") else (
              "gemini" if os.getenv("GEMINI_API_KEY") else (
              llm_cfg.get("provider", "anthropic")))))

    model = os.getenv("TODO_MODEL") or llm_cfg.get("model", "claude-sonnet-4-6")
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("DEEPSEEK_API_KEY") or os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY") or llm_cfg.get("api_key", "")
    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("DEEPSEEK_BASE_URL") or llm_cfg.get("base_url", "")

    # 自动检测 zju-scholar 路径
    home = Path.home()
    zju_dir = home / ".claude" / "skills" / "zju-scholar"

    return {
        "llm": {
            "provider": provider,
            "model": model,
            "api_key": api_key,
            "base_url": base_url,
            "max_tokens": 4096,
        },
        "dingtalk": {
            "enabled": True,
            "import_dir": settings.get("dingtalk", {}).get("import_dir", ""),
        },
        "zju_scholar": {
            "enabled": True,
            "skills_dir": str(zju_dir) if zju_dir.exists() else "",
        },
        "zju": settings.get("zju", {}),
    }
