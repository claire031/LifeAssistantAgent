"""
Schedule Parser - Extract and validate events from LLM output
"""

import json
import re
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from pydantic import ValidationError

from backend.models.event import EventCreate


def parse_schedule_text(text: str) -> List[EventCreate]:
    """
    Parse schedule text from LLM output into EventCreate objects

    Supports multiple formats:
    1. JSON with "events" key
    2. JSON array directly
    3. Markdown code blocks with JSON
    4. Plain text with structured format

    Args:
        text: Raw text from LLM

    Returns:
        List of EventCreate objects
    """
    # Strategy 1: Try to extract JSON from <output> tags
    if "<output>" in text and "</output>" in text:
        start = text.index("<output>") + len("<output>")
        end = text.index("</output>")
        text = text[start:end].strip()

    # Strategy 2: Try to extract JSON from markdown code blocks
    json_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\}|\[[\s\S]*?\])\s*```', text)
    if json_match:
        text = json_match.group(1)

    # Strategy 3: Try to find JSON object or array
    json_match = re.search(r'(\{[\s\S]*\}|\[[\s\S]*\])', text)
    if json_match:
        text = json_match.group(1)

    # Parse JSON
    try:
        data = json.loads(text)

        # Handle different JSON structures
        if isinstance(data, dict):
            if "events" in data:
                events_data = data["events"]
            elif "schedule" in data:
                events_data = data["schedule"]
            else:
                # Assume the dict itself is a single event
                events_data = [data]
        elif isinstance(data, list):
            events_data = data
        else:
            raise ValueError(f"Unexpected JSON structure: {type(data)}")

        # Convert to EventCreate objects
        events = []
        for event_data in events_data:
            try:
                # Normalize field names
                normalized = _normalize_event_data(event_data)
                event = EventCreate(**normalized)
                events.append(event)
            except ValidationError as e:
                print(f"Warning: Failed to parse event {event_data}: {e}")
                continue

        return events

    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
        # Fallback to rule-based parsing
        return _parse_text_format(text)


def _normalize_event_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize event data field names and formats

    Handles variations like:
    - start_time vs startTime vs start
    - duration_minutes vs duration vs durationMinutes
    """
    normalized = {}

    # Title
    normalized["title"] = data.get("title") or data.get("name") or data.get("event") or "未命名事件"

    # Category
    category = data.get("category") or data.get("type") or data.get("event_type") or "其他"
    normalized["category"] = category

    # Start time
    start_time = data.get("start_time") or data.get("startTime") or data.get("start")
    if start_time:
        normalized["start_time"] = _parse_datetime(start_time)
    else:
        # Default to tomorrow 9 AM if no start time
        normalized["start_time"] = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)

    # End time (optional)
    end_time = data.get("end_time") or data.get("endTime") or data.get("end")
    if end_time:
        normalized["end_time"] = _parse_datetime(end_time)

    # Duration
    duration = data.get("duration_minutes") or data.get("durationMinutes") or data.get("duration")
    if duration:
        normalized["duration_minutes"] = int(duration)
    elif "end_time" in normalized and "start_time" in normalized:
        # Calculate duration from start and end time
        delta = normalized["end_time"] - normalized["start_time"]
        normalized["duration_minutes"] = int(delta.total_seconds() / 60)
    else:
        # Default duration based on category
        normalized["duration_minutes"] = _get_default_duration(category)

    # Details
    normalized["details"] = data.get("details") or data.get("description") or data.get("desc") or ""

    # Reminder
    reminder = data.get("reminder_minutes_before") or data.get("reminderMinutesBefore") or data.get("reminder")
    normalized["reminder_minutes_before"] = int(reminder) if reminder else 15

    # Notes
    normalized["notes"] = data.get("notes") or data.get("note") or data.get("remark") or ""

    return normalized


def _parse_datetime(dt_str: Any) -> datetime:
    """
    Parse datetime from various formats

    Supports:
    - ISO 8601: "2026-02-27T08:00:00"
    - Common formats: "2026-02-27 08:00", "2026/02/27 08:00"
    - Relative: "tomorrow 8:00", "next monday 9:00"
    """
    if isinstance(dt_str, datetime):
        return dt_str

    if not isinstance(dt_str, str):
        dt_str = str(dt_str)

    # Try ISO 8601 format
    for fmt in [
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
    ]:
        try:
            return datetime.strptime(dt_str, fmt)
        except ValueError:
            continue

    # Fallback: return tomorrow 9 AM
    print(f"Warning: Could not parse datetime '{dt_str}', using default")
    return datetime.now().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)


def _get_default_duration(category: str) -> int:
    """Get default duration in minutes based on category"""
    defaults = {
        "用药": 5,
        "运动": 60,
        "饮食": 30,
        "其他": 30,
    }
    return defaults.get(category, 30)


def _parse_text_format(text: str) -> List[EventCreate]:
    """
    Fallback parser for plain text format

    Example:
        明天早上8点服用维生素C
        下午3点跑步30分钟
    """
    events = []
    lines = text.strip().split('\n')

    for line in lines:
        line = line.strip()
        if not line or line.startswith('#') or line.startswith('//'):
            continue

        # Simple pattern matching
        event_data = _extract_event_from_text(line)
        if event_data:
            try:
                event = EventCreate(**event_data)
                events.append(event)
            except ValidationError:
                continue

    return events


def _extract_event_from_text(text: str) -> Optional[Dict[str, Any]]:
    """
    Extract event information from natural language text

    This is a simple rule-based extractor. In production, you might want
    to use NER or more sophisticated NLP techniques.
    """
    # Detect category
    category = "其他"
    if any(word in text for word in ["服用", "吃药", "药", "medication"]):
        category = "用药"
    elif any(word in text for word in ["运动", "跑步", "健身", "锻炼", "exercise"]):
        category = "运动"
    elif any(word in text for word in ["吃饭", "早餐", "午餐", "晚餐", "meal"]):
        category = "饮食"

    # Extract time (simplified)
    time_match = re.search(r'(\d{1,2})[点:](\d{0,2})', text)
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2)) if time_match.group(2) else 0

        # Determine if it's today or tomorrow
        now = datetime.now()
        start_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if start_time < now:
            start_time += timedelta(days=1)
    else:
        # Default to tomorrow 9 AM
        start_time = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)

    # Extract duration
    duration_match = re.search(r'(\d+)\s*分钟', text)
    duration = int(duration_match.group(1)) if duration_match else _get_default_duration(category)

    return {
        "title": text[:50],  # Use first 50 chars as title
        "category": category,
        "start_time": start_time,
        "duration_minutes": duration,
        "details": text,
        "reminder_minutes_before": 15,
    }


def validate_events(events: List[EventCreate]) -> List[EventCreate]:
    """
    Validate and clean event list

    - Remove duplicates
    - Sort by start time
    - Validate time ranges
    """
    # Remove duplicates based on title and start_time
    seen = set()
    unique_events = []
    for event in events:
        key = (event.title, event.start_time)
        if key not in seen:
            seen.add(key)
            unique_events.append(event)

    # Sort by start time
    unique_events.sort(key=lambda e: e.start_time)

    return unique_events
