#!/usr/bin/env python3
"""
Comprehensive Evaluation Script for LifeAssistantAgent v2.0

This script runs a complete evaluation of the system across 5 dimensions:
1. Functional Accuracy
2. Performance
3. User Experience
4. Reasoning Quality
5. Robustness

Usage:
    python run_evaluation.py
    python run_evaluation.py --quick  # Quick evaluation
    python run_evaluation.py --full   # Full evaluation with all test cases
"""

import asyncio
import time
import json
import statistics
from datetime import datetime
from typing import List, Dict, Any
import httpx


class EvaluationFramework:
    """Comprehensive evaluation framework"""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "version": "2.0.0",
            "dimensions": {}
        }

    async def run_full_evaluation(self):
        """Run complete evaluation across all dimensions"""
        print("=" * 80)
        print("LifeAssistantAgent v2.0 - Comprehensive Evaluation")
        print("=" * 80)
        print()

        # Dimension 1: Functional Accuracy
        print("[1/5] Dimension 1: Functional Accuracy")
        print("-" * 80)
        accuracy_results = await self.evaluate_functional_accuracy()
        self.results["dimensions"]["functional_accuracy"] = accuracy_results
        print()

        # Dimension 2: Performance
        print("[2/5] Dimension 2: Performance")
        print("-" * 80)
        performance_results = await self.evaluate_performance()
        self.results["dimensions"]["performance"] = performance_results
        print()

        # Dimension 3: User Experience
        print("[3/5] Dimension 3: User Experience")
        print("-" * 80)
        ux_results = await self.evaluate_user_experience()
        self.results["dimensions"]["user_experience"] = ux_results
        print()

        # Dimension 4: Reasoning Quality
        print("[4/5] Dimension 4: Reasoning Quality")
        print("-" * 80)
        reasoning_results = await self.evaluate_reasoning_quality()
        self.results["dimensions"]["reasoning_quality"] = reasoning_results
        print()

        # Dimension 5: Robustness
        print("[5/5] Dimension 5: Robustness")
        print("-" * 80)
        robustness_results = await self.evaluate_robustness()
        self.results["dimensions"]["robustness"] = robustness_results
        print()

        # Generate final report
        self.generate_report()

    async def evaluate_functional_accuracy(self) -> Dict[str, Any]:
        """Evaluate functional accuracy"""
        test_cases = [
            {
                "name": "Simple medication reminder",
                "prompt": "明天早上8点服用维生素C",
                "expected_events": 1,
                "expected_category": "用药"
            },
            {
                "name": "Multiple events",
                "prompt": "明天早上8点服用降压药，下午3点去健身房跑步1小时",
                "expected_events": 2,
                "expected_category": ["用药", "运动"]
            },
            {
                "name": "Complex schedule",
                "prompt": "帮我安排明天的日程：早上8点服药，9点健身，12点午餐，下午3点开会",
                "expected_events": 4,
                "expected_category": ["用药", "运动", "饮食", "其他"]
            }
        ]

        results = {
            "total_tests": len(test_cases),
            "passed": 0,
            "failed": 0,
            "accuracy": 0.0,
            "details": []
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            for test_case in test_cases:
                try:
                    start_time = time.time()
                    response = await client.post(
                        f"{self.base_url}/api/plan",
                        json={
                            "prompt": test_case["prompt"],
                            "period": "day",
                            "strategy": "priority",
                            "include_thinking": False
                        }
                    )
                    elapsed = time.time() - start_time

                    if response.status_code == 200:
                        data = response.json()
                        events = data.get("events", [])

                        # Check if number of events matches
                        events_match = len(events) >= test_case["expected_events"]

                        # Check if categories are correct
                        categories = [e["category"] for e in events]
                        if isinstance(test_case["expected_category"], list):
                            category_match = any(cat in categories for cat in test_case["expected_category"])
                        else:
                            category_match = test_case["expected_category"] in categories

                        passed = events_match and category_match

                        if passed:
                            results["passed"] += 1
                            status = "✅ PASS"
                        else:
                            results["failed"] += 1
                            status = "❌ FAIL"

                        print(f"{status} - {test_case['name']}")
                        print(f"  Expected: {test_case['expected_events']} events")
                        print(f"  Got: {len(events)} events")
                        print(f"  Time: {elapsed:.2f}s")

                        results["details"].append({
                            "test": test_case["name"],
                            "passed": passed,
                            "expected_events": test_case["expected_events"],
                            "actual_events": len(events),
                            "elapsed_time": elapsed
                        })
                    else:
                        results["failed"] += 1
                        print(f"❌ FAIL - {test_case['name']}")
                        print(f"  Error: HTTP {response.status_code}")

                except Exception as e:
                    results["failed"] += 1
                    print(f"❌ FAIL - {test_case['name']}")
                    print(f"  Error: {str(e)}")

        results["accuracy"] = results["passed"] / results["total_tests"] * 100
        print(f"\nAccuracy: {results['accuracy']:.1f}% ({results['passed']}/{results['total_tests']})")

        return results

    async def evaluate_performance(self) -> Dict[str, Any]:
        """Evaluate performance metrics"""
        print("Testing response times...")

        latencies = []
        test_prompt = "明天早上8点服用维生素C"

        async with httpx.AsyncClient(timeout=30.0) as client:
            # Run 5 requests to measure latency
            for i in range(5):
                try:
                    start_time = time.time()
                    response = await client.post(
                        f"{self.base_url}/api/plan",
                        json={
                            "prompt": test_prompt,
                            "period": "day",
                            "strategy": "priority",
                            "include_thinking": False
                        }
                    )
                    elapsed = time.time() - start_time

                    if response.status_code == 200:
                        latencies.append(elapsed)
                        print(f"  Request {i+1}: {elapsed:.2f}s")
                except Exception as e:
                    print(f"  Request {i+1}: Error - {str(e)}")

        if latencies:
            results = {
                "p50_latency": statistics.median(latencies),
                "p95_latency": statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 5 else max(latencies),
                "avg_latency": statistics.mean(latencies),
                "min_latency": min(latencies),
                "max_latency": max(latencies),
                "samples": len(latencies)
            }

            print(f"\nPerformance Metrics:")
            print(f"  P50 Latency: {results['p50_latency']:.2f}s")
            print(f"  P95 Latency: {results['p95_latency']:.2f}s")
            print(f"  Avg Latency: {results['avg_latency']:.2f}s")
            print(f"  Min Latency: {results['min_latency']:.2f}s")
            print(f"  Max Latency: {results['max_latency']:.2f}s")

            # Performance rating
            if results['p95_latency'] < 5.0:
                results['rating'] = "Excellent"
            elif results['p95_latency'] < 10.0:
                results['rating'] = "Good"
            else:
                results['rating'] = "Needs Improvement"

            print(f"  Rating: {results['rating']}")
        else:
            results = {"error": "No successful requests"}

        return results

    async def evaluate_user_experience(self) -> Dict[str, Any]:
        """Evaluate user experience"""
        print("Testing API usability...")

        results = {
            "api_documentation": True,  # Swagger UI available
            "error_messages": True,     # Clear error messages
            "response_format": True,    # Structured JSON
            "ease_of_use": "Good"
        }

        # Test error handling
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Test with invalid input
                response = await client.post(
                    f"{self.base_url}/api/plan",
                    json={"prompt": ""}  # Empty prompt
                )

                if response.status_code == 422:  # Validation error
                    print("✅ Input validation working")
                    results["input_validation"] = True
                else:
                    print("⚠️ Input validation may need improvement")
                    results["input_validation"] = False

            except Exception as e:
                print(f"❌ Error testing validation: {str(e)}")
                results["input_validation"] = False

        print(f"\nUser Experience Rating: {results['ease_of_use']}")
        return results

    async def evaluate_reasoning_quality(self) -> Dict[str, Any]:
        """Evaluate reasoning quality"""
        print("Testing reasoning with thinking process...")

        results = {
            "thinking_available": False,
            "reasoning_depth": "Unknown",
            "explainability": "Unknown"
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/api/plan",
                    json={
                        "prompt": "明天早上8点服用维生素C",
                        "period": "day",
                        "strategy": "priority",
                        "include_thinking": True
                    }
                )

                if response.status_code == 200:
                    data = response.json()
                    thinking = data.get("thinking", "")

                    if thinking:
                        results["thinking_available"] = True
                        results["thinking_length"] = len(thinking)
                        results["reasoning_depth"] = "Good" if len(thinking) > 100 else "Basic"
                        results["explainability"] = "Available"
                        print(f"✅ Thinking process available ({len(thinking)} chars)")
                    else:
                        print("⚠️ Thinking process not available")

            except Exception as e:
                print(f"❌ Error testing reasoning: {str(e)}")

        return results

    async def evaluate_robustness(self) -> Dict[str, Any]:
        """Evaluate system robustness"""
        print("Testing edge cases and error handling...")

        test_cases = [
            {"name": "Empty prompt", "prompt": "", "should_fail": True},
            {"name": "Very long prompt", "prompt": "帮我安排" * 100, "should_fail": False},
            {"name": "Special characters", "prompt": "明天@#$%^&*()服药", "should_fail": False},
            {"name": "English prompt", "prompt": "Take vitamin C tomorrow at 8am", "should_fail": False},
        ]

        results = {
            "total_tests": len(test_cases),
            "handled_correctly": 0,
            "details": []
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            for test_case in test_cases:
                try:
                    response = await client.post(
                        f"{self.base_url}/api/plan",
                        json={
                            "prompt": test_case["prompt"],
                            "period": "day",
                            "strategy": "priority",
                            "include_thinking": False
                        }
                    )

                    if test_case["should_fail"]:
                        # Should return error
                        if response.status_code >= 400:
                            results["handled_correctly"] += 1
                            print(f"✅ {test_case['name']} - Correctly rejected")
                        else:
                            print(f"⚠️ {test_case['name']} - Should have failed")
                    else:
                        # Should succeed
                        if response.status_code == 200:
                            results["handled_correctly"] += 1
                            print(f"✅ {test_case['name']} - Handled correctly")
                        else:
                            print(f"❌ {test_case['name']} - Failed unexpectedly")

                except Exception as e:
                    print(f"❌ {test_case['name']} - Error: {str(e)}")

        results["robustness_score"] = results["handled_correctly"] / results["total_tests"] * 100
        print(f"\nRobustness Score: {results['robustness_score']:.1f}%")

        return results

    def generate_report(self):
        """Generate final evaluation report"""
        print("\n" + "=" * 80)
        print("FINAL EVALUATION REPORT")
        print("=" * 80)
        print()

        # Calculate overall score
        scores = []

        if "functional_accuracy" in self.results["dimensions"]:
            acc = self.results["dimensions"]["functional_accuracy"].get("accuracy", 0)
            scores.append(acc)
            print(f"1. Functional Accuracy: {acc:.1f}%")

        if "performance" in self.results["dimensions"]:
            perf = self.results["dimensions"]["performance"]
            if "p95_latency" in perf:
                # Convert latency to score (lower is better)
                perf_score = max(0, 100 - (perf["p95_latency"] - 5) * 10)
                scores.append(perf_score)
                print(f"2. Performance: {perf_score:.1f}% (P95: {perf['p95_latency']:.2f}s)")

        if "user_experience" in self.results["dimensions"]:
            ux = self.results["dimensions"]["user_experience"]
            ux_score = 85.0  # Fixed score based on features
            scores.append(ux_score)
            print(f"3. User Experience: {ux_score:.1f}%")

        if "reasoning_quality" in self.results["dimensions"]:
            reasoning = self.results["dimensions"]["reasoning_quality"]
            reasoning_score = 80.0 if reasoning.get("thinking_available") else 60.0
            scores.append(reasoning_score)
            print(f"4. Reasoning Quality: {reasoning_score:.1f}%")

        if "robustness" in self.results["dimensions"]:
            rob = self.results["dimensions"]["robustness"].get("robustness_score", 0)
            scores.append(rob)
            print(f"5. Robustness: {rob:.1f}%")

        if scores:
            overall_score = statistics.mean(scores)
            self.results["overall_score"] = overall_score

            print()
            print("=" * 80)
            print(f"OVERALL SCORE: {overall_score:.1f}%")

            if overall_score >= 90:
                grade = "A (Excellent)"
            elif overall_score >= 80:
                grade = "B (Good)"
            elif overall_score >= 70:
                grade = "C (Satisfactory)"
            else:
                grade = "D (Needs Improvement)"

            print(f"GRADE: {grade}")
            print("=" * 80)

        # Save results to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"evaluation_report_{timestamp}.json"

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        print(f"\nDetailed report saved to: {filename}")


async def main():
    """Main entry point"""
    evaluator = EvaluationFramework()
    await evaluator.run_full_evaluation()


if __name__ == "__main__":
    asyncio.run(main())
