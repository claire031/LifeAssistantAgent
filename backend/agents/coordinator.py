"""
Coordinator Agent - Main orchestration agent
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from backend.agents.react_agent import ReActAgent
from backend.models.event import EventResponse


@dataclass
class PlanResult:
    """Result from plan generation"""
    events: List[EventResponse]
    raw_output: str
    reasoning_history: Optional[List[Dict]] = None
    metadata: Optional[Dict[str, Any]] = None


class CoordinatorAgent:
    """
    Main coordinator agent that orchestrates sub-agents

    Responsibilities:
    - Route tasks to appropriate sub-agents
    - Integrate results from multiple agents
    - Resolve conflicts and inconsistencies
    - Generate final structured output
    """

    def __init__(self, use_react: bool = True):
        self.use_react = use_react
        self.sub_agents = self._initialize_sub_agents()
        self.react_agent = None

        if use_react:
            self.react_agent = ReActAgent(
                llm_client=None,  # TODO: Initialize
                tools=self._get_coordinator_tools(),
                max_iterations=10,
                verbose=True
            )

    def _initialize_sub_agents(self) -> Dict[str, Any]:
        """Initialize specialized sub-agents"""
        return {
            "sports_diet": SportsDietAgent(),
            "transport": TransportAgent(),
            "emotional": EmotionalCompanionAgent(),
            "scheduler": SchedulerAgent()
        }

    def _get_coordinator_tools(self) -> Dict[str, callable]:
        """Get tools available to coordinator"""
        return {
            "route_to_sports_diet": self._route_to_sports_diet,
            "route_to_transport": self._route_to_transport,
            "route_to_emotional": self._route_to_emotional,
            "route_to_scheduler": self._route_to_scheduler,
            "integrate_results": self._integrate_results,
            "check_conflicts": self._check_conflicts
        }

    async def generate_plan(
        self,
        prompt: str,
        horizon: str = "week",
        start_date: Optional[str] = None,
        max_iterations: int = 5
    ) -> PlanResult:
        """
        Generate structured plan from user prompt

        Args:
            prompt: User's natural language request
            horizon: Planning horizon (day/week/month/quarter)
            start_date: Optional start date
            max_iterations: Max reasoning iterations

        Returns:
            PlanResult with events and metadata
        """
        if self.use_react and self.react_agent:
            # Use ReAct reasoning
            task = self._build_planning_task(prompt, horizon, start_date)
            result = await self.react_agent.run(task)

            # Parse events from ReAct output
            events = self._parse_events_from_output(result["answer"])

            return PlanResult(
                events=events,
                raw_output=result["answer"],
                reasoning_history=result["history"],
                metadata={
                    "iterations": result["iterations"],
                    "success": result["success"]
                }
            )
        else:
            # Direct agent coordination without ReAct
            return await self._direct_coordination(prompt, horizon, start_date)

    def _build_planning_task(self, prompt: str, horizon: str, start_date: Optional[str]) -> str:
        """Build task description for ReAct agent"""
        base_time = datetime.now().isoformat()
        start = start_date or datetime.now().date().isoformat()

        return f"""
Task: Generate a structured schedule plan based on user requirements.

User Request: {prompt}

Planning Parameters:
- Current Time: {base_time}
- Planning Horizon: {horizon}
- Start Date: {start}

Requirements:
1. Analyze the user request and identify all events/tasks
2. Route fitness/diet-related tasks to sports_diet agent
3. Route transport/commute-related tasks to transport agent
4. Route emotional support needs to emotional agent
5. Route general scheduling to scheduler agent
6. Integrate all results into a unified schedule
7. Check for time conflicts and resolve them
8. Output structured JSON with events

Each event must include:
- title: Event name
- category: 运动/饮食/交通/情感/其他
- start_time: ISO 8601 format with timezone
- end_time or duration_minutes
- details: Specific information
- reminder_minutes_before: Minutes before event to remind

