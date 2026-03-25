#!/usr/bin/env python3
"""
Simple synchronous API test
"""

import requests
import json


def test_health():
    """Test health check"""
    print("Testing Health Check...")
    response = requests.get("http://localhost:8000/health")
    print(f"Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    print()


def test_llm_connection():
    """Test LLM connection"""
    print("Testing LLM Connection...")
    response = requests.get("http://localhost:8000/api/test")
    print(f"Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    print()


def test_plan_generation():
    """Test plan generation"""
    print("Testing Plan Generation...")

    data = {
        "prompt": "明天早上8点服用维生素C",
        "period": "day",
        "strategy": "priority",
        "include_thinking": False
    }

    print(f"Request: {json.dumps(data, indent=2, ensure_ascii=False)}")

    response = requests.post(
        "http://localhost:8000/api/plan",
        json=data,
        timeout=30
    )

    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        result = response.json()
        print("Success!")
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"Error: {response.text}")
    print()


if __name__ == "__main__":
    print("=" * 80)
    print("LifeAssistantAgent v2.0 - Simple API Test")
    print("=" * 80)
    print()

    try:
        test_health()
        test_llm_connection()
        test_plan_generation()

        print("=" * 80)
        print("Tests completed!")
        print("=" * 80)

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
