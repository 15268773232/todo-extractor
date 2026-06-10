"""
ZJU Scholar 适配器 — 调用浙大学术工具获取学业数据

通过子进程调用 zju-scholar 的 Python 脚本，将 JSON 输出
转为统一的聊天文本格式供分析引擎处理。
"""

import json
import subprocess

# 防止 pythonw.exe 下弹控制台
_CREATE_NO_WINDOW = 0x08000000
from pathlib import Path
from typing import Optional

from engine.models import ChatMessage

# zju-scholar 脚本路径（自动检测）
SKILL_DIR = Path.home() / ".claude" / "skills" / "zju-scholar"
SCRIPTS_DIR = SKILL_DIR / "scripts"


class ZJUScholarAdapter:
    """浙大学术数据提取器"""

    def __init__(self, username: str = "", password: str = ""):
        self.username = username
        self.password = password

    @property
    def is_available(self) -> tuple[bool, str]:
        """检测 zju-scholar 是否就绪"""
        if not SKILL_DIR.exists():
            return False, "zju-scholar 未安装"
        if not SCRIPTS_DIR.exists():
            return False, "脚本目录不存在"

        # 检查是否有 session
        session_file = SKILL_DIR / "data" / "session.json"
        if session_file.exists():
            return True, "已登录"

        return True, "已安装（需登录）"

    def login(self, username: str = "", password: str = "") -> bool:
        """登录浙大统一认证"""
        u = username or self.username
        p = password or self.password
        if not u or not p:
            return False

        result = subprocess.run(
            ["python", str(SCRIPTS_DIR / "zju_login.py"), "-u", u, "-p", p],
            capture_output=True, text=True, timeout=30,
            creationflags=_CREATE_NO_WINDOW,
        )
        return result.returncode == 0

    def _run_script(self, script: str, *args) -> dict:
        """运行 zju-scholar 脚本并返回解析后的 JSON"""
        script_path = SCRIPTS_DIR / script
        cmd = ["python", str(script_path)] + list(args)
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60, creationflags=_CREATE_NO_WINDOW)
            if result.returncode != 0:
                return {"ok": False, "error": result.stderr[:500]}
            return json.loads(result.stdout)
        except json.JSONDecodeError as e:
            return {"ok": False, "error": f"JSON 解析失败: {e}"}
        except FileNotFoundError:
            return {"ok": False, "error": f"脚本不存在: {script_path}"}
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "请求超时"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_exams(self) -> list[ChatMessage]:
        """获取考试安排"""
        data = self._run_script("zju_academic.py", "exams")
        if not data.get("ok"):
            return []

        msgs = []
        for course in data.get("data", []):
            for exam in course.get("exams", []):
                t = exam.get("time", {})
                content = (
                    f"考试: {course['name']} | "
                    f"时间: {t.get('date', '')} {t.get('start_time', '')}-{t.get('end_time', '')} | "
                    f"类型: {exam.get('type', '')} | "
                    f"地点: {t.get('location', '')}"
                )
                msgs.append(ChatMessage(
                    sender="教务系统",
                    content=content,
                    time=t.get("date", ""),
                    source=course["name"],
                    platform="zju",
                ))
        return msgs

    def get_courses(self) -> list[ChatMessage]:
        """获取课程信息（含时间地点）"""
        data = self._run_script("zju_academic.py", "courses")
        if not data.get("ok"):
            return []

        msgs = []
        for course in data.get("data", []):
            for schedule in course.get("schedules", []):
                day = schedule.get("day_of_week", "")
                periods = ",".join(str(p) for p in schedule.get("periods", []))
                location = schedule.get("location", "")
                weeks = schedule.get("weeks", "")
                content = (
                    f"上课: {course['name']} | "
                    f"星期{day} 第{periods}节 | {location} | 第{weeks}周"
                )
                msgs.append(ChatMessage(
                    sender="教务系统",
                    content=content,
                    time="",
                    source=course["name"],
                    platform="zju",
                ))
        return msgs

    def get_grades(self) -> list[ChatMessage]:
        """获取成绩信息"""
        data = self._run_script("zju_academic.py", "grades", "--current")
        if not data.get("ok"):
            return []

        msgs = []
        for grade in data.get("data", []):
            content = f"成绩: {grade.get('name', '')} | {grade.get('grade', '')}分 | {grade.get('gpa', '')}绩点"
            msgs.append(ChatMessage(
                sender="教务系统",
                content=content,
                time="",
                source=grade.get("name", ""),
                platform="zju",
            ))
        return msgs

    def get_homework(self) -> list[ChatMessage]:
        """从学在浙大获取作业/活动信息"""
        # 先获取课程列表
        data = self._run_script("zju_courses.py", "course-list",
                                 "--status", "ongoing", "--page-size", "20")
        if not data.get("ok"):
            return []

        msgs = []
        courses = data.get("data", {}).get("courses", [])
        for course in courses[:10]:  # 前10门课
            cid = course.get("id")
            if not cid:
                continue

            activities = self._run_script("zju_courses.py", "activities",
                                           "--course-id", str(cid))
            if not activities.get("ok"):
                continue

            for act in activities.get("data", []):
                name = act.get("title", act.get("name", ""))
                end_time = act.get("end_time") or (
                    act.get("data", {}).get("publish_time", "") if act.get("data") else ""
                )
                desc = act.get("data", {}).get("description", "") if act.get("data") else ""

                if not name:
                    continue

                content = f"课程活动: {name}"
                if desc:
                    content += f" | {desc[:100]}"
                if end_time:
                    content += f" | 截止: {end_time[:10]}"

                msgs.append(ChatMessage(
                    sender=course.get("name", "课程"),
                    content=content,
                    time=end_time[:10] if end_time else "",
                    source=course.get("name", ""),
                    platform="zju",
                ))

        return msgs

    def extract_all(self) -> list[ChatMessage]:
        """提取所有学业相关数据"""
        msgs = []
        msgs.extend(self.get_exams())
        msgs.extend(self.get_homework())
        return msgs

    def chat_text_for_analysis(self) -> str:
        """获取纯文本格式的学业数据供 LLM 分析"""
        msgs = self.extract_all()
        if not msgs:
            return ""

        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")

        lines = [f"# 浙大学术数据（今天是 {today}）", ""]
        for m in msgs:
            lines.append(f"[{m.time}] {m.sender}: {m.content}")
        return "\n".join(lines)
