"""
Plan API endpoints
"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import get_db, EventCreate, EventResponse, UserDB
from backend.models.event import EventDB
from backend.api.auth import get_current_user
from backend.services.llm_client import get_llm_client
from backend.services.schedule_parser import parse_schedule_text, validate_events
from backend.services.conflict_resolver import ConflictResolver, ConflictResolutionStrategy

router = APIRouter()


class PlanRequest(BaseModel):
    """Request model for plan generation"""
    prompt: str = Field(..., description="用户需求描述", min_length=1)
    period: str = Field("week", description="规划周期: day/week/month/quarter")
    strategy: str = Field("priority", description="冲突解决策略: priority/minimize_changes/user_preference/time_flexibility")
    include_thinking: bool = Field(False, description="是否包含推理过程")

    class Config:
        json_schema_extra = {
            "example": {
                "prompt": "明天早上8点服用降压药，中午12点去健身房",
                "period": "week",
                "strategy": "priority",
                "include_thinking": True
            }
        }


class PlanResponse(BaseModel):
    """Response model for plan generation"""
    events: List[EventResponse]
    thinking: Optional[str] = None
    raw_output: Optional[str] = None
    conflicts_resolved: int = 0
    message: str = "Plan generated successfully"


@router.post("/plan", response_model=PlanResponse)
async def generate_plan(
    request: PlanRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Generate structured schedule plan from user prompt

    This endpoint:
    1. Calls LLM to generate schedule
    2. Parses events from LLM output
    3. Resolves time conflicts
    4. Returns structured events
    """
    try:
        # Get LLM client
        llm_client = get_llm_client()

        # Enhance prompt with time period
        enhanced_prompt = _enhance_prompt_with_period(request.prompt, request.period)

        # Generate plan with LLM
        if request.include_thinking:
            result = await llm_client.generate_with_thinking(enhanced_prompt)
            thinking = result.get("thinking", "")
            raw_output = result.get("output", "")
        else:
            raw_output = await llm_client.generate_plan(enhanced_prompt)
            thinking = None

        # Parse events from LLM output
        events = parse_schedule_text(raw_output)

        if not events:
            raise HTTPException(
                status_code=400,
                detail="Failed to parse events from LLM output. Please try rephrasing your request."
            )

        # Validate events
        events = validate_events(events)

        # Convert EventCreate to EventResponse before conflict resolution
        event_responses = [
            EventResponse(
                id=0,
                user_id=0,
                title=event.title,
                category=event.category,
                start_time=event.start_time,
                end_time=event.end_time,
                duration_minutes=event.duration_minutes,
                details=event.details,
                reminder_minutes_before=event.reminder_minutes_before,
                notes=event.notes,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            for event in events
        ]

        # Resolve conflicts
        strategy = ConflictResolutionStrategy(request.strategy)
        resolver = ConflictResolver(strategy=strategy)
        event_responses, conflicts = resolver.resolve_conflicts(event_responses)

        return PlanResponse(
            events=event_responses,
            thinking=thinking,
            raw_output=raw_output if request.include_thinking else None,
            conflicts_resolved=len(conflicts),
            message=f"Successfully generated {len(event_responses)} events"
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to generate plan: {type(e).__name__}: {str(e)}")


@router.get("/test")
async def test_llm_connection():
    """
    Test LLM connection

    Returns basic info about the LLM client configuration
    """
    try:
        llm_client = get_llm_client()
        return {
            "status": "ok",
            "model": llm_client.model,
            "base_url": llm_client.base_url,
            "api_key_configured": bool(llm_client.api_key),
            "message": "LLM client is properly configured"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM client error: {str(e)}")


def _enhance_prompt_with_period(prompt: str, period: str) -> str:
    """
    Enhance user prompt with time period information

    Args:
        prompt: User's original prompt
        period: Planning period (day/week/month/quarter)

    Returns:
        Enhanced prompt with time context
    """
    period_days = {
        "day": 1,
        "week": 7,
        "month": 30,
        "quarter": 90
    }
    days = period_days.get(period, 7)
    start_date = datetime.now()
    end_date = start_date + timedelta(days=days)

    enhanced = f"{prompt}\n\n规划时间范围: {start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')}"
    return enhanced
