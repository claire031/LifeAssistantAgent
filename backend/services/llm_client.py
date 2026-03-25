"""
LLM Client - DeepSeek API integration
"""

import os
import json
import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime


class DeepSeekClient:
    """Client for DeepSeek API"""

    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        self.base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

        if not self.api_key:
            raise ValueError("DEEPSEEK_API_KEY not found in environment variables")

    async def generate_plan(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        Generate a schedule plan using DeepSeek API

        Args:
            prompt: User's planning request
            system_prompt: System instructions for the model
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate

        Returns:
            Generated plan text
        """
        if system_prompt is None:
            system_prompt = self._get_default_system_prompt()

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
            )

            if response.status_code != 200:
                raise Exception(f"DeepSeek API error: {response.status_code} - {response.text}")

            result = response.json()
            return result["choices"][0]["message"]["content"]

    async def generate_with_thinking(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> Dict[str, Any]:
        """
        Generate plan with explicit thinking process

        Returns:
            Dict with 'thinking' and 'output' keys
        """
        if system_prompt is None:
            system_prompt = self._get_thinking_system_prompt()

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
            )

            if response.status_code != 200:
                raise Exception(f"DeepSeek API error: {response.status_code} - {response.text}")

            result = response.json()
            content = result["choices"][0]["message"]["content"]

            # Parse thinking and output
            return self._parse_thinking_output(content)

    def _get_default_system_prompt(self) -> str:
        """Get default system prompt for schedule generation"""
        return """你是一个专业的生活助理智能体，负责帮助用户规划日程。

你的任务是根据用户的需求，生成结构化的日程安排。请以JSON格式输出事件列表。

每个事件应包含以下字段：
- title: 事件标题
- category: 类别（用药/运动/饮食/其他）
- start_time: 开始时间（ISO 8601格式，如 "2026-02-27T08:00:00"）
- end_time: 结束时间（可选）
- duration_minutes: 持续时间（分钟）
- details: 详细说明
- reminder_minutes_before: 提前提醒时间（分钟，默认15）
- notes: 备注

输出格式示例：
```json
{
  "events": [
    {
      "title": "服用维生素C",
      "category": "用药",
      "start_time": "2026-02-27T08:00:00",
      "duration_minutes": 5,
      "details": "饭后服用，每次1片",
      "reminder_minutes_before": 15
    }
  ]
}
```

注意事项：
1. 时间格式必须是ISO 8601标准
2. 优先级：用药 > 运动 > 饮食 > 其他
3. 避免时间冲突，如有冲突请自动调整
4. 考虑用户的健康状况和偏好
"""

    def _get_thinking_system_prompt(self) -> str:
        """Get system prompt for thinking process"""
        return """你是一个专业的生活助理智能体，使用ReAct模式进行推理。

请按照以下格式输出：

<thinking>
在这里写下你的思考过程：
1. 分析用户需求
2. 识别关键信息
3. 规划事件安排
4. 检查时间冲突
5. 优化调整
</thinking>

<output>
{
  "events": [
    // JSON格式的事件列表
  ]
}
</output>

确保thinking部分详细记录你的推理过程，output部分输出标准JSON格式。
"""

    def _parse_thinking_output(self, content: str) -> Dict[str, Any]:
        """Parse content with thinking tags"""
        thinking = ""
        output = ""

        # Extract thinking
        if "<thinking>" in content and "</thinking>" in content:
            start = content.index("<thinking>") + len("<thinking>")
            end = content.index("</thinking>")
            thinking = content[start:end].strip()

        # Extract output
        if "<output>" in content and "</output>" in content:
            start = content.index("<output>") + len("<output>")
            end = content.index("</output>")
            output = content[start:end].strip()
        else:
            # If no output tags, use entire content
            output = content

        return {
            "thinking": thinking,
            "output": output,
            "raw_content": content
        }

    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        Generic chat completion

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate

        Returns:
            Assistant's response
        """
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                }
            )

            if response.status_code != 200:
                raise Exception(f"DeepSeek API error: {response.status_code} - {response.text}")

            result = response.json()
            return result["choices"][0]["message"]["content"]


# Singleton instance
_client: Optional[DeepSeekClient] = None


def get_llm_client() -> DeepSeekClient:
    """Get or create LLM client singleton"""
    global _client
    if _client is None:
        _client = DeepSeekClient()
    return _client
