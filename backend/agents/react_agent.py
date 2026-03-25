"""
ReAct (Reasoning + Acting) Agent Implementation

This module implements the ReAct pattern for explicit reasoning:
Thought → Action → Observation → ... → Answer

Reference: https://arxiv.org/abs/2210.03629
"""

from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import json
import re


class StepType(Enum):
    """Types of steps in ReAct loop"""
    THOUGHT = "thought"
    ACTION = "action"
    OBSERVATION = "observation"
    ANSWER = "answer"
    ERROR = "error"


@dataclass
class ReActStep:
    """Single step in ReAct reasoning process"""
    step_number: int
    step_type: StepType
    content: str
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step": self.step_number,
            "type": self.step_type.value,
            "content": self.content,
            "metadata": self.metadata or {}
        }


@dataclass
class ToolCall:
    """Represents a tool/function call"""
    tool_name: str
    arguments: Dict[str, Any]
    result: Optional[Any] = None
    error: Optional[str] = None


class ReActAgent:
    """
    ReAct Agent that performs explicit reasoning with tools

    The agent follows this loop:
    1. Thought: Reason about what to do next
    2. Action: Call a tool/function
    3. Observation: Observe the result
    4. Repeat until task is complete
    """

    def __init__(
        self,
        llm_client: Any,
        tools: Dict[str, Callable],
        max_iterations: int = 10,
        verbose: bool = True
    ):
        """
        Initialize ReAct Agent

        Args:
            llm_client: LLM client for generating thoughts and actions
            tools: Dictionary of available tools {name: function}
            max_iterations: Maximum reasoning iterations
            verbose: Whether to print reasoning steps
        """
        self.llm_client = llm_client
        self.tools = tools
        self.max_iterations = max_iterations
        self.verbose = verbose
        self.history: List[ReActStep] = []

    def _build_prompt(self, task: str, context: str = "") -> str:
        """Build ReAct prompt with task and available tools"""
        tool_descriptions = "\n".join([
            f"- {name}: {func.__doc__ or 'No description'}"
            for name, func in self.tools.items()
        ])

        prompt = f"""You are a helpful assistant that uses the ReAct (Reasoning + Acting) pattern to solve tasks.

Available Tools:
{tool_descriptions}

Task: {task}

{context}

Follow this format strictly:
Thought: [Your reasoning about what to do next]
Action: [Tool name to use]
Action Input: [JSON object with tool arguments]

After receiving an observation, continue with:
Thought: [Reasoning about the observation]
Action: [Next tool or "Finish"]
Action Input: [Arguments or final answer]

When you have the final answer, use:
Thought: [Final reasoning]
Action: Finish
Action Input: {{"answer": "Your final answer"}}

Begin!
"""
        return prompt

    def _parse_llm_response(self, response: str) -> tuple[Optional[str], Optional[str], Optional[Dict]]:
        """
        Parse LLM response to extract Thought, Action, and Action Input

        Returns:
            (thought, action, action_input)
        """
        thought_match = re.search(r"Thought:\s*(.+?)(?=\nAction:|\Z)", response, re.DOTALL)
        action_match = re.search(r"Action:\s*(.+?)(?=\nAction Input:|\Z)", response, re.DOTALL)
        input_match = re.search(r"Action Input:\s*(.+?)(?=\n\n|\Z)", response, re.DOTALL)

        thought = thought_match.group(1).strip() if thought_match else None
        action = action_match.group(1).strip() if action_match else None

        action_input = None
        if input_match:
            input_str = input_match.group(1).strip()
            try:
                action_input = json.loads(input_str)
            except json.JSONDecodeError:
                # Try to parse as simple key-value
                action_input = {"input": input_str}

        return thought, action, action_input

    async def run(self, task: str, context: str = "") -> Dict[str, Any]:
        """
        Run ReAct agent on a task

        Args:
            task: The task to solve
            context: Additional context

        Returns:
            Dictionary with final answer and reasoning history
        """
        self.history = []
        step_number = 0
        conversation_history = []

        initial_prompt = self._build_prompt(task, context)
        conversation_history.append({"role": "user", "content": initial_prompt})

        for iteration in range(self.max_iterations):
            step_number += 1

            # Get LLM response
            try:
                llm_response = await self._call_llm(conversation_history)

                # Parse response
                thought, action, action_input = self._parse_llm_response(llm_response)

                if not thought:
                    # Fallback: treat entire response as thought
                    thought = llm_response
                    action = "Finish"
                    action_input = {"answer": llm_response}

                # Record thought
                thought_step = ReActStep(
                    step_number=step_number,
                    step_type=StepType.THOUGHT,
                    content=thought
                )
                self.history.append(thought_step)
                if self.verbose:
                    print(f"\n💭 Thought {step_number}: {thought}")

                # Check if finished
                if action and action.lower() == "finish":
                    answer = action_input.get("answer", thought) if action_input else thought
                    answer_step = ReActStep(
                        step_number=step_number + 1,
                        step_type=StepType.ANSWER,
                        content=answer
                    )
                    self.history.append(answer_step)
                    if self.verbose:
                        print(f"\n✅ Answer: {answer}")

                    return {
                        "success": True,
                        "answer": answer,
                        "history": [step.to_dict() for step in self.history],
                        "iterations": iteration + 1
                    }

                # Execute action
                if action and action in self.tools:
                    step_number += 1
                    action_step = ReActStep(
                        step_number=step_number,
                        step_type=StepType.ACTION,
                        content=f"Tool: {action}",
                        metadata={"tool": action, "arguments": action_input}
                    )
                    self.history.append(action_step)
                    if self.verbose:
                        print(f"\n🔧 Action {step_number}: {action}")
                        print(f"   Input: {json.dumps(action_input, ensure_ascii=False)}")

                    # Call tool
                    try:
                        tool_func = self.tools[action]
                        if action_input:
                            result = await tool_func(**action_input) if hasattr(tool_func, '__call__') else tool_func
                        else:
                            result = await tool_func() if hasattr(tool_func, '__call__') else tool_func

                        observation = f"Tool '{action}' returned: {result}"
                    except Exception as e:
                        observation = f"Error calling tool '{action}': {str(e)}"
                        error_step = ReActStep(
                            step_number=step_number + 1,
                            step_type=StepType.ERROR,
                            content=observation
                        )
                        self.history.append(error_step)

                    # Record observation
                    step_number += 1
                    obs_step = ReActStep(
                        step_number=step_number,
                        step_type=StepType.OBSERVATION,
                        content=observation
                    )
                    self.history.append(obs_step)
                    if self.verbose:
                        print(f"\n👁️ Observation {step_number}: {observation}")

                    # Add to conversation
                    conversation_history.append({"role": "assistant", "content": llm_response})
                    conversation_history.append({"role": "user", "content": f"Observation: {observation}\n\nContinue reasoning."})
                else:
                    # Unknown action, ask LLM to retry
                    error_msg = f"Unknown action: {action}. Available tools: {', '.join(self.tools.keys())}"
                    conversation_history.append({"role": "assistant", "content": llm_response})
                    conversation_history.append({"role": "user", "content": error_msg})

            except Exception as e:
                error_step = ReActStep(
                    step_number=step_number + 1,
                    step_type=StepType.ERROR,
                    content=f"Error in iteration {iteration + 1}: {str(e)}"
                )
                self.history.append(error_step)
                if self.verbose:
                    print(f"\n❌ Error: {str(e)}")
                break

        # Max iterations reached
        return {
            "success": False,
            "answer": "Maximum iterations reached without finding answer",
            "history": [step.to_dict() for step in self.history],
            "iterations": self.max_iterations
        }

    async def _call_llm(self, messages: List[Dict[str, str]]) -> str:
        """Call LLM with conversation history"""
        # This should be implemented based on your LLM client
        # For now, return a placeholder
        raise NotImplementedError("LLM client integration needed")
