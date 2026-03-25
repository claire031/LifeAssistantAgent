#!/usr/bin/env python3
"""
Quick API test script
"""

import asyncio
import httpx
import json


async def test_health():
    """Test health check"""
    async with httpx.AsyncClient() as client:
        response = await client.get("http://localhost:8000/health")
        print("Health Check:")
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
        print()


async def test_llm_connection():
    """Test LLM connection"""
    async with httpx.AsyncClient() as client:
        response = await client.get("http://localhost:8000/api/test")
        print("LLM Connection Test:")
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
        print()


async def test_plan_simple():
    """Test simple plan generation"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        data = {
            "prompt": "明天早上8点服用维生素C，下午3点去健身房跑步30分钟",
            "period": "day",
            "strategy": "priority",
            "include_thinking": False
        }

        print("Testing Plan Generation (Simple):")
        print(f"Request: {json.dumps(data, indent=2, ensure_ascii=False)}")
        print()

        response = await client.post(
            "http://localhost:8000/api/plan",
            json=data
        )

        print(f"Status Code: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("Response:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"Error: {response.text}")
        print()


async def test_plan_with_thinking():
    """Test plan generation with thinking process"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        data = {
            "prompt": "帮我安排下周的健身计划，每周运动3次，每次1小时",
            "period": "week",
            "strategy": "priority",
            "include_thinking": True
        }

        print("Testing Plan Generation (With Thinking):")
        print(f"Request: {json.dumps(data, indent=2, ensure_ascii=False)}")
        print()

        response = await client.post(
            "http://localhost:8000/api/plan",
            json=data
        )

        print(f"Status Code: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("Response:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"Error: {response.text}")
        print()


async def main():
    """Run all tests"""
    print("=" * 80)
    print("LifeAssistantAgent v2.0 - API Tests")
    print("=" * 80)
    print()

    try:
        await test_health()
        await test_llm_connection()
        await test_plan_simple()
        # await test_plan_with_thinking()  # Uncomment to test thinking mode

        print("=" * 80)
        print("All tests completed!")
        print("=" * 80)

    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
