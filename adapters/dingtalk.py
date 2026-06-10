"""
钉钉适配器 V3 — 直接 AES-ECB 解密本地数据库，无需 dingwave
"""
import hashlib
import base64
import json
import os
import re
import sqlite3
from collections import defaultdict
from datetime import datetime
from typing import Optional

from engine.models import ChatMessage

# AES 一次导入（在 pythonw.exe 下 C 扩展可能弹控制台）
# 方式：先重定向 stdout/stderr，再导入，之后全局复用
import io, sys as _sys
_old_out, _old_err = _sys.stdout, _sys.stderr
_sys.stdout = _sys.stderr = io.StringIO()
try:
    from Crypto.Cipher import AES as _AES
finally:
    _sys.stdout, _sys.stderr = _old_out, _old_err

def _aes_cipher(key):
    return _AES.new(key, _AES.MODE_ECB)

DINGTALK_BASE = os.path.expanduser(r"~\AppData\Roaming\DingTalk")
PAGE_SIZE = 4096

# ====== 全局缓存（可被外部访问，用于 GUI 判断状态）======
_cache_decrypted_path: str | None = None
_cache_is_uptodate: bool = False
_cache_convs: list[dict] | None = None
_cache_numeric_uid: str | None = None
_cache_conn: sqlite3.Connection | None = None  # 全局连接缓存


def _is_decrypted() -> bool:
    """检查缓存是否就绪，无缓存时后台自动启动解密"""
    global _cache_decrypted_path, _cache_is_uptodate
    if _cache_is_uptodate and _cache_decrypted_path and os.path.exists(_cache_decrypted_path):
        return True
    user = _get_v3_user()
    if not user:
        return False
    uid, data_dir = user
    out_path = os.path.join(os.path.dirname(__file__), "..", "data", f"dingtalk_{uid}.db")
    src_path = os.path.join(data_dir, "DBFiles", "dingtalk.db")
    if os.path.exists(out_path) and os.path.getmtime(out_path) >= os.path.getmtime(src_path):
        _cache_decrypted_path = out_path
        _cache_is_uptodate = True
        return True
    # 无缓存 → 后台启动解密（双击检测会轮询 _is_decrypted 直到完成）
    import threading
    threading.Thread(target=_ensure_decrypted, daemon=True).start()
    return False


def _find_numeric_uid() -> str | None:
    """从钉钉日志中提取数值 UID（结果缓存，仅首次慢）"""
    global _cache_numeric_uid
    if _cache_numeric_uid:
        return _cache_numeric_uid
    log_dir = os.path.join(DINGTALK_BASE, "log")
    if not os.path.isdir(log_dir):
        return None
    patterns = [re.compile(r"uid=(\d{10})"), re.compile(r"myOpenId=(\d{10})")]
    scores = {}
    log_names = sorted(
        n for n in os.listdir(log_dir)
        if n.startswith(("cef_debug.log", "gaea.log"))
    )[-12:]
    for name in log_names:
        try:
            with open(os.path.join(log_dir, name), "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
            for pat in patterns:
                for m in pat.finditer(text):
                    u = m.group(1)
                    scores[u] = scores.get(u, 0) + 1
        except OSError:
            continue
    if scores:
        _cache_numeric_uid = max(scores, key=lambda k: (scores[k], k))
        return _cache_numeric_uid
    return None


def _get_v3_user() -> tuple[str, str] | None:
    """检测钉钉 V3 用户目录（优先数值 UID）"""
    if not os.path.isdir(DINGTALK_BASE):
        return None
    for entry in os.listdir(DINGTALK_BASE):
        if entry.endswith("_v3"):
            full = os.path.join(DINGTALK_BASE, entry)
            db = os.path.join(full, "DBFiles", "dingtalk.db")
            if os.path.exists(db):
                uid_raw = entry.rsplit("_v", 1)[0]
                numeric_uid = _find_numeric_uid()
                uid = numeric_uid or uid_raw
                return uid, full
    return None


def _ensure_decrypted() -> str | None:
    """解密 DB 到缓存文件（仅当源文件变更时重新解密）"""
    global _cache_decrypted_path, _cache_is_uptodate

    user = _get_v3_user()
    if not user:
        return None
    uid, data_dir = user

    out_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"dingtalk_{uid}.db")
    src_path = os.path.join(data_dir, "DBFiles", "dingtalk.db")

    # 如果解密文件已存在且未过时，直接返回
    if os.path.exists(out_path) and os.path.getmtime(out_path) >= os.path.getmtime(src_path):
        _cache_decrypted_path = out_path
        _cache_is_uptodate = True
        return out_path

    # 解密
    config_path = os.path.join(data_dir, "user_config")
    with open(config_path) as f:
        salt = json.loads(base64.b64decode(f.read().strip()))["salt"]

    pbkdf2_out = hashlib.pbkdf2_hmac("sha1", (uid + salt).encode(), b"666DingT", 1000, 32)
    key = hashlib.md5(pbkdf2_out).hexdigest()[:16].encode("ascii")
    block = _aes_cipher(key)

    with open(src_path, "rb") as src, open(out_path, "wb") as dst:
        while True:
            page = bytearray(src.read(PAGE_SIZE))
            if not page:
                break
            if len(page) == PAGE_SIZE:
                for o in range(0, len(page), 16):
                    page[o:o+16] = block.decrypt(bytes(page[o:o+16]))
            dst.write(page)

    _cache_decrypted_path = out_path
    _cache_is_uptodate = True
    _cache_convs = None  # 数据变了，清群缓存
    return out_path


