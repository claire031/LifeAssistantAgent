"""
Integration tests for LifeAssistantAgent v2.0
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from backend.services.llm_client import DeepSeekClient
from backend.services.schedule_parser import parse_schedule_text, validate_events
from backend.services.conflict_resolver import ConflictResolver, ConflictResolutionStrategy
from backend.models.event import EventCreate


class TestLLMIntegration:
    """Test LLM client integration"""

    @pytest.fixture
    def llm_client(self):
        """Create LLM client"""
        return DeepSeekClient()

    @pytest.mark.asyncio
    async def test_simple_plan_generation(self, llm_client):
        """Test simple plan generation"""
        prompt = "明天早上8点服用维生素C"
        result = await llm_client.generate_plan(prompt)

        assert result is not None
        assert len(result) > 0
        assert "维生素" in result or "vitamin" in result.lower()

    @pytest.mark.asyncio
    async def test_plan_with_thinking(self, llm_client):
        """Test plan generation with thinking process"""
        prompt = "明天早上8点服用维生素C"
        result = await llm_client.generate_with_thinking(prompt)

        assert "thinking" in result
        assert "output" in result
        assert len(result["output"]) > 0


class TestScheduleParser:
    """Test schedule parser"""

    def test_parse_json_format(self):
        """Test parsing JSON format"""
        text = '''
        {
            "events": [
                {
                    "title": "服用维生素C",
                    "category": "用药",
                    "start_time": "2026-02-28T08:00:00",
                    "duration_minutes": 5,
                    "details": "饭后服用"
                }
            ]
        }
        '''

        events = parse_schedule_text(text)
        assert len(events) == 1
        assert events[0].title == "服用维生素C"
        assert events[0].category == "用药"
        assert events[0].duration_minutes == 5

    def test_parse_markdown_json(self):
        """Test parsing JSON in markdown code blocks"""
        text = '''
        Here's your schedule:

        ```json
        {
            "events": [
                {
                    "title": "跑步",
                    "category": "运动",
                    "start_time": "2026-02-28T15:00:00",
                    "duration_minutes": 30
                }
            ]
        }
        ```
        '''

        events = parse_schedule_text(text)
        assert len(events) == 1
        assert events[0].title == "跑步"
        assert events[0].category == "运动"

    def test_parse_with_output_tags(self):
        """Test parsing with <output> tags"""
        text = '''
        <thinking>
        用户需要服药提醒
        </thinking>

        <output>
        {
            "events": [
                {
                    "title": "服药",
                    "category": "用药",
                    "start_time": "2026-02-28T08:00:00",
                    "duration_minutes": 5
                }
            ]
        }
        </output>
        '''

        events = parse_schedule_text(text)
        assert len(events) == 1
        assert events[0].title == "服药"

    def test_validate_events(self):
        """Test event validation"""
        now = datetime.now()
        events = [
            EventCreate(
                title="Event 1",
                category="其他",
                start_time=now + timedelta(hours=1),
                duration_minutes=30
            ),
            EventCreate(
                title="Event 1",  # Duplicate
                category="其他",
                start_time=now + timedelta(hours=1),
                duration_minutes=30
            ),
            EventCreate(
                title="Event 2",
                category="其他",
                start_time=now + timedelta(hours=2),
                duration_minutes=30
            ),
        ]

        validated = validate_events(events)
        assert len(validated) == 2  # Duplicate removed
        assert validated[0].start_time < validated[1].start_time  # Sorted


class TestConflictResolver:
    """Test conflict resolution"""

    def test_no_conflicts(self):
        """Test when there are no conflicts"""
        now = datetime.now()
        events = [
            EventCreate(
                title="Event 1",
                category="用药",
                start_time=now + timedelta(hours=1),
                duration_minutes=30
            ),
            EventCreate(
                title="Event 2",
                category="运动",
                start_time=now + timedelta(hours=2),
                duration_minutes=30
            ),
        ]

        resolver = ConflictResolver(strategy=ConflictResolutionStrategy.PRIORITY)
        resolved, conflicts = resolver.resolve_conflicts(events)

        assert len(resolved) == 2
        assert len(conflicts) == 0

    def test_priority_resolution(self):
        """Test priority-based conflict resolution"""
        now = datetime.now()
        start = now + timedelta(hours=1)

        events = [
            EventCreate(
                title="服药",
                category="用药",
                start_time=start,
                duration_minutes=30
            ),
            EventCreate(
                title="运动",
                category="运动",
                start_time=start + timedelta(minutes=15),  # Overlaps
                duration_minutes=30
            ),
        ]

        resolver = ConflictResolver(strategy=ConflictResolutionStrategy.PRIORITY)
        resolved, conflicts = resolver.resolve_conflicts(events)

        assert len(resolved) == 2
        assert len(conflicts) > 0

        # Medication should keep its time, exercise should be moved
        medication = next(e for e in resolved if e.category == "用药")
        exercise = next(e for e in resolved if e.category == "运动")

        assert medication.start_time == start
        assert exercise.start_time > start + timedelta(minutes=30)

    def test_minimize_changes_strategy(self):
        """Test minimize changes strategy"""
        now = datetime.now()
        start = now + timedelta(hours=1)

        events = [
            EventCreate(
                title="Event 1",
                category="其他",
                start_time=start,
                duration_minutes=60
            ),
            EventCreate(
                title="Event 2",
                category="其他",
                start_time=start + timedelta(minutes=30),
                duration_minutes=60
            ),
        ]

        resolver = ConflictResolver(strategy=ConflictResolutionStrategy.MINIMIZE_CHANGES)
        resolved, conflicts = resolver.resolve_conflicts(events)

        assert len(resolved) == 2
        assert len(conflicts) > 0


class TestEndToEnd:
    """End-to-end integration tests"""

    @pytest.mark.asyncio
    async def test_full_pipeline(self):
        """Test complete pipeline: LLM -> Parse -> Resolve"""
        # Step 1: Generate plan with LLM
        llm_client = DeepSeekClient()
        prompt = "明天早上8点服用降压药，9点去健身房跑步1小时"
        raw_output = await llm_client.generate_plan(prompt)

        assert raw_output is not None

        # Step 2: Parse events
        events = parse_schedule_text(raw_output)
        assert len(events) >= 1  # At least one event

        # Step 3: Validate
        events = validate_events(events)

        # Step 4: Resolve conflicts
        resolver = ConflictResolver(strategy=ConflictResolutionStrategy.PRIORITY)
        resolved, conflicts = resolver.resolve_conflicts(events)

        assert len(resolved) >= 1

        # Verify event structure
        for event in resolved:
            assert event.title is not None
            assert event.category in ["用药", "运动", "饮食", "其他"]
            assert event.start_time is not None
            assert event.duration_minutes > 0

    @pytest.mark.asyncio
    async def test_complex_schedule(self):
        """Test complex schedule with multiple events"""
        llm_client = DeepSeekClient()
        prompt = """
        帮我安排明天的日程：
        - 早上7点起床
        - 8点服用降压药
        - 9点去健身房
        - 12点午餐
        - 下午3点开会
        - 晚上6点晚餐
        - 晚上9点服用安眠药
        """

        raw_output = await llm_client.generate_plan(prompt)
        events = parse_schedule_text(raw_output)
        events = validate_events(events)

        resolver = ConflictResolver(strategy=ConflictResolutionStrategy.PRIORITY)
        resolved, conflicts = resolver.resolve_conflicts(events)

        # Should have multiple events
        assert len(resolved) >= 3

        # Events should be sorted by time
        for i in range(len(resolved) - 1):
            assert resolved[i].start_time <= resolved[i + 1].start_time


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
