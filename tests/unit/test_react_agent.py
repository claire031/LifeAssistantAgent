"""
Unit tests for ReAct Agent
"""

import pytest
from backend.agents.react_agent import ReActAgent, ReActStep, StepType


@pytest.fixture
def mock_tools():
    """Mock tools for testing"""
    async def mock_create_event(**kwargs):
        return {"id": 1, "title": kwargs.get("title")}

    async def mock_check_conflicts(events):
        return {"conflicts": []}

    return {
        "create_event": mock_create_event,
        "check_conflicts": mock_check_conflicts
    }


@pytest.mark.asyncio
async def test_react_agent_initialization(mock_tools):
    """Test ReAct agent initialization"""
    agent = ReActAgent(
        llm_client=None,
        tools=mock_tools,
        max_iterations=5,
        verbose=False
    )

    assert agent.tools == mock_tools
    assert agent.max_iterations == 5
    assert len(agent.history) == 0


@pytest.mark.asyncio
async def test_react_step_creation():
    """Test ReAct step creation"""
    step = ReActStep(
        step_number=1,
        step_type=StepType.THOUGHT,
        content="I need to create an event",
        metadata={"test": "data"}
    )

    assert step.step_number == 1
    assert step.step_type == StepType.THOUGHT
    assert step.content == "I need to create an event"
    assert step.metadata == {"test": "data"}

    # Test to_dict
    step_dict = step.to_dict()
    assert step_dict["step"] == 1
    assert step_dict["type"] == "thought"
    assert step_dict["content"] == "I need to create an event"


def test_step_type_enum():
    """Test StepType enum values"""
    assert StepType.THOUGHT.value == "thought"
    assert StepType.ACTION.value == "action"
    assert StepType.OBSERVATION.value == "observation"
    assert StepType.ANSWER.value == "answer"
    assert StepType.ERROR.value == "error"


@pytest.mark.asyncio
async def test_tool_execution(mock_tools):
    """Test tool execution"""
    result = await mock_tools["create_event"](title="Test Event")
    assert result["id"] == 1
    assert result["title"] == "Test Event"

    conflicts = await mock_tools["check_conflicts"]([])
    assert conflicts["conflicts"] == []
