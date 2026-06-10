"""
数据模型 — 聊天消息、待办事项、分析结果
所有数据在此流转，确保各层之间解耦
"""

from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class ChatMessage:
    """一条聊天消息"""
    sender: str
    content: str
    time: str               # ISO 格式时间
    source: str             # 群名 / 联系人 / 课程
    platform: str           # dingtalk / zju

    def brief(self, max_len: int = 60) -> str:
        """简短文本用于展示"""
        return f"[{self.time}] {self.sender}: {self.content[:max_len]}"


@dataclass
class TodoItem:
    """待办事项 — 分析引擎输出"""
    title: str
    description: str = ""
    source: str = ""                # 钉钉 / 浙大学术
    source_detail: str = ""         # 具体群名 / 课程 / 联系人
    deadline: Optional[str] = None  # YYYY-MM-DD
    priority: str = "中"            # 高 / 中 / 低
    status: str = "待办"            # 待办 / 进行中 / 已完成
    category: str = "其他"          # 学业 / 工作 / 生活 / 社交 / 其他

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class AnalysisResult:
    """一次分析的完整结果"""
    items: list[TodoItem] = field(default_factory=list)
    sources_used: list[str] = field(default_factory=list)
    total_messages: int = 0
    generated_at: str = ""


@dataclass
class SourceStats:
    """各数据源统计"""
    platform: str
    message_count: int
    chat_count: int
    available: bool
    ready: bool = False
    error: str = ""