def _get_conversations_cached(db_path: str) -> list[dict]:
    """从解密后的 DB 读取群列表（全局缓存+只读群聊）"""
    global _cache_convs
    if _cache_convs is not None:
        return _cache_convs

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    convs = []
    try:
        cur.execute("SELECT cid, title, lastMid FROM tbconversation WHERE type=2 ORDER BY createAt DESC")
        for row in cur.fetchall():
            title = row["title"] or ""
            if title.isdigit():
                continue
            convs.append({"cid": row["cid"], "title": title, "type": "group", "lastMid": row["lastMid"] or 0})
    except sqlite3.OperationalError:
        pass
    _cache_convs = convs
    return convs


def _load_blacklist() -> list[str]:
    settings_path = os.path.join(os.path.dirname(__file__), "..", "settings.json")
    if os.path.exists(settings_path):
        try:
            with open(settings_path) as f:
                cfg = json.load(f)
            return cfg.get("dingtalk", {}).get("session_list", [])
        except Exception:
            pass
    return []


def _parse_content(raw) -> str:
    if not raw:
        return ""
    if isinstance(raw, str) and raw.startswith("{"):
        try:
            data = json.loads(raw)
            return data.get("text", "") or ""
        except (json.JSONDecodeError, AttributeError):
            pass
    if isinstance(raw, str) and len(raw) > 2:
        return raw.strip()
    return ""


# ====== 适配器 ======
class DingTalkAdapter:
    """钉钉 V3 适配器 — 直接解密本地数据库"""

    @property
    def is_available(self) -> tuple[bool, str]:
        if _get_v3_user():
            return True, "已检测到钉钉数据"
        return False, "未检测到钉钉 V3 数据"

    def get_conversations(self) -> list[dict]:
        db = _ensure_decrypted()
        if not db:
            return []
        return _get_conversations_cached(db)

    def extract_messages(self, max_per_chat: int = 100) -> list[ChatMessage]:
        db = _ensure_decrypted()
        if not db:
            return []

        conn = sqlite3.connect(db)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # 会话名映射
        conv_names = {}
        try:
            cur.execute("SELECT cid, title FROM tbconversation")
            for row in cur.fetchall():
                conv_names[str(row["cid"])] = row["title"] or "未命名"
        except sqlite3.OperationalError:
            pass

        blacklist = _load_blacklist()
        all_msgs = []

        for i in range(128):
            table = f"tbmsg_{i:03d}"
            try:
                cur.execute(f"SELECT cid, content, senderId, createdAt, contentType FROM {table} ORDER BY createdAt DESC LIMIT {max_per_chat}")
                for row in cur.fetchall():
                    content_raw = row["content"] or ""
                    cid = str(row["cid"]) if row["cid"] else ""
                    sender = str(row["senderId"]) if row["senderId"] else ""
                    ts = row["createdAt"] or 0
                    ts_sec = ts // 1000 if ts > 1e12 else ts
                    text = _parse_content(content_raw)
                    if not text:
                        continue
                    conv_name = conv_names.get(cid, cid[:12] if cid else "未知")
                    if any(k in conv_name for k in blacklist):
                        continue
                    all_msgs.append(ChatMessage(
                        sender=sender[:20],
                        content=text,
                        time=datetime.fromtimestamp(ts_sec).strftime("%m-%d %H:%M") if ts_sec else "",
                        source=conv_name[:30],
                        platform="dingtalk",
                    ))
            except sqlite3.OperationalError:
                continue

        conn.close()
        return all_msgs

    def chat_text_for_analysis(self) -> str:
        msgs = self.extract_messages(max_per_chat=100)
        if not msgs:
            return ""
        today = datetime.now().strftime("%Y-%m-%d")
        lines = [f"# 钉钉聊天记录（{today}）", ""]
        by_source = defaultdict(list)
        for m in msgs:
            by_source[m.source].append(m)
        for source, group in by_source.items():
            lines.append(f"## {source} ({len(group)} 条)")
            for m in group[:60]:
                lines.append(f"[{m.time}] {m.sender}: {m.content}")
            lines.append("")
        return "\n".join(lines)
