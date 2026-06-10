"""
LLM 分析引擎 — 将聊天文本交给大模型，提取结构化待办事项

支持 Anthropic Claude / OpenAI / DeepSeek / Google Gemini / OpenAI 兼容 API
"""

import json
import os
from datetime import datetime
from typing import Optional

from .models import TodoItem, AnalysisResult

# 分析提示词（中文，针对代办提取优化）
ANALYSIS_PROMPT = """你是一个智能待办事项提取助手。请从以下聊天记录中提取所有需要用户处理的事项。

## 提取范围
1. 🎓 **学业任务**：作业、考试、小组项目、论文、实验报告、课程设计
2. 📅 **日程安排**：会议、约定、活动、面试
3. 💬 **需要回复**：未回答的问题、需要确认的消息、待回复的人
4. ⏰ **截止日期**：各种 deadline、DDL
5. 📋 **其他待办**：购买物品、办理手续、代取快递、提醒事项

## 输出要求
对于每一条待办事项，提取以下字段并用 JSON 数组格式输出：
- title (必填): 事项标题，简洁明了，10个字以内
- description: 详细描述，包含上下文
- source_detail: 来源 — 哪个群/联系人/课程说的
- deadline: 截止日期（如果有，格式 YYYY-MM-DD，没有则填 null）
- priority: 优先级，仅限 "高"/"中"/"低" 三者之一
- category: 分类，仅限 "学业"/"工作"/"生活"/"社交"/"其他" 五者之一

## 注意事项
- **宁少勿错**：只有明确是待办事项时才提取，模糊的不要强行提取
- **去重**：同一件事多人提及只保留一条
- **时效性**：已经过期的事件不要提取
- **上下文**：结合对话语境判断是否为待办

聊天记录：
=====
{chat_text}
=====

请只输出 JSON 数组，不要其他文字。无待办事项时输出 []。
"""