Use the available tools to coordinate sub-agents and generate the final plan.
"""

    async def _route_to_sports_diet(self, task: str) -> Dict[str, Any]:
        """Route task to sports and diet agent"""
        agent = self.sub_agents["sports_diet"]
        return await agent.process(task)

    async def _route_to_transport(self, task: str) -> Dict[str, Any]:
        """Route task to transport agent"""
        agent = self.sub_agents["transport"]
        return await agent.process(task)

    async def _route_to_emotional(self, task: str) -> Dict[str, Any]:
        """Route task to emotional companion agent"""
        agent = self.sub_agents["emotional"]
        return await agent.process(task)

    async def _route_to_scheduler(self, task: str) -> Dict[str, Any]:
        """Route task to scheduler agent"""
        agent = self.sub_agents["scheduler"]
        return await agent.process(task)

    async def _integrate_results(self, results: List[Dict]) -> List[EventResponse]:
        """Integrate results from multiple sub-agents"""
        all_events = []

        for result in results:
            if "events" in result:
                all_events.extend(result["events"])

        # Sort by start time
        all_events.sort(key=lambda e: e.start_time)

        return all_events

    async def _check_conflicts(self, events: List[EventResponse]) -> List[Dict]:
        """Check for time conflicts in events"""
        conflicts = []

        for i in range(len(events) - 1):
            event_a = events[i]
            event_b = events[i + 1]

            end_a = event_a.end_time or event_a.start_time
            if end_a > event_b.start_time:
                conflicts.append({
                    "event_a": event_a.title,
                    "event_b": event_b.title,
                    "overlap": (end_a - event_b.start_time).total_seconds() / 60
                })

        return conflicts

    async def _direct_coordination(
        self,
        prompt: str,
        horizon: str,
        start_date: Optional[str]
    ) -> PlanResult:
        """Direct coordination without ReAct reasoning"""
        # Analyze prompt and route to appropriate agents
        tasks = self._analyze_prompt(prompt)

        results = []
        for task in tasks:
            agent_type = task["agent"]
            agent = self.sub_agents[agent_type]
            result = await agent.process(task["content"])
            results.append(result)

        # Integrate results
        events = await self._integrate_results(results)

        return PlanResult(
            events=events,
            raw_output=str(results),
            reasoning_history=None,
            metadata={"method": "direct_coordination"}
        )

    def _analyze_prompt(self, prompt: str) -> List[Dict[str, str]]:
        """Analyze prompt and determine which agents to use"""
        tasks = []

        # Simple keyword-based routing
        if any(kw in prompt for kw in ["运动", "健身", "锻炼", "饮食", "减脂", "增肌", "吃饭", "餐", "营养"]):
            tasks.append({"agent": "sports_diet", "content": prompt})

        if any(kw in prompt for kw in ["交通", "出行", "路线", "导航", "开车", "坐车", "地铁", "公交", "打车"]):
            tasks.append({"agent": "transport", "content": prompt})

        if any(kw in prompt for kw in ["心情", "情绪", "压力", "焦虑", "陪伴", "聊天", "倾诉", "安慰"]):
            tasks.append({"agent": "emotional", "content": prompt})

        if not tasks:
            tasks.append({"agent": "scheduler", "content": prompt})

        return tasks

    def _parse_events_from_output(self, output: str) -> List[EventResponse]:
        """Parse events from agent output"""
        # TODO: Implement robust parsing
        # For now, return empty list
        return []


class SportsDietAgent:
    """
    Specialized agent for sports and diet planning

    Responsibilities:
    - Generate exercise plans based on fitness goals
    - Create meal plans considering nutrition requirements
    - Calculate calories and macros
    - Suggest workout routines
    - Provide dietary recommendations
    """

    def __init__(self):
        """Initialize sports and diet agent with tool interfaces"""
        self.tools = {
            "get_exercise_plan": None,  # Tool interface: Generate exercise plan
            "calculate_calories": None,  # Tool interface: Calculate calorie burn/intake
            "get_nutrition_info": None,  # Tool interface: Get food nutrition data
            "generate_meal_plan": None,  # Tool interface: Generate meal suggestions
            "check_dietary_restriction": None,  # Tool interface: Check allergies/restrictions
        }

    async def process(self, task: str) -> Dict[str, Any]:
        """
        Process sports and diet related task

        Args:
            task: User request related to fitness or diet

        Returns:
            Dictionary containing events and recommendations
        """
        # TODO: Implement sports/diet planning logic with LLM
        # Will use self.tools when they are configured
        return {
            "agent": "sports_diet",
            "events": [],
            "recommendations": [],
            "nutrition_info": {}
        }


class TransportAgent:
    """
    Specialized agent for transportation and commute planning

    Responsibilities:
    - Plan optimal routes for commuting
    - Estimate travel time
    - Suggest transportation modes
    - Check traffic conditions
    - Provide navigation assistance
    """

    def __init__(self):
        """Initialize transport agent with tool interfaces"""
        self.tools = {
            "search_route": None,  # Tool interface: Find optimal route
            "estimate_travel_time": None,  # Tool interface: Calculate travel duration
            "get_traffic_info": None,  # Tool interface: Get real-time traffic
            "search_location": None,  # Tool interface: Search for places
            "get_public_transport": None,  # Tool interface: Get bus/metro schedules
        }

    async def process(self, task: str) -> Dict[str, Any]:
        """
        Process transport related task

        Args:
            task: User request related to transportation

        Returns:
            Dictionary containing events and route information
        """
        # TODO: Implement transport planning logic with LLM
        # Will use self.tools when they are configured
        return {
            "agent": "transport",
            "events": [],
            "routes": [],
            "travel_time": None
        }


class EmotionalCompanionAgent:
    """
    Specialized agent for emotional support and companionship

    Responsibilities:
    - Provide empathetic responses
    - Offer emotional support
    - Suggest stress relief activities
    - Create mood-boosting schedules
    - Engage in supportive conversations
    """

    def __init__(self):
        """Initialize emotional companion agent with tool interfaces"""
        self.tools = {
            "analyze_sentiment": None,  # Tool interface: Analyze user's emotional state
            "suggest_activities": None,  # Tool interface: Suggest mood-boosting activities
            "get_motivational_content": None,  # Tool interface: Get quotes/affirmations
            "create_relaxation_plan": None,  # Tool interface: Generate relaxation schedule
            "track_mood": None,  # Tool interface: Track mood over time
        }

    async def process(self, task: str) -> Dict[str, Any]:
        """
        Process emotional support task

        Args:
            task: User request related to emotional needs

        Returns:
            Dictionary containing supportive response and suggestions
        """
        # TODO: Implement emotional support logic with LLM
        # Will use self.tools when they are configured
        return {
            "agent": "emotional",
            "events": [],
            "response": "",
            "suggestions": [],
            "mood_analysis": {}
        }


class SchedulerAgent:
    """
    Specialized agent for general scheduling

    Responsibilities:
    - Create general events and reminders
    - Manage calendar entries
    - Handle time-based tasks
    - Coordinate with other agents
    """

    def __init__(self):
        """Initialize scheduler agent with tool interfaces"""
        self.tools = {
            "create_event": None,  # Tool interface: Create calendar event
            "find_free_time": None,  # Tool interface: Find available time slots
            "set_reminder": None,  # Tool interface: Set reminders
            "check_conflicts": None,  # Tool interface: Check scheduling conflicts
            "reschedule_event": None,  # Tool interface: Reschedule existing events
        }

    async def process(self, task: str) -> Dict[str, Any]:
        """
        Process general scheduling task

        Args:
            task: User request for general scheduling

        Returns:
            Dictionary containing scheduled events
        """
        # TODO: Implement scheduling logic with LLM
        # Will use self.tools when they are configured
        return {
            "agent": "scheduler",
            "events": []
        }
