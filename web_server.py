import os
import asyncio
from typing import List, Optional
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from datetime import datetime, timezone, timedelta

# 加载环境变量
load_dotenv()

# 尝试导入你现有的智能体与工具；若失败则走直连DeepSeek的后备方案
try:
    from LifeAssistantAgent import life_assistant_agent, Runner
    HAS_AGENT_LIB = True
except Exception:
    life_assistant_agent = None
    Runner = None
    HAS_AGENT_LIB = False

from schedule_utils import (
    EventItem,
    parse_schedule_text,
    resolve_conflicts,
    schedule_reminders,
)

# DeepSeek直连所需环境
import httpx
API_KEY = os.getenv("DEEPSEEK_API_KEY")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
CHAT_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

app = FastAPI(title="生活助理智能体 · API")

# CORS（如需前后端分离，可设置具体域名）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载前端静态目录到 /static，避免覆盖 /api 路径
app.mount("/static", StaticFiles(directory="frontend", html=False), name="static")

# 根路径返回前端页面
@app.get("/")
async def index():
    return FileResponse("frontend/index.html")

class PlanRequest(BaseModel):
    prompt: str
    horizon: Optional[str] = "week"  # day|week|month|quarter
    start_date: Optional[str] = None  # 可选：ISO日期或日期时间

class RemindRequest(BaseModel):
    events: List[EventItem]

