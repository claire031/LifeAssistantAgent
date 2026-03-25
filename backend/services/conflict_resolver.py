"""
Conflict Resolution Service

Implements intelligent conflict resolution strategies for scheduling events.
Goes beyond simple priority-based resolution to consider context, flexibility, and user preferences.
"""

from typing import List, Tuple, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from ..models.event import EventResponse, get_event_priority


class ConflictResolutionStrategy(Enum):
    """Strategies for resolving time conflicts"""
    PRIORITY_BASED = "priority"  # Use category priority
    FLEXIBILITY_BASED = "flexibility"  # Move more flexible events
    USER_PREFERENCE = "user_preference"  # Based on user history
    NEGOTIATION = "negotiation"  # Try to find compromise


@dataclass
class ConflictInfo:
    """Information about a scheduling conflict"""
    event_a: EventResponse
    event_b: EventResponse
    overlap_minutes: int
    resolution_strategy: ConflictResolutionStrategy
    suggested_action: str


class ConflictResolver:
    """
    Advanced conflict resolution engine

    Features:
    - Multiple resolution strategies
    - Context-aware decision making
    - Learning from user preferences
    - Minimal disruption principle
    """

    def __init__(self, strategy: ConflictResolutionStrategy = ConflictResolutionStrategy.PRIORITY_BASED):
        self.strategy = strategy
        self.user_preferences = {}  # Will be loaded from database

    def detect_conflicts(self, events: List[EventResponse]) -> List[ConflictInfo]:
        """
        Detect all time conflicts in event list

        Args:
            events: List of events to check

        Returns:
            List of detected conflicts
        """
        conflicts = []
        sorted_events = sorted(events, key=lambda e: e.start_time)

        for i in range(len(sorted_events) - 1):
            event_a = sorted_events[i]
            event_b = sorted_events[i + 1]

            # Calculate end time for event_a
            end_a = event_a.end_time or (
                event_a.start_time + timedelta(minutes=event_a.duration_minutes or 30)
            )

            # Check for overlap
            if end_a > event_b.start_time:
                overlap = (end_a - event_b.start_time).total_seconds() / 60

                conflict = ConflictInfo(
                    event_a=event_a,
                    event_b=event_b,
                    overlap_minutes=int(overlap),
                    resolution_strategy=self.strategy,
                    suggested_action=self._suggest_resolution(event_a, event_b)
                )
                conflicts.append(conflict)

        return conflicts

    def resolve_conflicts(self, events: List[EventResponse]) -> Tuple[List[EventResponse], List[ConflictInfo]]:
        """
        Resolve all conflicts in event list

        Args:
            events: List of events with potential conflicts

        Returns:
            (resolved_events, conflict_log)
        """
        conflicts_log = []
        resolved_events = events.copy()

        iteration = 0
        max_iterations = 10  # Prevent infinite loops

        while iteration < max_iterations:
            conflicts = self.detect_conflicts(resolved_events)

            if not conflicts:
                break  # No more conflicts

            # Resolve first conflict
            conflict = conflicts[0]
            resolved_events = self._apply_resolution(resolved_events, conflict)
            conflicts_log.append(conflict)

            iteration += 1

        return resolved_events, conflicts_log

    def _suggest_resolution(self, event_a: EventResponse, event_b: EventResponse) -> str:
        """Suggest how to resolve conflict between two events"""

        if self.strategy == ConflictResolutionStrategy.PRIORITY_BASED:
            priority_a = get_event_priority(event_a.category)
            priority_b = get_event_priority(event_b.category)

            if priority_a > priority_b:
                return f"Move '{event_b.title}' (lower priority)"
            elif priority_b > priority_a:
                return f"Move '{event_a.title}' (lower priority)"
            else:
                return f"Move '{event_b.title}' (later event)"

        elif self.strategy == ConflictResolutionStrategy.FLEXIBILITY_BASED:
            # Events with longer duration are often more flexible
            flex_a = self._calculate_flexibility(event_a)
            flex_b = self._calculate_flexibility(event_b)

            if flex_a > flex_b:
                return f"Move '{event_a.title}' (more flexible)"
            else:
                return f"Move '{event_b.title}' (more flexible)"

        else:
            return f"Move '{event_b.title}' (default: later event)"

    def _calculate_flexibility(self, event: EventResponse) -> float:
        """
        Calculate flexibility score for an event

        Higher score = more flexible = easier to reschedule
        """
        score = 0.0

        # Longer events are often more flexible
        duration = event.duration_minutes or 30
        if duration > 60:
            score += 0.3

        # Certain categories are more flexible
        flexible_categories = ["其他", "饮食"]
        if event.category in flexible_categories:
            score += 0.5

        # Events without specific end times are more flexible
        if not event.end_time and event.duration_minutes:
            score += 0.2

        return score

    def _apply_resolution(
        self,
        events: List[EventResponse],
        conflict: ConflictInfo
    ) -> List[EventResponse]:
        """
        Apply resolution to a specific conflict

        Modifies the event list to resolve the conflict
        """
        resolved = []

        # Determine which event to move
        if self.strategy == ConflictResolutionStrategy.PRIORITY_BASED:
            priority_a = get_event_priority(conflict.event_a.category)
            priority_b = get_event_priority(conflict.event_b.category)

            if priority_a >= priority_b:
                move_event = conflict.event_b
                anchor_event = conflict.event_a
            else:
                move_event = conflict.event_a
                anchor_event = conflict.event_b
        else:
            # Default: move later event
            move_event = conflict.event_b
            anchor_event = conflict.event_a

        # Calculate new time for moved event
        anchor_end = anchor_event.end_time or (
            anchor_event.start_time + timedelta(minutes=anchor_event.duration_minutes or 30)
        )

        # Add buffer time (5-15 minutes depending on priority)
        buffer_minutes = 15 if get_event_priority(move_event.category) == 0 else 5
        new_start = anchor_end + timedelta(minutes=buffer_minutes)

        # Update events
        for event in events:
            if event.id == move_event.id:
                # Update moved event
                event.start_time = new_start

                if event.duration_minutes:
                    event.end_time = new_start + timedelta(minutes=event.duration_minutes)
                elif event.end_time:
                    # Maintain original duration
                    original_duration = (event.end_time - move_event.start_time).total_seconds() / 60
                    event.end_time = new_start + timedelta(minutes=original_duration)

                # Add note about adjustment
                adjustment_note = f"（为避免与'{anchor_event.title}'冲突已自动调整）"
                event.notes = (event.notes or "") + adjustment_note

            resolved.append(event)

        return resolved

    def set_user_preferences(self, user_id: int, preferences: dict):
        """Load user-specific preferences for conflict resolution"""
        self.user_preferences[user_id] = preferences

    def get_conflict_summary(self, conflicts: List[ConflictInfo]) -> dict:
        """Generate summary statistics for conflicts"""
        return {
            "total_conflicts": len(conflicts),
            "by_category": self._count_by_category(conflicts),
            "avg_overlap_minutes": sum(c.overlap_minutes for c in conflicts) / len(conflicts) if conflicts else 0,
            "resolution_strategies": [c.resolution_strategy.value for c in conflicts]
        }

    def _count_by_category(self, conflicts: List[ConflictInfo]) -> dict:
        """Count conflicts by event category"""
        counts = {}
        for conflict in conflicts:
            cat_a = conflict.event_a.category
            cat_b = conflict.event_b.category
            key = f"{cat_a} vs {cat_b}"
            counts[key] = counts.get(key, 0) + 1
        return counts
