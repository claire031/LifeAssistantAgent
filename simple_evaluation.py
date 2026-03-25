#!/usr/bin/env python3
"""
Simple Evaluation Script for LifeAssistantAgent v2.0
"""

import requests
import time
import json
from datetime import datetime


def test_basic_functionality():
    """Test basic API functionality"""
    print("=" * 80)
    print("LifeAssistantAgent v2.0 - Basic Evaluation")
    print("=" * 80)
    print()

    results = {
        "timestamp": datetime.now().isoformat(),
        "tests": []
    }

    # Test 1: Health Check
    print("[1/5] Testing Health Check...")
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("PASS - Health check working")
            results["tests"].append({"name": "health_check", "status": "pass"})
        else:
            print(f"FAIL - Health check returned {response.status_code}")
            results["tests"].append({"name": "health_check", "status": "fail"})
    except Exception as e:
        print(f"FAIL - Health check error: {str(e)}")
        results["tests"].append({"name": "health_check", "status": "error"})
    print()

    # Test 2: LLM Connection
    print("[2/5] Testing LLM Connection...")
    try:
        response = requests.get("http://localhost:8000/api/test", timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get("api_key_configured"):
                print("PASS - LLM client configured")
                results["tests"].append({"name": "llm_connection", "status": "pass"})
            else:
                print("FAIL - API key not configured")
                results["tests"].append({"name": "llm_connection", "status": "fail"})
        else:
            print(f"FAIL - LLM test returned {response.status_code}")
            results["tests"].append({"name": "llm_connection", "status": "fail"})
    except Exception as e:
        print(f"FAIL - LLM test error: {str(e)}")
        results["tests"].append({"name": "llm_connection", "status": "error"})
    print()

    # Test 3: Simple Plan Generation
    print("[3/5] Testing Simple Plan Generation...")
    try:
        start_time = time.time()
        response = requests.post(
            "http://localhost:8000/api/plan",
            json={
                "prompt": "明天早上8点服用维生素C",
                "period": "day",
                "strategy": "priority",
                "include_thinking": False
            },
            timeout=30
        )
        elapsed = time.time() - start_time

        if response.status_code == 200:
            data = response.json()
            events = data.get("events", [])
            if len(events) >= 1:
                print(f"PASS - Generated {len(events)} event(s) in {elapsed:.2f}s")
                results["tests"].append({
                    "name": "simple_plan",
                    "status": "pass",
                    "events": len(events),
                    "time": elapsed
                })
            else:
                print("FAIL - No events generated")
                results["tests"].append({"name": "simple_plan", "status": "fail"})
        else:
            print(f"FAIL - Plan generation returned {response.status_code}")
            results["tests"].append({"name": "simple_plan", "status": "fail"})
    except Exception as e:
        print(f"FAIL - Plan generation error: {str(e)}")
        results["tests"].append({"name": "simple_plan", "status": "error"})
    print()

    # Test 4: Complex Plan Generation
    print("[4/5] Testing Complex Plan Generation...")
    try:
        start_time = time.time()
        response = requests.post(
            "http://localhost:8000/api/plan",
            json={
                "prompt": "明天早上8点服药，9点健身，12点午餐",
                "period": "day",
                "strategy": "priority",
                "include_thinking": False
            },
            timeout=30
        )
        elapsed = time.time() - start_time

        if response.status_code == 200:
            data = response.json()
            events = data.get("events", [])
            if len(events) >= 2:
                print(f"PASS - Generated {len(events)} event(s) in {elapsed:.2f}s")
                results["tests"].append({
                    "name": "complex_plan",
                    "status": "pass",
                    "events": len(events),
                    "time": elapsed
                })
            else:
                print(f"PARTIAL - Generated {len(events)} event(s), expected 3+")
                results["tests"].append({"name": "complex_plan", "status": "partial"})
        else:
            print(f"FAIL - Complex plan returned {response.status_code}")
            results["tests"].append({"name": "complex_plan", "status": "fail"})
    except Exception as e:
        print(f"FAIL - Complex plan error: {str(e)}")
        results["tests"].append({"name": "complex_plan", "status": "error"})
    print()

    # Test 5: Thinking Process
    print("[5/5] Testing Thinking Process...")
    try:
        response = requests.post(
            "http://localhost:8000/api/plan",
            json={
                "prompt": "明天早上8点服用维生素C",
                "period": "day",
                "strategy": "priority",
                "include_thinking": True
            },
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            thinking = data.get("thinking", "")
            if thinking:
                print(f"PASS - Thinking process available ({len(thinking)} chars)")
                results["tests"].append({
                    "name": "thinking_process",
                    "status": "pass",
                    "thinking_length": len(thinking)
                })
            else:
                print("PARTIAL - Thinking process not available")
                results["tests"].append({"name": "thinking_process", "status": "partial"})
        else:
            print(f"FAIL - Thinking test returned {response.status_code}")
            results["tests"].append({"name": "thinking_process", "status": "fail"})
    except Exception as e:
        print(f"FAIL - Thinking test error: {str(e)}")
        results["tests"].append({"name": "thinking_process", "status": "error"})
    print()

    # Summary
    print("=" * 80)
    print("EVALUATION SUMMARY")
    print("=" * 80)

    passed = sum(1 for t in results["tests"] if t["status"] == "pass")
    partial = sum(1 for t in results["tests"] if t["status"] == "partial")
    failed = sum(1 for t in results["tests"] if t["status"] in ["fail", "error"])
    total = len(results["tests"])

    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Partial: {partial}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {(passed / total * 100):.1f}%")
    print("=" * 80)

    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"evaluation_simple_{timestamp}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nResults saved to: {filename}")

    return results


if __name__ == "__main__":
    test_basic_functionality()
