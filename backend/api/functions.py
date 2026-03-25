"""
Function Calling API - Structured tool definitions and direct invocation
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from datetime import datetime

from backend.api.auth import get_current_user
from backend.models import UserDB, EventCreate

router = APIRouter()


class FunctionParameter(BaseModel):
    """Parameter definition for a function"""
    name: str
    type: str
    description: str
    required: bool = True
    enum: Optional[List[str]] = None
    default: Optional[Any] = None


class FunctionDefinition(BaseModel):
    """OpenAPI-compatible function definition"""
    name: str
    description: str
    parameters: List[FunctionParameter]
    returns: Dict[str, Any]

    class Config:
        json_schema_extra = {
            "example": {
                "name": "create_event",
                "description": "创建新的日程事件",
                "parameters": [
                    {
                        "name": "title",
                        "type": "string",
                        "description": "事件标题",
                        "required": True
                    },
                    {
                        "name": "category",
                        "type": "string",
                        "description": "事件类别",
                        "required": False,
                        "enum": ["运动", "用药", "饮食", "其他"],
                        "default": "其他"
                    }
                ],
                "returns": {
                    "type": "object",
                    "description": "创建的事件对象"
                }
            }
        }


class FunctionCallRequest(BaseModel):
    """Request to call a function"""
    function_name: str = Field(..., description="函数名称")
    arguments: Dict[str, Any] = Field(..., description="函数参数")

    class Config:
        json_schema_extra = {
            "example": {
                "function_name": "create_event",
                "arguments": {
                    "title": "晨跑",
                    "category": "运动",
                    "start_time": "2026-02-28T07:00:00+08:00",
                    "duration_minutes": 30
                }
            }
        }


class FunctionCallResponse(BaseModel):
    """Response from function call"""
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None


# Available functions registry
AVAILABLE_FUNCTIONS = {}


def register_function(func: callable, definition: FunctionDefinition):
    """Register a function for calling"""
    AVAILABLE_FUNCTIONS[definition.name] = {
        "function": func,
        "definition": definition
    }


# Define available functions
CREATE_EVENT_DEF = FunctionDefinition(
    name="create_event",
    description="创建新的日程事件",
    parameters=[
        FunctionParameter(name="title", type="string", description="事件标题", required=True),
        FunctionParameter(name="category", type="string", description="事件类别", required=False,
                         enum=["运动", "用药", "饮食", "其他"], default="其他"),
        FunctionParameter(name="start_time", type="string", description="开始时间(ISO格式)", required=True),
        FunctionParameter(name="end_time", type="string", description="结束时间(ISO格式)", required=False),
        FunctionParameter(name="duration_minutes", type="integer", description="持续时间(分钟)", required=False),
        FunctionParameter(name="details", type="string", description="事件详情", required=False),
        FunctionParameter(name="reminder_minutes_before", type="integer", description="提前提醒(分钟)",
                         required=False, default=10),
    ],
    returns={"type": "object", "description": "创建的事件对象"}
)

CHECK_CONFLICTS_DEF = FunctionDefinition(
    name="check_conflicts",
    description="检查事件时间冲突",
    parameters=[
        FunctionParameter(name="events", type="array", description="事件列表", required=True),
    ],
    returns={"type": "array", "description": "冲突列表"}
)

GET_USER_PREFERENCES_DEF = FunctionDefinition(
    name="get_user_preferences",
    description="获取用户偏好设置",
    parameters=[
        FunctionParameter(name="user_id", type="integer", description="用户ID", required=True),
    ],
    returns={"type": "object", "description": "用户偏好对象"}
)

CALCULATE_OPTIMAL_TIME_DEF = FunctionDefinition(
    name="calculate_optimal_time",
    description="计算最佳时间安排",
    parameters=[
        FunctionParameter(name="event_type", type="string", description="事件类型", required=True),
        FunctionParameter(name="duration_minutes", type="integer", description="持续时间", required=True),
        FunctionParameter(name="constraints", type="object", description="时间约束", required=False),
    ],
    returns={"type": "string", "description": "建议的开始时间"}
)


# Function implementations
async def create_event_impl(user: UserDB, **kwargs) -> Dict[str, Any]:
    """Implementation of create_event function"""
    # This would integrate with the events API
    return {
        "id": 1,
        "user_id": user.id,
        **kwargs,
        "created_at": datetime.now().isoformat()
    }


async def check_conflicts_impl(events: List[Dict]) -> List[Dict]:
    """Implementation of check_conflicts function"""
    conflicts = []
    sorted_events = sorted(events, key=lambda e: e.get('start_time', ''))

    for i in range(len(sorted_events) - 1):
        event_a = sorted_events[i]
        event_b = sorted_events[i + 1]

        # Simple conflict detection
        end_a = event_a.get('end_time', event_a.get('start_time'))
        start_b = event_b.get('start_time')

        if end_a > start_b:
            conflicts.append({
                "event_a": event_a.get('title'),
                "event_b": event_b.get('title'),
                "overlap": "detected"
            })

    return conflicts


async def get_user_preferences_impl(user: UserDB) -> Dict[str, Any]:
    """Implementation of get_user_preferences function"""
    return {
        "timezone": user.timezone,
        "language": user.language,
        "notification_email": user.notification_email,
        "notification_sms": user.notification_sms,
        "fitness_goal": user.fitness_goal
    }


async def calculate_optimal_time_impl(event_type: str, duration_minutes: int, constraints: Dict = None) -> str:
    """Implementation of calculate_optimal_time function"""
    # Simple heuristic-based time calculation
    now = datetime.now()

    # Default optimal times by event type
    optimal_hours = {
        "运动": 18,  # 6 PM
        "用药": 8,   # 8 AM
        "饮食": 12,  # 12 PM
        "其他": 14   # 2 PM
    }

    hour = optimal_hours.get(event_type, 14)
    optimal_time = now.replace(hour=hour, minute=0, second=0, microsecond=0)

    return optimal_time.isoformat()


# Register functions
register_function(create_event_impl, CREATE_EVENT_DEF)
register_function(check_conflicts_impl, CHECK_CONFLICTS_DEF)
register_function(get_user_preferences_impl, GET_USER_PREFERENCES_DEF)
register_function(calculate_optimal_time_impl, CALCULATE_OPTIMAL_TIME_DEF)


@router.get("/", response_model=List[FunctionDefinition])
async def list_functions():
    """
    List all available functions

    Returns OpenAPI-compatible function definitions.
    """
    return [info["definition"] for info in AVAILABLE_FUNCTIONS.values()]


@router.get("/{function_name}", response_model=FunctionDefinition)
async def get_function_definition(function_name: str):
    """
    Get definition for a specific function
    """
    if function_name not in AVAILABLE_FUNCTIONS:
        raise HTTPException(status_code=404, detail="Function not found")

    return AVAILABLE_FUNCTIONS[function_name]["definition"]


@router.post("/call", response_model=FunctionCallResponse)
async def call_function(
    request: FunctionCallRequest,
    current_user: UserDB = Depends(get_current_user)
):
    """
    Call a function directly

    This endpoint allows direct invocation of registered functions.
    Useful for testing and for agents that need to call tools.
    """
    if request.function_name not in AVAILABLE_FUNCTIONS:
        return FunctionCallResponse(
            success=False,
            error=f"Function '{request.function_name}' not found"
        )

    try:
        func_info = AVAILABLE_FUNCTIONS[request.function_name]
        func = func_info["function"]

        # Call function with user context
        result = await func(user=current_user, **request.arguments)

        return FunctionCallResponse(
            success=True,
            result=result
        )

    except Exception as e:
        return FunctionCallResponse(
            success=False,
            error=str(e)
        )


@router.post("/batch", response_model=List[FunctionCallResponse])
async def call_functions_batch(
    requests: List[FunctionCallRequest],
    current_user: UserDB = Depends(get_current_user)
):
    """
    Call multiple functions in batch

    Executes multiple function calls and returns all results.
    """
    responses = []

    for req in requests:
        response = await call_function(req, current_user)
        responses.append(response)

    return responses


@router.get("/schema/openapi")
async def get_openapi_schema():
    """
    Get OpenAPI schema for all functions

    Returns a schema compatible with OpenAI function calling format.
    """
    functions_schema = []

    for func_info in AVAILABLE_FUNCTIONS.values():
        definition = func_info["definition"]

        # Convert to OpenAI format
        parameters = {
            "type": "object",
            "properties": {},
            "required": []
        }

        for param in definition.parameters:
            parameters["properties"][param.name] = {
                "type": param.type,
                "description": param.description
            }

            if param.enum:
                parameters["properties"][param.name]["enum"] = param.enum

            if param.required:
                parameters["required"].append(param.name)

        functions_schema.append({
            "name": definition.name,
            "description": definition.description,
            "parameters": parameters
        })

    return {"functions": functions_schema}
