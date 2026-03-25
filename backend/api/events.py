"""
Events API endpoints - CRUD operations for events
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime, timedelta

from backend.models import get_db, EventDB, EventCreate, EventUpdate, EventResponse, UserDB
from backend.api.auth import get_current_user

router = APIRouter()


@router.post("/", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    event_data: EventCreate,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new event

    Creates a single event for the authenticated user.
    """
    # Create event
    db_event = EventDB(
        user_id=current_user.id,
        **event_data.model_dump()
    )

    db.add(db_event)
    await db.commit()
    await db.refresh(db_event)

    return db_event


@router.get("/", response_model=List[EventResponse])
async def list_events(
    start_date: Optional[datetime] = Query(None, description="Filter events starting from this date"),
    end_date: Optional[datetime] = Query(None, description="Filter events until this date"),
    category: Optional[str] = Query(None, description="Filter by category"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of events to return"),
    offset: int = Query(0, ge=0, description="Number of events to skip"),
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List user's events

    Returns a list of events for the authenticated user with optional filters.
    """
    # Build query
    query = select(EventDB).where(EventDB.user_id == current_user.id)

    # Apply filters
    if start_date:
        query = query.where(EventDB.start_time >= start_date)

    if end_date:
        query = query.where(EventDB.start_time <= end_date)

    if category:
        query = query.where(EventDB.category == category)

    # Order by start time
    query = query.order_by(EventDB.start_time)

    # Apply pagination
    query = query.offset(offset).limit(limit)

    # Execute query
    result = await db.execute(query)
    events = result.scalars().all()

    return events


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific event

    Returns details of a single event.
    """
    result = await db.execute(
        select(EventDB).where(
            and_(
                EventDB.id == event_id,
                EventDB.user_id == current_user.id
            )
        )
    )
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    return event


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    event_data: EventUpdate,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update an event

    Updates an existing event. Only provided fields will be updated.
    """
    # Get event
    result = await db.execute(
        select(EventDB).where(
            and_(
                EventDB.id == event_id,
                EventDB.user_id == current_user.id
            )
        )
    )
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    # Update fields
    update_data = event_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(event, field, value)

    event.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(event)

    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: int,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an event

    Permanently deletes an event.
    """
    # Get event
    result = await db.execute(
        select(EventDB).where(
            and_(
                EventDB.id == event_id,
                EventDB.user_id == current_user.id
            )
        )
    )
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    # Delete event
    await db.delete(event)
    await db.commit()

    return None


@router.get("/upcoming/", response_model=List[EventResponse])
async def get_upcoming_events(
    days: int = Query(7, ge=1, le=90, description="Number of days to look ahead"),
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get upcoming events

    Returns events scheduled in the next N days.
    """
    now = datetime.now(current_user.timezone if hasattr(current_user, 'timezone') else None)
    end_date = now + timedelta(days=days)

    result = await db.execute(
        select(EventDB).where(
            and_(
                EventDB.user_id == current_user.id,
                EventDB.start_time >= now,
                EventDB.start_time <= end_date
            )
        ).order_by(EventDB.start_time)
    )

    events = result.scalars().all()
    return events


@router.get("/today/", response_model=List[EventResponse])
async def get_today_events(
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get today's events

    Returns all events scheduled for today.
    """
    now = datetime.now(current_user.timezone if hasattr(current_user, 'timezone') else None)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = start_of_day + timedelta(days=1)

    result = await db.execute(
        select(EventDB).where(
            and_(
                EventDB.user_id == current_user.id,
                EventDB.start_time >= start_of_day,
                EventDB.start_time < end_of_day
            )
        ).order_by(EventDB.start_time)
    )

    events = result.scalars().all()
    return events


@router.post("/batch", response_model=List[EventResponse])
async def create_events_batch(
    events_data: List[EventCreate],
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create multiple events at once

    Batch creation of events for better performance.
    """
    db_events = []

    for event_data in events_data:
        db_event = EventDB(
            user_id=current_user.id,
            **event_data.model_dump()
        )
        db_events.append(db_event)

    db.add_all(db_events)
    await db.commit()

    # Refresh all events
    for event in db_events:
        await db.refresh(event)

    return db_events
