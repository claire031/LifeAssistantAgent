import asyncio
from datetime import datetime, timedelta
from typing import List, Optional
from pydantic import BaseModel, Field
import json

# 允许更宽松的时间解析，兼容常见格式
_DEF_TIME = "09:00:00"

def _parse_datetime_any(s: str) -> datetime:
    s = (s or "").strip()
    if not s:
        # 无时间时，默认当天早上9点（不建议，但可避免崩溃）
        return datetime.now().astimezone().replace(hour=9, minute=0, second=0, microsecond=0)
    try:
        # 兼容 Z 结尾的UTC
        if s.endswith("Z"):
            s = s.replace("Z", "+00:00")
        return datetime.fromisoformat(s)
    except Exception:
        pass
    # 常见宽松格式
    for fmt in [
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%d",
        "%Y/%m/%d",
    ]:
        try:
            dt = datetime.strptime(s, fmt)
            # 若仅日期无时间，补上午9点
            if fmt in ("%Y-%m-%d", "%Y/%m/%d"):
                dt = dt.replace(hour=9, minute=0, second=0, microsecond=0)
            # 设为本地时区
            return dt.astimezone()
        except Exception:
            continue
    # 最后兜底：直接返回当前时区的当前时间，避免崩溃
    return datetime.now().astimezone()

class EventItem(BaseModel):
    title: str = Field(..., description="事件标题")
    category: str = Field(default="其他", description="事件类别：运动/用药/饮食/其他")
    start_time: str = Field(..., description="开始时间，ISO格式，如 2025-10-24T18:00:00")
    end_time: Optional[str] = Field(None, description="结束时间，ISO格式")
    duration_minutes: Optional[int] = Field(None, description="时长，分钟")
    details: Optional[str] = Field(None, description="事件细节")
    reminder_minutes_before: int = Field(default=10, description="开始前提醒分钟数")
    notes: Optional[str] = Field(None, description="备注")

    def start_dt(self) -> datetime:
        return _parse_datetime_any(self.start_time)

    def end_dt(self) -> datetime:
        if self.end_time:
            return _parse_datetime_any(self.end_time)
        elif self.duration_minutes is not None:
            return self.start_dt() + timedelta(minutes=self.duration_minutes)
        else:
            # 默认 30 分钟
            return self.start_dt() + timedelta(minutes=30)

PRIORITY = {
    "用药": 3,
    "运动": 2,
    "饮食": 1,
    "其他": 0,
}

def parse_schedule_text(text: str) -> List[EventItem]:
    """从LLM返回文本中解析JSON日程，返回EventItem列表。"""
    text = text.strip()
    # 直接尝试作为JSON解析
    try:
        data = json.loads(text)
    except Exception:
        # 尝试截取```json代码块
        if "```" in text:
            start = text.find("```")
            end = text.rfind("```")
            if start != -1 and end != -1 and end > start:
                block = text[start+3:end].strip()
                # 去掉可能的json语言标识
                block = block.replace("json", "", 1).strip()
                try:
                    data = json.loads(block)
                except Exception:
                    data = None
        # 再尝试截取文本中的第一个JSON数组
        if not data:
            start = text.find("[")
            end = text.rfind("]")
            if start != -1 and end != -1 and end > start:
                snippet = text[start:end+1]
                data = json.loads(snippet)
        if not data:
            raise ValueError("未找到有效的JSON日程格式，请检查模型输出")

    if not isinstance(data, list):
        data = [data]

    events: List[EventItem] = []
    for item in data:
        try:
            events.append(EventItem(**item))
        except Exception:
            # 尝试字段名的容错映射
            mapped = {
                "title": item.get("name") or item.get("title", "未命名事件"),
                "category": item.get("category", "其他"),
                "start_time": item.get("start_time") or item.get("start") or item.get("begin"),
                "end_time": item.get("end_time") or item.get("end"),
                "duration_minutes": item.get("duration") or item.get("duration_minutes"),
                "details": item.get("details") or item.get("desc") or item.get("description"),
                "reminder_minutes_before": item.get("reminder_minutes_before", 10),
                "notes": item.get("notes"),
            }
            events.append(EventItem(**mapped))
    return events

def resolve_conflicts(events: List[EventItem]) -> List[EventItem]:
    """按开始时间排序并解决冲突：优先级低的事件向后顺延5-15分钟。"""
    events = sorted(events, key=lambda e: e.start_dt())
    i = 0
    while i < len(events) - 1:
        a = events[i]
        b = events[i+1]
        if a.end_dt() > b.start_dt():
            # 冲突，移动优先级更低的事件
            move_target = a if PRIORITY.get(a.category, 0) < PRIORITY.get(b.category, 0) else b
            other = b if move_target is a else a
            shift = timedelta(minutes=15 if PRIORITY.get(move_target.category, 0) == 0 else 5)
            new_start = other.end_dt() + (timedelta(minutes=0) if move_target is b else shift)
            # 更新事件时间
            move_target.start_time = new_start.isoformat()
            if move_target.duration_minutes is not None:
                move_target.end_time = (new_start + timedelta(minutes=move_target.duration_minutes)).isoformat()
            elif move_target.end_time:
                # 维持原有时长
                orig_end = _parse_datetime_any(move_target.end_time)
                duration = orig_end - move_target.start_dt()
                move_target.end_time = (new_start + duration).isoformat()
            move_target.notes = (move_target.notes or "") + "（为避免时间冲突已自动调整）"
            # 重新排序以确保顺序正确
            events = sorted(events, key=lambda e: e.start_dt())
            i = 0
            continue
        i += 1
    return events

async def _reminder_for_event(event: EventItem):
    remind_time = event.start_dt() - timedelta(minutes=event.reminder_minutes_before)
    # 使用本地时区当前时间，避免aware/naive比较报错
    now = datetime.now().astimezone()
    delay = (remind_time - now).total_seconds()
    if delay > 0:
        await asyncio.sleep(delay)
    print(f"[提醒] 即将开始：{event.title} | 类别：{event.category} | 开始时间：{event.start_time} | 详情：{event.details or ''}")

async def schedule_reminders(events: List[EventItem]):
    tasks = []
    for e in events:
        tasks.append(asyncio.create_task(_reminder_for_event(e)))
    if tasks:
        await asyncio.gather(*tasks)

def pretty_print_schedule(events: List[EventItem]):
    print("\n=== 生成的日程安排 ===")
    for e in events:
        end_str = e.end_time or (e.end_dt().isoformat())
        print(f"- {e.start_time} ~ {end_str} | {e.title} [{e.category}] | 提前{e.reminder_minutes_before}分钟提醒\n  详情：{e.details or ''}{' | 备注：' + e.notes if e.notes else ''}")
    print("====================\n")