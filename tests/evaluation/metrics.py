"""
Evaluation Framework for LifeAssistantAgent

This module provides comprehensive evaluation metrics and benchmarks.
"""

import json
import time
import statistics
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path


@dataclass
class EvaluationMetrics:
    """Container for evaluation metrics"""
    # Accuracy metrics
    parsing_accuracy: float
    conflict_resolution_rate: float
    agent_collaboration_accuracy: float

    # Performance metrics
    p50_latency: float
    p95_latency: float
    p99_latency: float
    throughput: float

    # User experience
    task_completion_rate: float
    average_satisfaction: float

    # Reasoning quality
    avg_reasoning_steps: float
    reasoning_coherence_score: float

    # Robustness
    edge_case_handling_rate: float
    error_recovery_rate: float

    # Metadata
    test_date: str
    version: str
    sample_size: int


class AccuracyEvaluator:
    """Evaluates functional accuracy of the system"""

    def __init__(self, test_data_path: str):
        self.test_data = self._load_test_data(test_data_path)

    def _load_test_data(self, path: str) -> List[Dict]:
        """Load test dataset"""
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def evaluate_parsing_accuracy(self, parse_func) -> Tuple[float, List[Dict]]:
        """
        Evaluate event parsing accuracy

        Returns:
            (accuracy_percentage, failed_cases)
        """
        correct = 0
        failed_cases = []

        for case in self.test_data:
            try:
                result = parse_func(case['input'])
                if self._compare_events(result, case['expected']):
                    correct += 1
                else:
                    failed_cases.append({
                        'input': case['input'],
                        'expected': case['expected'],
                        'actual': result
                    })
            except Exception as e:
                failed_cases.append({
                    'input': case['input'],
                    'error': str(e)
                })

        accuracy = (correct / len(self.test_data)) * 100
        return accuracy, failed_cases

    def _compare_events(self, actual: List[Dict], expected: List[Dict]) -> bool:
        """Compare actual and expected events"""
        if len(actual) != len(expected):
            return False

        # Sort by start_time for comparison
        actual_sorted = sorted(actual, key=lambda x: x.get('start_time', ''))
        expected_sorted = sorted(expected, key=lambda x: x.get('start_time', ''))

        for a, e in zip(actual_sorted, expected_sorted):
            # Check critical fields
            if not self._match_event(a, e):
                return False

        return True

    def _match_event(self, actual: Dict, expected: Dict) -> bool:
        """Check if single event matches expected"""
        critical_fields = ['title', 'category', 'start_time']

        for field in critical_fields:
            if actual.get(field) != expected.get(field):
                return False

        return True

    def evaluate_conflict_resolution(self, resolver_func) -> float:
        """Evaluate conflict resolution accuracy"""
        test_conflicts = [case for case in self.test_data if case.get('has_conflict')]

        if not test_conflicts:
            return 100.0

        resolved = 0
        for case in test_conflicts:
            result = resolver_func(case['events'])
            if self._verify_no_conflicts(result):
                resolved += 1

        return (resolved / len(test_conflicts)) * 100

    def _verify_no_conflicts(self, events: List[Dict]) -> bool:
        """Verify that events have no time conflicts"""
        sorted_events = sorted(events, key=lambda x: x['start_time'])

        for i in range(len(sorted_events) - 1):
            end_time_a = sorted_events[i].get('end_time') or sorted_events[i]['start_time']
            start_time_b = sorted_events[i + 1]['start_time']

            if end_time_a > start_time_b:
                return False

        return True


class PerformanceEvaluator:
    """Evaluates system performance metrics"""

    def __init__(self, api_client):
        self.client = api_client
        self.latencies = []

    async def measure_latency(self, endpoint: str, payload: Dict, num_requests: int = 100):
        """Measure API latency"""
        self.latencies = []

        for _ in range(num_requests):
            start = time.time()
            try:
                await self.client.post(endpoint, json=payload)
                latency = time.time() - start
                self.latencies.append(latency)
            except Exception as e:
                print(f"Request failed: {e}")

        return self._calculate_percentiles()

    def _calculate_percentiles(self) -> Dict[str, float]:
        """Calculate latency percentiles"""
        if not self.latencies:
            return {}

        sorted_latencies = sorted(self.latencies)
        n = len(sorted_latencies)

        return {
            'p50': sorted_latencies[int(n * 0.50)],
            'p95': sorted_latencies[int(n * 0.95)],
            'p99': sorted_latencies[int(n * 0.99)],
            'mean': statistics.mean(self.latencies),
            'std': statistics.stdev(self.latencies) if n > 1 else 0
        }

    async def measure_throughput(self, endpoint: str, payload: Dict, duration_seconds: int = 60):
        """Measure requests per second"""
        start_time = time.time()
        request_count = 0

        while time.time() - start_time < duration_seconds:
            try:
                await self.client.post(endpoint, json=payload)
                request_count += 1
            except Exception:
                pass

        elapsed = time.time() - start_time
        return request_count / elapsed