class Analyzer:
    """分析引擎 — 调用 LLM 提取待办事项"""

    def __init__(self, api_key: str = "", model: str = "claude-sonnet-4-6", provider: str = ""):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "") or os.getenv("ANTHROPIC_API_KEY", "") or os.getenv("DEEPSEEK_API_KEY", "") or os.getenv("OPENAI_API_KEY", "")
        self.model = model
        self.provider = provider or self._detect_provider()
        self._base_url = os.getenv("DEEPSEEK_BASE_URL", "") or os.getenv("OPENAI_BASE_URL", "")

    def _detect_provider(self) -> str:
        """自动推断 provider"""
        if os.getenv("ANTHROPIC_API_KEY"): return "anthropic"
        if os.getenv("GEMINI_API_KEY"): return "gemini"
        if os.getenv("DEEPSEEK_API_KEY"): return "deepseek"
        if os.getenv("DEEPSEEK_BASE_URL"): return "deepseek"
        if os.getenv("OPENAI_BASE_URL"): return "openai-compat"
        if os.getenv("OPENAI_API_KEY"): return "openai"
        if self.api_key.startswith("sk-ant"): return "anthropic"
        if self.api_key.startswith("AIza"): return "gemini"
        return "openai"

    def _build_prompt(self, chat_text: str) -> str:
        return ANALYSIS_PROMPT.format(chat_text=chat_text)

    def _call_gemini(self, prompt: str) -> str:
        """调用 Google Gemini API"""
        import httpx
        api_key = self.api_key
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={api_key}"
        resp = httpx.post(url, json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 8192},
        }, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError(f"Gemini 返回空: {data}")
        text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        return text.strip()

    def _call_anthropic(self, prompt: str) -> str:
        """调用 Anthropic Claude API"""
        try:
            import anthropic
        except ImportError:
            raise RuntimeError("请先安装 anthropic 库: pip install anthropic")

        client = anthropic.Anthropic(api_key=self.api_key)
        resp = client.messages.create(
            model=self.model,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.content[0].text

    def _call_openai(self, prompt: str) -> str:
        """调用 OpenAI 兼容 API（DeepSeek / OpenAI / 其他）"""
        import httpx
        base_url = self._base_url or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

        # deepseek-reasoner 是推理模型，思考过程占用大量 tokens，需要更大的 max_tokens
        is_reasoner = "reasoner" in self.model.lower()

        resp = httpx.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 65536 if is_reasoner else 32768,
            },
            timeout=180 if is_reasoner else 120,
        )
        resp.raise_for_status()
        data = resp.json()
        choice = data["choices"][0]["message"]

        # deepseek-reasoner: content 可能是 null，实际内容在 reasoning_content + content 拼接
        # 有时 reasoning 也在 content 字段里，最终答案在结尾
        content = choice.get("content") or ""
        reasoning = choice.get("reasoning_content") or ""

        full = (reasoning + "\n" + content) if reasoning else content
        return full.strip()

    def _parse_json(self, text: str) -> list[dict]:
        """从 LLM 回复中解析 JSON（兼容截断、推理过程前置等各种情况）"""
        text = text.strip()
        import re

        # 尝试各种方式
        for extractor in [
            self._parse_direct,
            self._parse_code_block,
            self._parse_array_braces,
            self._parse_object_braces,
            self._parse_truncated_array,
        ]:
            result = extractor(text)
            if result is not None:
                return result

        raise ValueError(f"无法解析 LLM 输出为 JSON:\n{text[:500]}")

    def _parse_direct(self, text: str) -> Optional[list[dict]]:
        try: return json.loads(text)
        except: return None

    def _parse_code_block(self, text: str) -> Optional[list[dict]]:
        import re
        m = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL)
        if m:
            try: return json.loads(m.group(1).strip())
            except: pass
        return None

    def _parse_array_braces(self, text: str) -> Optional[list[dict]]:
        start = text.find("[")
        end = text.rfind("]")
        if start != -1 and end > start:
            try: return json.loads(text[start:end+1])
            except: pass
        return None

    def _parse_object_braces(self, text: str) -> Optional[list[dict]]:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                obj = json.loads(text[start:end+1])
                return [obj] if isinstance(obj, dict) else obj
            except: pass
        return None

    def _parse_truncated_array(self, text: str) -> Optional[list[dict]]:
        """输出被截断时，提取最后一个完整的 JSON 对象"""
        import re
        # 找所有完整的 {...} 对象
        objects = []
        idx = 0
        while True:
            start = text.find("{", idx)
            if start == -1: break
            depth = 0
            for i in range(start, len(text)):
                if text[i] == "{": depth += 1
                elif text[i] == "}": depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(text[start:i+1])
                        objects.append(obj)
                    except:
                        pass
                    idx = i + 1
                    break
            else:
                break  # 没找到匹配的 }
        return objects if objects else None

    def analyze(self, chat_text: str, source_label: str = "") -> list[TodoItem]:
        """分析聊天文本，返回待办事项列表"""
        if not chat_text.strip():
            return []

        prompt = self._build_prompt(chat_text)

        # 根据 provider 路由到不同的 API
        provider = self.provider
        # 检查 model 名是否包含提供商关键字（覆盖检测）
        ml = self.model.lower()
        if provider == "anthropic" or ml.startswith("claude"):
            raw = self._call_anthropic(prompt)
        elif provider == "gemini" or ml.startswith("gemini"):
            raw = self._call_gemini(prompt)
        elif provider == "deepseek" or "deepseek" in ml:
            raw = self._call_openai(prompt)
        else:
            raw = self._call_openai(prompt)

        items_data = self._parse_json(raw)
        items = []
        for d in items_data:
            items.append(TodoItem(
                title=d.get("title", "未命名事项"),
                description=d.get("description", ""),
                source=source_label or d.get("source", ""),
                source_detail=d.get("source_detail", ""),
                deadline=d.get("deadline"),
                priority=d.get("priority", "中"),
                category=d.get("category", "其他"),
                status="待办",
            ))

        return items


def format_todos_for_display(items: list[TodoItem]) -> str:
    """将待办列表格式化为可读文本"""
    if not items:
        return "🎉 暂无待办事项"

    lines = ["## 📋 待办事项清单", ""]
    for i, item in enumerate(items, 1):
        deadline_str = f"  ⏰ {item.deadline}" if item.deadline else ""
        lines.append(f"{i}. [{item.priority}][{item.category}] {item.title}{deadline_str}")
        if item.description:
            lines.append(f"   {item.description}")
        lines.append(f"   📍 {item.source} · {item.source_detail}")
        lines.append("")

    return "\n".join(lines)
