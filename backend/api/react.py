"""
ReAct reasoning API endpoints
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.agents.react_agent import ReActAgent

router = APIRouter()


class ReActRequest(BaseModel):
    """Request model for ReAct reasoning"""
    task: str = Field(..., description="任务描述", min_length=1)
    context: Optional[str] = Field("", description="额外上下文")
    max_iterations: Optional[int] = Field(10, description="最大迭代次数", ge=1, le=20)
    verbose: Optional[bool] = Field(True, description="是否输出详细日志")

    class Config:
        json_schema_extra = {
            "example": {
                "task": "为用户规划明天的健身和饮食计划",
                "context": "用户目标：减脂，当前体重70kg",
                "max_iterations": 10,
                "verbose": True
            }
        }


class ReActResponse(BaseModel):
    """Response model for ReAct reasoning"""
    success: bool
    answer: str
    reasoning_history: list
    iterations: int
    error: Optional[str] = None


@router.post("/run", response_model=ReActResponse)
async def run_react_reasoning(request: ReActRequest):
    """
    Run ReAct (Reasoning + Acting) agent on a task

    This endpoint demonstrates explicit reasoning with the ReAct pattern:
    - Thought: Agent reasons about what to do
    - Action: Agent calls a tool/function
    - Observation: Agent observes the result
    - Repeat until task is complete

    The reasoning history is returned for transparency and debugging.
    """
    try:
        # Initialize ReAct agent with available tools
        tools = _get_available_tools()
        agent = ReActAgent(
            llm_client=None,  # TODO: Initialize LLM client
            tools=tools,
            max_iterations=request.max_iterations,
            verbose=request.verbose
        )

        # Run reasoning
        result = await agent.run(
            task=request.task,
            context=request.context
        )

        return ReActResponse(
            success=result["success"],
            answer=result["answer"],
            reasoning_history=result["history"],
            iterations=result["iterations"]
        )

    except Exception as e:
        return ReActResponse(
            success=False,
            answer="",
            reasoning_history=[],
            iterations=0,
            error=str(e)
        )


@router.get("/history/{session_id}")
async def get_reasoning_history(session_id: str):
    """
    Get reasoning history for a specific session

    Useful for debugging and understanding agent behavior.
    """
    # TODO: Implement session storage and retrieval
    raise HTTPException(status_code=501, detail="Not implemented yet")


def _get_available_tools() -> dict:
    """Get dictionary of available tools for ReAct agent"""
    # TODO: Implement tool registry
    return {
        "create_event": lambda **kwargs: {"status": "created", "event": kwargs},
        "check_conflicts": lambda events: {"conflicts": []},
        "get_user_preferences": lambda user_id: {"timezone": "Asia/Shanghai"}
    }