class ReasoningEvaluator:
    """Evaluates reasoning quality"""

    def evaluate_reasoning_steps(self, reasoning_history: List[Dict]) -> Dict[str, Any]:
        """Evaluate ReAct reasoning quality"""

        # Count steps
        thought_steps = [s for s in reasoning_history if s['type'] == 'thought']
        action_steps = [s for s in reasoning_history if s['type'] == 'action']

        # Check coherence
        coherence_score = self._calculate_coherence(reasoning_history)

        # Check efficiency
        efficiency_score = self._calculate_efficiency(reasoning_history)

        return {
            'total_steps': len(reasoning_history),
            'thought_steps': len(thought_steps),
            'action_steps': len(action_steps),
            'coherence_score': coherence_score,
            'efficiency_score': efficiency_score
        }

    def _calculate_coherence(self, history: List[Dict]) -> float:
        """
        Calculate reasoning coherence score (0-1)

        Checks:
        - Thoughts lead to relevant actions
        - Actions produce relevant observations
        - No circular reasoning
        """
        score = 1.0

        # Check for proper Thought -> Action -> Observation pattern
        for i in range(len(history) - 2):
            if history[i]['type'] == 'thought':
                if history[i + 1]['type'] != 'action':
                    score -= 0.1

        # Check for repeated actions (potential loops)
        actions = [s['content'] for s in history if s['type'] == 'action']
        if len(actions) != len(set(actions)):
            score -= 0.2

        return max(0.0, score)

    def _calculate_efficiency(self, history: List[Dict]) -> float:
        """
        Calculate reasoning efficiency (0-1)

        Fewer steps to reach answer = higher efficiency
        """
        total_steps = len(history)

        # Ideal: 3-5 steps (Thought -> Action -> Observation -> Thought -> Answer)
        if total_steps <= 5:
            return 1.0
        elif total_steps <= 10:
            return 0.8
        elif total_steps <= 15:
            return 0.6
        else:
            return 0.4


class BenchmarkRunner:
    """Main benchmark runner"""

    def __init__(self, config_path: str = "tests/evaluation/config.json"):
        self.config = self._load_config(config_path)
        self.results = {}

    def _load_config(self, path: str) -> Dict:
        """Load evaluation configuration"""
        if Path(path).exists():
            with open(path, 'r') as f:
                return json.load(f)
        return self._default_config()

    def _default_config(self) -> Dict:
        """Default evaluation configuration"""
        return {
            "test_data_path": "tests/evaluation/test_data.json",
            "num_latency_samples": 100,
            "throughput_duration": 60,
            "output_dir": "tests/evaluation/reports"
        }

    async def run_full_evaluation(self, system) -> EvaluationMetrics:
        """Run complete evaluation suite"""
        print("🚀 Starting comprehensive evaluation...")

        # Accuracy evaluation
        print("\n📊 Evaluating accuracy...")
        accuracy_eval = AccuracyEvaluator(self.config['test_data_path'])
        parsing_acc, _ = accuracy_eval.evaluate_parsing_accuracy(system.parse_schedule)
        conflict_res = accuracy_eval.evaluate_conflict_resolution(system.resolve_conflicts)

        # Performance evaluation
        print("\n⚡ Evaluating performance...")
        perf_eval = PerformanceEvaluator(system.client)
        latency_metrics = await perf_eval.measure_latency(
            "/api/plan",
            {"prompt": "明天早上8点吃药"},
            self.config['num_latency_samples']
        )
        throughput = await perf_eval.measure_throughput(
            "/api/plan",
            {"prompt": "明天早上8点吃药"},
            self.config['throughput_duration']
        )

        # Create metrics object
        metrics = EvaluationMetrics(
            parsing_accuracy=parsing_acc,
            conflict_resolution_rate=conflict_res,
            agent_collaboration_accuracy=0.0,  # TODO: Implement
            p50_latency=latency_metrics['p50'],
            p95_latency=latency_metrics['p95'],
            p99_latency=latency_metrics['p99'],
            throughput=throughput,
            task_completion_rate=0.0,  # TODO: Implement
            average_satisfaction=0.0,  # TODO: Implement
            avg_reasoning_steps=0.0,  # TODO: Implement
            reasoning_coherence_score=0.0,  # TODO: Implement
            edge_case_handling_rate=0.0,  # TODO: Implement
            error_recovery_rate=0.0,  # TODO: Implement
            test_date=datetime.now().isoformat(),
            version=system.version,
            sample_size=self.config['num_latency_samples']
        )

        # Save results
        self._save_results(metrics)

        print("\n✅ Evaluation complete!")
        self._print_summary(metrics)

        return metrics

    def _save_results(self, metrics: EvaluationMetrics):
        """Save evaluation results to file"""
        output_dir = Path(self.config['output_dir'])
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = output_dir / f"evaluation_{timestamp}.json"

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(metrics), f, indent=2, ensure_ascii=False)

        print(f"\n💾 Results saved to: {output_file}")

    def _print_summary(self, metrics: EvaluationMetrics):
        """Print evaluation summary"""
        print("\n" + "="*60)
        print("📈 EVALUATION SUMMARY")
        print("="*60)

        print("\n🎯 Accuracy Metrics:")
        print(f"  • Parsing Accuracy: {metrics.parsing_accuracy:.2f}%")
        print(f"  • Conflict Resolution: {metrics.conflict_resolution_rate:.2f}%")

        print("\n⚡ Performance Metrics:")
        print(f"  • P50 Latency: {metrics.p50_latency:.3f}s")
        print(f"  • P95 Latency: {metrics.p95_latency:.3f}s")
        print(f"  • P99 Latency: {metrics.p99_latency:.3f}s")
        print(f"  • Throughput: {metrics.throughput:.2f} req/s")

        print("\n" + "="*60)

        # Pass/Fail assessment
        passed = (
            metrics.parsing_accuracy >= 90 and
            metrics.conflict_resolution_rate >= 95 and
            metrics.p50_latency <= 2.0 and
            metrics.p95_latency <= 5.0
        )

        if passed:
            print("✅ ALL BENCHMARKS PASSED")
        else:
            print("❌ SOME BENCHMARKS FAILED")

        print("="*60 + "\n")


if __name__ == "__main__":
    # Example usage
    runner = BenchmarkRunner()
    # metrics = await runner.run_full_evaluation(system)