# 后备：直接调用DeepSeek Chat Completions
async def _fallback_run(prompt: str, base_now_iso: str, tz_label: str) -> str:
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=60.0) as client:
        headers = {"Authorization": f"Bearer {API_KEY}"}
        system_msg = (
            "你是一个生活助理协调智能体。请严格以提供的当前提交时间为基准，将所有相对时间换算为绝对时间。"
            "输出为JSON数组，字段包含 title, category, start_time(ISO8601, 含时区), end_time(或duration_minutes), details, reminder_minutes_before。"
            "避免时间冲突，必要时按优先级（用药＞运动＞其他）调整并注明原因。"
        )
        user_msg = (
            f"【当前提交时间基准】{base_now_iso}（时区：{tz_label}）。\n"
            f"用户需求：\n{prompt}\n"
            "请返回绝对时间（ISO8601，包含时区信息）。"
        )
        payload = {
            "model": CHAT_MODEL,
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg}
            ]
        }
        resp = await client.post("/chat/completions", json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

@app.get("/api/health")
async def health():
    return {"status": "ok", "agent_lib": HAS_AGENT_LIB}

# 规划周期映射
def _window_days_for_horizon(h: str) -> int:
    mapping = {
        "day": 1,
        "week": 7,
        "month": 30,
        "quarter": 90,
    }
    return mapping.get((h or "").lower(), 7)

# 规则型本地后备：当模型调用失败时，尽量根据常见需求生成基础日程
# 更新：支持指定起始日期与规划周期天数
def _local_rule_based_plan(prompt: str, start_dt: datetime, window_days: int) -> list[EventItem]:
    tz = start_dt.tzinfo
    days = [(start_dt + timedelta(days=i)).date() for i in range(window_days)]

    def iso_at(d, h, m, duration_min=None):
        start = datetime(year=d.year, month=d.month, day=d.day, hour=h, minute=m, tzinfo=tz)
        if duration_min is not None:
            end = start + timedelta(minutes=duration_min)
            return start.isoformat(), end.isoformat(), duration_min
        return start.isoformat(), None, None

    events: list[EventItem] = []

    # 每日 8:30 维生素C
    for d in days:
        s, e, _ = iso_at(d, 8, 30, duration_min=5)
        events.append(EventItem(
            title="服用维生素C一片",
            category="medicine",
            start_time=s,
            end_time=e,
            details="每日服用维生素C 1片，配温水。",
            reminder_minutes_before=5,
        ))

    # 每日 12:00 减脂午餐（<=600Kcal）
    lunch_plan = [
        "鸡胸肉沙拉+全麦面包（约500Kcal）",
        "金枪鱼拌藜麦+蔬菜（约520Kcal）",
        "牛油果鸡蛋卷+清炒西兰花（约540Kcal）",
        "清蒸鱼+糙米饭+时蔬（约560Kcal）",
        "瘦牛肉蔬菜碗+酸奶（约580Kcal）",
        "豆腐蔬菜烩+荞麦面（约550Kcal）",
        "香菇鸡肉糙米饭（约570Kcal）",
    ]
    for i, d in enumerate(days):
        s, e, _ = iso_at(d, 12, 0, duration_min=60)
        events.append(EventItem(
            title="减脂午餐",
            category="other",
            start_time=s,
            end_time=e,
            details=f"建议：{lunch_plan[i % len(lunch_plan)]}（<=600Kcal）",
            reminder_minutes_before=10,
        ))

    # 至少三天 16:00 健身（默认90分钟），按每周周一/三/五模式尽量分布
    gym_indices = []
    for i in range(window_days):
        dow = (start_dt.weekday() + i) % 7  # 0=周一
        if dow in (0, 2, 4):
            gym_indices.append(i)
    # 至少3次，若周期较短则尽量覆盖可用天
    gym_indices = gym_indices[:max(3, min(3, len(gym_indices)))]
    for idx in gym_indices:
        d = days[idx]
        s, e, _ = iso_at(d, 16, 0, duration_min=90)
        events.append(EventItem(
            title="健身房训练",
            category="workout",
            start_time=s,
            end_time=e,
            details="力量+有氧综合训练（1~2小时）",
            reminder_minutes_before=30,
        ))

    # 从自然语言里抓取显式日期事件示例（可选）：10月24/25/30
    import re
    date_pat = re.compile(r"(?P<m>\d{1,2})月(?P<d>\d{1,2})日")
    if date_pat.search(prompt):
        # 简单示例：保留之前的面试/测评逻辑（如存在）
        def make_dt(m, d, h, mn):
            year = start_dt.year
            dt = datetime(year=year, month=m, day=d, hour=h, minute=mn, tzinfo=tz)
            return dt.isoformat()
        if "面试" in prompt and "10月25日" in prompt:
            start_iso = make_dt(10, 25, 10, 30)
            end_iso = (datetime.fromisoformat(start_iso) + timedelta(minutes=60)).isoformat()
            events.append(EventItem(
                title="面试（10月25日）",
                category="other",
                start_time=start_iso,
                end_time=end_iso,
                details="请提前准备材料与自我介绍。",
                reminder_minutes_before=30,
            ))
        if "测评" in prompt and "10月24日" in prompt:
            start_iso = make_dt(10, 24, 14, 0)
            end_iso = (datetime.fromisoformat(start_iso) + timedelta(minutes=90)).isoformat()
            events.append(EventItem(
                title="在线测评",
                category="other",
                start_time=start_iso,
                end_time=end_iso,
                details="独立环境完成测评，确保网络稳定。",
                reminder_minutes_before=30,
            ))
        if "面试" in prompt and "10月30日" in prompt:
            start_iso = make_dt(10, 30, 10, 0)
            end_iso = (datetime.fromisoformat(start_iso) + timedelta(minutes=60)).isoformat()
            events.append(EventItem(
                title="面试（时间待定）",
                category="other",
                start_time=start_iso,
                end_time=end_iso,
                details="时间暂定，后续根据通知调整。",
                reminder_minutes_before=60,
            ))

    # 解决冲突并返回
    try:
        events = resolve_conflicts(events)
    except Exception:
        pass
    return events


@app.post("/api/plan")
async def plan(req: PlanRequest):
    now_local = datetime.now().astimezone()
    base_now_iso = now_local.isoformat()
    tz_label = now_local.tzname() or "Local"

    # 解析规划周期与起始日期
    horizon = (req.horizon or "week").lower()
    window_days = _window_days_for_horizon(horizon)
    start_dt = now_local
    if req.start_date:
        try:
            if len(req.start_date) == 10 and req.start_date.count("-") == 2:  # YYYY-MM-DD
                y, m, d = map(int, req.start_date.split("-"))
                start_dt = datetime(year=y, month=m, day=d, tzinfo=now_local.tzinfo)
            else:
                tmp = datetime.fromisoformat(req.start_date)
                start_dt = tmp if tmp.tzinfo else tmp.replace(tzinfo=now_local.tzinfo)
        except Exception:
            # 简单语义识别：含“明天”则 +1 天
            if "明天" in (req.prompt or "") or "tomorrow" in (req.prompt or "").lower():
                start_dt = now_local + timedelta(days=1)
    else:
        if "明天" in (req.prompt or "") or "tomorrow" in (req.prompt or "").lower():
            start_dt = now_local + timedelta(days=1)

    raw = ""
    error_message = None
    events: list[EventItem] = []
    try:
        if HAS_AGENT_LIB:
            composed_prompt = (
                f"【当前提交时间基准】{base_now_iso}（时区：{tz_label}）。\n"
                f"规划范围：从 {start_dt.isoformat()} 起，跨度 {window_days} 天。你需进行任务分析、优先级判断与时间分配，包含用户提供的所有参考事件与信息，允许在安排上有一定自由度以避免冲突。\n"
                "请将所有相对时间换算为绝对ISO8601时间（含时区），严格输出JSON数组，每项包含：title, category, start_time, end_time或duration_minutes, details, reminder_minutes_before。\n"
                "优先级：用药＞运动＞其他；若发生冲突请调整并在details中简述原因。\n\n"
                f"用户参考信息：\n{req.prompt}"
            )
            result = await Runner.run(life_assistant_agent, composed_prompt)
            raw = result.final_output
        else:
            raw = await _fallback_run(req.prompt, base_now_iso, tz_label)
    except Exception as e:
        error_message = f"模型调用失败：{type(e).__name__}: {e}"
        raw = raw or ""

    # 解析与冲突处理增加容错，必要时使用本地后备
    try:
        if raw:
            events = parse_schedule_text(raw)
            events = resolve_conflicts(events)
    except Exception as e:
        error_message = (error_message or "") + f" | 解析或调度失败：{type(e).__name__}: {e}"
        events = _local_rule_based_plan(req.prompt, start_dt, window_days)

    return {
        "events": [e.model_dump() for e in events],
        "raw_output": raw,
        "base_now": base_now_iso,
        "timezone": tz_label,
        "plan_horizon": horizon,
        "plan_start": start_dt.isoformat(),
        "plan_days": window_days,
        "error_message": error_message,
    }

# 用于在后台启动提醒任务（将会在服务器控制台打印提醒）
_reminder_task: asyncio.Task | None = None

@app.post("/api/remind")
async def remind(req: RemindRequest):
    global _reminder_task
    if _reminder_task and not _reminder_task.done():
        _reminder_task.cancel()
    _reminder_task = asyncio.create_task(schedule_reminders(req.events))
    return {"status": "started"}

# 将中文“周几/星期几”解析为相对 day_idx
import re
_WEEKDAY_PATTERNS = [
    (re.compile(r"周一|星期一"), 0),
    (re.compile(r"周二|星期二"), 1),
    (re.compile(r"周三|星期三"), 2),
    (re.compile(r"周四|星期四"), 3),
    (re.compile(r"周五|星期五"), 4),
    (re.compile(r"周六|星期六"), 5),
    (re.compile(r"周日|星期日|周天|星期天"), 6),
]

def _weekday_day_index(sent: str, start_dt: datetime, window_days: int) -> int | None:
    base_weekday = start_dt.weekday()  # 0=Mon
    for pat, target_wd in _WEEKDAY_PATTERNS:
        if pat.search(sent):
            # 找到从 start_dt 开始最近的该周几索引
            for delta in range(window_days):
                wd = (base_weekday + delta) % 7
                if wd == target_wd:
                    return delta
    return None

# 地点实体识别（简化版）
_LOCATIONS = ["寿司郎", "星巴克", "健身房", "医院", "公司", "家"]

def _extract_location(sent: str) -> str | None:
    for loc in _LOCATIONS:
        if loc in sent:
            return loc
    return None

# 饮食目标识别与方案生成（示例逻辑）
_DIET_GOALS = {
    "减脂": {
        "name": "低脂",
        "kcal": "500-650 kcal",
        "macro": "蛋白质30-40g / 碳水60-90g / 脂肪<20g",
        "examples": "鸡胸肉+糙米+蔬菜；豆腐蔬菜汤+全麦面包；三文鱼（少油）+藜麦+沙拉",
    },
    "增肌": {
        "name": "高蛋白",
        "kcal": "650-800 kcal",
        "macro": "蛋白质40-60g / 碳水80-110g / 脂肪20-30g",
        "examples": "牛排+土豆泥+西兰花；蛋白沙拉+全麦意面；鸡胸+红薯+蔬菜",
    },
    "维持": {
        "name": "均衡",
        "kcal": "600-750 kcal",
        "macro": "蛋白质30-45g / 碳水80-100g / 脂肪20-30g",
        "examples": "鱼肉+糙米+时蔬；瘦肉蔬菜炒饭（少油）；杂粮饭+素菜",
    }
}

def _diet_goal_from_text(text: str) -> str | None:
    t = text
    if any(k in t for k in ["减脂", "低脂"]):
        return "减脂"
    if any(k in t for k in ["增肌", "高蛋白"]):
        return "增肌"
    if any(k in t for k in ["维持", "均衡"]):
        return "维持"
    return None

def _diet_details_for_text(text: str) -> str | None:
    goal = _diet_goal_from_text(text)
    if not goal:
        return None
    plan = _DIET_GOALS[goal]
    return (
        f"饮食目标：{plan['name']}（{goal}）；建议能量：{plan['kcal']}；宏量：{plan['macro']}；示例：{plan['examples']}。"
    )

# 更新事件抽取，支持周几/地点/饮食方案
def _extract_required_events(prompt: str, start_dt: datetime, window_days: int) -> list[EventItem]:
    lines = [l.strip() for l in (prompt or '').splitlines() if l.strip()]
    events: list[EventItem] = []

    def mk_iso(day_idx: int, hour: int, minute: int, dur_min: int = 60):
        base = start_dt + timedelta(days=max(0, min(day_idx, window_days-1)))
        s = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
        e = s + timedelta(minutes=dur_min)
        return s.isoformat(), e.isoformat()

    KEYWORDS = [
        ('用药', ['用药', '服用', '药', '吃药'], '用药', 15),
        ('运动', ['运动', '健身', '跑步', '有氧', '瑜伽'], '运动', 45),
        ('饮食', ['吃饭', '午餐', '晚餐', '早餐', '寿司郎', '饮食', '午饭'], '饮食', 60),
        ('家务', ['洗衣', '洗衣服', '整理房间', '打扫', '采购', '买菜', '购物'], '其他', 90),
        ('会议', ['会议', '面试', '沟通', '电话', '复盘'], '其他', 60),
    ]

    def count_hint(s: str) -> int:
        if '至少' in s and '一次' in s:
            return 1
        if '每天' in s or '每日' in s:
            return window_days
        m = re.search(r"每周(\d+)次", s)
        if m:
            return int(m.group(1))
        return 1

    def prefer_midday(s: str) -> bool:
        return ('必须中午' in s) or ('中午去' in s) or ('午饭' in s) or ('午餐' in s)

    for sent in lines:
        for tag, kws, cat_label, default_dur in KEYWORDS:
            if any(kw in sent for kw in kws):
                default_hour = _hour_by_timeword(sent)
                if '寿司郎' in sent or prefer_midday(sent):
                    default_hour = 12
                hv = _time_from_sentence(sent, default_hour)
                if hv:
                    h, mi = hv
                else:
                    h, mi = (12, 0) if cat_label == '饮食' else (9, 0)
                # 周几优先安排到最近的指定星期
                wd_idx = _weekday_day_index(sent, start_dt, window_days)
                times = count_hint(sent)
                for j in range(times):
                    day_idx = wd_idx if wd_idx is not None else min(j, window_days-1)
                    s_iso, e_iso = mk_iso(day_idx, h, mi, default_dur)
                    title = sent
                    if '寿司郎' in sent:
                        title = '去寿司郎吃饭'
                    elif '洗衣' in sent:
                        title = '洗衣服'
                    elif '用药' in sent or '服用' in sent or '药' in sent:
                        title = '按医嘱用药'
                    elif '有氧' in sent:
                        title = '有氧运动'
                    elif '健身' in sent:
                        title = '健身训练'
                    elif cat_label == '饮食' and _diet_goal_from_text(sent):
                        # 示例：减脂期低脂午餐
                        title = f"{_DIET_GOALS[_diet_goal_from_text(sent)]['name']}餐"
                        if prefer_midday(sent):
                            title = f"{title}（午餐）"
                    details = sent
                    loc = _extract_location(sent)
                    if loc:
                        details = details + f"；地点：{loc}"
                    diet_detail = _diet_details_for_text(sent)
                    if diet_detail and cat_label == '饮食':
                        details = details + '；' + diet_detail
                    event = EventItem(
                        title=title,
                        category=_normalize_category(cat_label),
                        start_time=s_iso,
                        end_time=e_iso,
                        details=details,
                        reminder_minutes_before=10,
                    )
                    events.append(event)
                break
    return events
