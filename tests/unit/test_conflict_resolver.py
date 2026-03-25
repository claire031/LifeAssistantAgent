"""
Unit tests for Conflict Resolver
"""

import pytest
from datetime import datetime, timedelta
from backend.services.conflict_resolver import (
    ConflictResolver,
    ConflictResolutionStrategy,
    ConflictInfo
)
from backend.models.event import EventResponse


@pytest.fixture
def sample_events():
    """Create sample events for testing"""
    now = datetime.now()

    return [
        EventResponse(
            id=1,
            user_id=1,
            title="服药",
            category="用药",
            start_time=now + timedelta(hours=1),
            end_time=now + timedelta(hours=1, minutes=5),
            duration_minutes=5,
            details="服用降压药",
            reminder_minutes_before=10,
            notes=None,
            created_at=now,
            updated_at=now
        ),
        EventResponse(
            id=2,
            user_id=1,
            title="跑步",
            category="运动",
            start_time=now + timedelta(hours=1, minutes=3),
            end_time=now + timedelta(hours=1, minutes=33),
            duration_minutes=30,
            details="晨跑5公里",
            reminder_minutes_before=15,
            notes=None,
            created_at=now,
            updated_at=now
        )
    ]


def test_conflict_resolver_initialization():
    """Test conflict resolver initialization"""
    resolver = ConflictResolver(strategy=ConflictResolutionStrategy.PRIORITY_BASED)
    assert resolver.strategy == ConflictResolutionStrategy.PRIORITY_BASED


def test_detect_conflicts(sample_events):
    """Test conflict detection"""
    resolver = ConflictResolver()
    conflicts = resolver.detect_conflicts(sample_events)

    assert len(conflicts) == 1
    assert conflicts[0].event_a.title == "服药"
    assert conflicts[0].event_b.title == "跑步"
    assert conflicts[0].overlap_minutes > 0


def test_resolve_conflicts_priority_based(sample_events):
    """Test priority-based conflict resolution"""
    resolver = ConflictResolver(strategy=ConflictResolutionStrategy.PRIORITY_BASED)
    resolved, log = resolver.resolve_conflicts(sample_events)

    # Medication should stay, exercise should move
    assert resolved[0].category == "用药"
    assert resolved[1].category == "运动"

    # Exercise should be moved after medication
    assert resolved[1].start_time > resolved[0].end_time


def test_no_conflicts():
    """Test when there are no conflicts"""
    now = datetime.now()

    events = [
        EventResponse(
            id=1,
            user_id=1,
            title="早餐",
            category="饮食",
            start_time=now + timedelta(hours=1),
            end_time=now + timedelta(hours=1, minutes=30),
            duration_minutes=30,
            details="",
            reminder_minutes_before=10,
            notes=None,
            created_at=now,
            updated_at=now
        ),
        EventResponse(
            id=2,
            user_id=1,
            title="午餐",
            category="饮食",
            start_time=now + timedelta(hours=5),
            end_time=now + timedelta(hours=5, minutes=30),
            duration_minutes=30,
            details="",
            reminder_minutes_before=10,
            notes=None,
            created_at=now,
            updated_at=now
        )
    ]

    resolver = ConflictResolver()
    conflicts = resolver.detect_conflicts(events)

    assert len(conflicts) == 0


def test_conflict_summary(sample_events):
    """Test conflict summary generation"""
    resolver = ConflictResolver()
    conflicts = resolver.detect_conflicts(sample_events)
    summary = resolver.get_conflict_summary(conflicts)

    assert summary["total_conflicts"] == 1
    assert "avg_overlap_minutes" in summary
    assert "by_category" in summary
